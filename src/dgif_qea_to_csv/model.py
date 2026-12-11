import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path


def clean(value):
    if value is None:
        return None
    return value.strip().replace("\r\n", "\n").replace("\r", "\n") or None


def note_sections(note):
    text = clean(note)
    if text is None:
        return None, None
    sections = re.split(r"^--\s*(Definition|Description|UnitOfMeasure)\s*--[ \t]*",
                        text, flags=re.MULTILINE)
    if len(sections) == 1:
        return text, None
    values = dict(zip(sections[1::2], sections[2::2]))
    return clean(values.get("Definition")), clean(values.get("Description"))


def role_code(style):
    match = re.search(r"(?:^|;)alias=([^;]*)", style or "", flags=re.IGNORECASE)
    return clean(match[1]) if match else None


def package_scopes(db):
    rows = db.execute("""
        WITH RECURSIVE scope(section, package_id) AS (
            SELECT section.Name, section.Package_ID
            FROM t_package AS section
            JOIN t_package AS root ON section.Parent_ID = root.Package_ID
            WHERE root.Name = 'DGIF' AND section.Name IN ('DGIM', 'DGFCD', 'DGRWI')
            UNION
            SELECT scope.section, child.Package_ID
            FROM scope JOIN t_package AS child ON child.Parent_ID = scope.package_id
        )
        SELECT scope.section, scope.package_id, p.Name
        FROM scope JOIN t_package AS p USING (package_id)
    """)
    scopes = defaultdict(dict)
    for section, package_id, name in rows:
        scopes[section][package_id] = name
    if set(scopes) != {"DGIM", "DGFCD", "DGRWI"}:
        raise ValueError("Expected DGIM, DGFCD and DGRWI packages under DGIF.")
    return scopes


