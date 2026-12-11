# DGIF QEA to CSV

This command-line tool exports the **Defence Geospatial Information Framework
(DGIF) Content Workbook View** tables as CSV from a `.qea` SQLite database.
It requires Python 3.12 or later, uses only the Python standard library, and
opens the source database in read-only mode.

## Usage

Run this command from the `dgif_qea_to_csv` directory. It creates
`../2026-2/DGIF_2026-2_csv` alongside the source database.

```powershell
uv run --no-dev dgif-qea-to-csv ../2026-2/DGIF_2026-2.qea
```

You can also install the tool with pip. Use `-o` to specify a new output
directory and `--release` to set the release label explicitly. The parent
directory must already exist. To run the export again, specify a new
directory name to preserve the previous export.

```powershell
python -m pip install .
dgif-qea-to-csv ../2026-2/DGIF_2026-2.qea -o ./DGIF_2026-2_csv --release 2026-2
```

## Exported files

| Files | Contents |
| --- | --- |
| `FeatureType.csv`, `Type.csv` | Classes, their declared attributes, 531 codes, multiplicity bounds, data types, and direct parent classes |
| `Enumerations.csv` | Enumeration literals and their 531 codes |
| `Associations.csv` | UML associations, including the roles, codes, and multiplicities at both ends |
| `FeatureDictionary.csv`, `AttributeDictionary.csv`, `AttributeValueConceptDictionary.csv` | Defence Geospatial Feature Concept Dictionary (DGFCD) tables |
| `RWOI.csv` | Real-world object index and Object Constraint Language (OCL) expressions |
| `Cover.csv`, `Changelog.csv` | Export metadata and changelog column headers. The supplied QEA files lack the official proposal history. |
| `README.md` | English guide to the DGIF tables, their fields, and the CSV format |

The CSV files use UTF-8 with a byte order mark (BOM) and commas as field
separators. To read them in Python, open the file with `encoding="utf-8-sig"`
and `newline=""`, then use `csv.reader` or `csv.DictReader`. In Excel, use
**Data → From Text/CSV**, select UTF-8 encoding, and choose comma as the
delimiter. Set the code columns to **Text** to preserve their original values. Class and
enumeration names repeat on each corresponding row for filtering. Look up
inherited attributes in the rows for the parent classes.

## Testing

Place the `2024-01` and `2026-2` directories alongside the
`dgif_qea_to_csv` project directory. The paths below are relative to the
project directory.

- To compare the DGIF 2024-1 export with the reference workbook, place
  `DGIF_BL_2024-01.qea` and
  `Defence_Geospatial_Information_Framework_DGIF_-_Normative_content_-_2024-1_Content_Workbook_View_.xlsx`
  in `../2024-01/`. Keep only one XLSX in that directory because the test uses
  the first file it finds with that extension.
- To verify the DGIF 2026-2 export, place `DGIF_2026-2.qea` in `../2026-2/`.
  The test checks the CSV data, the generated README, and protection against
  overwriting an existing export.
- The invalid-database test creates its own temporary input file.

If the files for a release are missing, the corresponding test is skipped.
A regular export needs only the QEA file specified on the command line.

Run the tests from the `dgif_qea_to_csv` directory. The command also installs
`openpyxl`, a test dependency used to read the reference workbook.

```powershell
uv run python -m unittest discover -s tests -v
```
