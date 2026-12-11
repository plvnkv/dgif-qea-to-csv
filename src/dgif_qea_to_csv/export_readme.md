# Defence Geospatial Information Framework (DGIF)

This directory contains the DGIF Content Workbook View as CSV files exported
from an Enterprise Architect QEA database. [Cover.csv](Cover.csv) records the
DGIF release, source database, extraction date, and data row counts.

## Defence Geospatial Information Model (DGIM)

| File | Contents |
| --- | --- |
| [FeatureType.csv](FeatureType.csv) | Feature types that model geospatial phenomena. Includes the class name, 531 code, definition, description, direct parent classes, and declared attributes. |
| [Type.csv](Type.csv) | Information types that describe entities or structured information without geometry of their own. Uses the same class and attribute fields as FeatureType.csv. |
| [Enumerations.csv](Enumerations.csv) | Permitted literals for model enumerations, with the enumeration and literal names and their respective 531 codes. |
| [Associations.csv](Associations.csv) | UML associations between feature types and types. Includes the association name and both participating classes, with role names, multiplicities, role codes, and role descriptions where present. |

In the class tables, each row describes a declared attribute and repeats its
class information. Classes with no declared attributes still have a row.
Attribute columns give the name, 531 code, multiplicity bounds, and model data
type. A minimum of `0` allows the attribute to be absent, and `*` denotes an
unbounded maximum. Follow `Inherits from` to find attributes declared by direct
and indirect parent classes.

## Defence Geospatial Feature Concept Dictionary (DGFCD)

| File | Contents |
| --- | --- |
| [FeatureDictionary.csv](FeatureDictionary.csv) | Feature concepts with their model name, full name, 531 code, definition, and description. |
| [AttributeDictionary.csv](AttributeDictionary.csv) | Attribute concepts with their name, full name, 531 code, definition, description, and associated attribute datatype. An attribute concept can appear on multiple rows if it has multiple datatype links. |
| [AttributeValueConceptDictionary.csv](AttributeValueConceptDictionary.csv) | Dictionary meanings for named attribute values. Each row identifies the value concept list and gives the concept name, full name, alias, definition, and description. Use the DGIM enumeration table to see which literals a particular model enumeration permits. |

## Real-world object index and release records

| File | Contents |
| --- | --- |
| [RWOI.csv](RWOI.csv) | Defence Geospatial Real World Object Index (DGRWI) entries with their model names, English terms, 531 codes, and Object Constraint Language (OCL) comments and statements where available. |
| [Changelog.csv](Changelog.csv) | Column headers for the release proposal name, description, and justification. The official proposal history is supplied separately from the QEA model. |

## Reading the CSV files

The files use UTF-8 with a byte order mark (BOM), commas as field separators,
and a header row. Use a CSV reader that handles quoted commas and multiline
fields in definitions and descriptions. Blank fields indicate values that
are absent or do not apply. Import codes and aliases as text to preserve their
original representation.
