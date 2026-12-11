import csv
from datetime import date
from importlib.resources import files
from pathlib import Path
from shutil import copyfileobj


CLASS_COLUMNS = (
    "531Code", "Definition", "Description", "Inherits from", "AttributeName",
    "Attribute 531Code", "Minimum multiplicity", "Maximum multiplicity", "Data Type",
)
DICTIONARY_COLUMNS = ("Name", "Full Name", "531Code", "Definition", "Description")
HEADERS = {
    "Changelog": ("Proposal Name", "Description", "Justification"),
    "FeatureType": ("FeatureType Name", *CLASS_COLUMNS),
    "Type": ("Type Name", *CLASS_COLUMNS),
    "Enumerations": ("Enumeration Name", "531Code", "Enum", "Enum 531Code"),
    "Associations": (
        "FeatureType/Type Name 1", "Association Start Name", "Initial multiplicity",
        "Association Start 531 Code", "Association Start Description", "Association Name",
        "Association End Name", "Final multiplicity", "Association End 531 Code",
        "Association End Description", "FeatureType/Type Name 2",
    ),
    "FeatureDictionary": DICTIONARY_COLUMNS,
    "AttributeDictionary": (*DICTIONARY_COLUMNS, "attributeDatatype"),
    "AttributeValueConceptDictionary": (
        "attributeValueConceptList", "attributeValueConcept", "Full Name",
        "Alias", "Definition", "Description",
    ),
    "RWOI": ("Name", "EnglishTerm", "531Code", "oCLComment", "oCLStatement"),
}

def write_csv_export(output: Path, source_name: str, release: str, sheets):
    cover = [
        ("Title", "Defence Geospatial Information Framework (DGIF) Content Workbook View"),
        ("Release", release),
        ("Source database", source_name),
        ("Extraction date", date.today().isoformat()),
        ("Changelog", "Release proposals are supplied separately from the QEA model."),
        ("FeatureType and Type", "Each row shows a declared attribute. Inherits from lists direct UML parents."),
        *((f"{name}.csv data rows", len(rows)) for name, rows in sheets.items()),
    ]
    output.mkdir()
    created = []
    try:
        tables = {"Cover": (("Field", "Value"), cover)}
        tables.update((name, (headers, sheets.get(name, ()))) for name, headers in HEADERS.items())
        for name, (headers, rows) in tables.items():
            path = output / f"{name}.csv"
            with path.open("x", encoding="utf-8-sig", newline="") as file:
                created.append(path)
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(rows)
        readme = output / "README.md"
        template = files(__package__).joinpath("export_readme.md")
        with template.open("rb") as source, readme.open("xb") as destination:
            created.append(readme)
            copyfileobj(source, destination)
    except (OSError, UnicodeError, csv.Error, KeyboardInterrupt):
        for path in created:
            path.unlink()
        output.rmdir()
        raise