def read_model(source: Path):
    with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        scopes = package_scopes(db)
        objects = {o["Object_ID"]: o for o in db.execute("""
            SELECT Object_ID, Package_ID, Name, Alias, Stereotype, Status, Note
            FROM t_object WHERE Name IS NOT NULL ORDER BY Object_ID
        """)}
        tags = defaultdict(dict)
        for obj, tag, value, notes in db.execute("""
            SELECT Object_ID, Property, Value, Notes FROM t_objectproperties
            WHERE Property IN ('status','531Code','fullName','definition','description',
                               'englishTerm','oCLComment','oCLStatement')
            ORDER BY PropertyID
        """):
            text = clean(notes) if value in (None, "<memo>") and tag != "status" else clean(value)
            if text:
                tags[obj][tag] = text

        members = defaultdict(list)
        for attribute in db.execute("""
            SELECT Object_ID, Name, Style, Type, LowerBound, UpperBound
            FROM t_attribute ORDER BY Pos, ID
        """):
            members[attribute["Object_ID"]].append(attribute)

        parents = defaultdict(list)
        datatypes = defaultdict(list)
        concepts = {}
        associations = []
        for link in db.execute("""
            SELECT Start_Object_ID, End_Object_ID, Connector_Type, Stereotype, Name,
                   SourceRole, SourceCard, SourceStyle, SourceRoleNote,
                   DestRole, DestCard, DestStyle, DestRoleNote
            FROM t_connector
            WHERE Connector_Type IN ('Generalization', 'Association')
               OR Stereotype = 'definition'
            ORDER BY Connector_ID
        """):
            start, end = link["Start_Object_ID"], link["End_Object_ID"]
            if start not in objects or end not in objects:
                continue
            stereo = (link["Stereotype"] or "").casefold()
            if link["Connector_Type"] == "Generalization":
                parents[start].append(clean(objects[end]["Name"]))
            elif (link["Connector_Type"] == "Association"
                  and objects[start]["Stereotype"] == "attributeConcept"
                  and objects[end]["Stereotype"] == "attributeDatatype"
                  and stereo in ("typedefinition", "association")):
                datatypes[start].append(clean(objects[end]["Name"]))
            elif link["Connector_Type"] == "Association" and stereo == "association":
                associations.append(link)
            elif stereo == "definition" and objects[end]["Stereotype"] == "featureConcept":
                concepts[start] = end

    def objects_in(section, stereotype):
        return sorted(
            (obj for obj in objects.values()
             if obj["Package_ID"] in scopes[section]
             and obj["Stereotype"] == stereotype
             and obj["Status"] == "Approved"
             and tags[obj["Object_ID"]].get("status") == "valid"),
            key=lambda obj: obj["Name"].strip().casefold(),
        )

    def class_rows(classes):
        for obj in classes:
            obj_id = obj["Object_ID"]
            definition, description = note_sections(obj["Note"])
            if not obj["Note"]:
                concept = tags.get(concepts.get(obj_id), {})
                definition, description = concept.get("definition"), concept.get("description")
            head = (
                clean(obj["Name"]), clean(obj["Alias"]), definition, description,
                ", ".join(dict.fromkeys(name for name in parents[obj_id] if name)) or None,
            )
            for attr in members[obj_id] or [None]:
                yield head + (
                    tuple(clean(attr[column]) for column in
                          ("Name", "Style", "LowerBound", "UpperBound", "Type"))
                    if attr is not None else (None,) * 5
                )

    features, types = objects_in("DGIM", "featureType"), objects_in("DGIM", "type")
    if not features:
        raise ValueError("The DGIM package contains no valid DGIF feature types.")
    class_ids = {obj["Object_ID"] for obj in features + types}
    association_rows = []
    for link in associations:
        start, end = link["Start_Object_ID"], link["End_Object_ID"]
        if start in class_ids and end in class_ids:
            association_rows.append((
                clean(objects[start]["Name"]), clean(link["SourceRole"]),
                clean(link["SourceCard"]), role_code(link["SourceStyle"]),
                clean(link["SourceRoleNote"]), clean(link["Name"]),
                clean(link["DestRole"]), clean(link["DestCard"]),
                role_code(link["DestStyle"]), clean(link["DestRoleNote"]),
                clean(objects[end]["Name"]),
            ))
    association_rows.sort(key=lambda row: row[0].casefold())

    def dictionary_row(obj):
        props = tags[obj["Object_ID"]]
        return (
            clean(obj["Name"]), props.get("fullName"),
            clean(obj["Alias"]) or props.get("531Code"),
            props.get("definition"), props.get("description"),
        )

    values = []
    for obj in objects_in("DGFCD", "attributeValueConcept"):
        name, full_name, _, definition, description = dictionary_row(obj)
        values.append((clean(scopes["DGFCD"][obj["Package_ID"]]), name,
                       full_name, clean(obj["Alias"]), definition, description))
    values.sort(key=lambda row: row[0].casefold())

    return {
        "FeatureType": list(class_rows(features)),
        "Type": list(class_rows(types)),
        "Enumerations": [
            (clean(obj["Name"]), clean(obj["Alias"]), clean(attr["Name"]), clean(attr["Style"]))
            for obj in objects_in("DGIM", "enumeration")
            for attr in members[obj["Object_ID"]]
        ],
        "Associations": association_rows,
        "FeatureDictionary": [dictionary_row(obj) for obj in objects_in("DGFCD", "featureConcept")],
        "AttributeDictionary": [
            (*dictionary_row(obj), datatype)
            for obj in objects_in("DGFCD", "attributeConcept")
            for datatype in datatypes[obj["Object_ID"]]
        ],
        "AttributeValueConceptDictionary": values,
        "RWOI": [
            (clean(obj["Name"]), *(tags[obj["Object_ID"]].get(tag) for tag in
              ("englishTerm", "531Code", "oCLComment", "oCLStatement")))
            for obj in objects_in("DGRWI", "realWorldObject")
        ],
    }
