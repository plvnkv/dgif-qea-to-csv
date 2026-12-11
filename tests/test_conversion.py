import csv
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from importlib.resources import files
from pathlib import Path

from openpyxl import load_workbook


DATA = Path(__file__).resolve().parents[2]
REFERENCE = next((DATA / "2024-01").glob("*.xlsx"), None)
OLD_MODEL = DATA / "2024-01" / "DGIF_BL_2024-01.qea"
NEW_MODEL = DATA / "2026-2" / "DGIF_2026-2.qea"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "dgif_qea_to_csv", *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def records(rows, key_columns, columns, *, association=False):
    """Compare workbook data after filling down merged keys in the reference."""
    counts = Counter()
    keys = None
    for row in rows:
        if not any(value not in (None, "") for value in row):
            continue
        if row[0] is not None or not key_columns:
            keys = row[:key_columns]
        row = (*keys, *row[key_columns:])
        values = [str(row[i]).strip() if row[i] not in (None, "") else None for i in columns]
        if association:
            # One reference role code includes the EA style field delimiter.
            for position in (3, 7):
                if values[position]:
                    values[position] = values[position].rstrip(";")
        counts[tuple(values)] += 1
    return counts


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.reader(file))


class ConversionTests(unittest.TestCase):
    @unittest.skipUnless(REFERENCE and OLD_MODEL.exists(), "2024-01 fixtures unavailable")
    def test_reference_data(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "2024-csv"
            result = run_cli(OLD_MODEL, "-o", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            reference = load_workbook(REFERENCE, read_only=True)
            try:
                self.assertEqual(
                    {path.stem for path in output.glob("*.csv")}, set(reference.sheetnames)
                )
                for sheet, keys, columns in (
                    ("FeatureType", 5, (0, 1, 4, 5, 6, 7, 8, 9)),
                    ("Type", 5, (0, 1, 4, 5, 6, 7, 8, 9)),
                    ("Enumerations", 2, range(4)),
                    ("Associations", 1, (0, 1, 2, 3, 5, 6, 7, 8, 10)),
                    ("FeatureDictionary", 0, range(3)),
                    ("AttributeDictionary", 0, (0, 1, 2, 5)),
                    ("AttributeValueConceptDictionary", 0, range(4)),
                    ("RWOI", 0, range(3)),
                ):
                    with self.subTest(sheet=sheet):
                        expected = records(
                            reference[sheet].iter_rows(min_row=2, values_only=True),
                            keys, columns, association=sheet == "Associations",
                        )
                        exported = records(csv_rows(output / f"{sheet}.csv")[1:], 0, columns)
                        self.assertTrue(exported == expected, (
                            (expected - exported).most_common(5),
                            (exported - expected).most_common(5),
                        ))
            finally:
                reference.close()

    @unittest.skipUnless(NEW_MODEL.exists(), "2026-2 fixture unavailable")
    def test_new_model_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "DGIF 2026-2 CSV"
            result = run_cli(NEW_MODEL, "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            features = csv_rows(output / "FeatureType.csv")
            access_zone = next(row for row in features if row[0] == "AccessZone")
            self.assertEqual(access_zone[4:], [
                "FeatureEntity", "structMatType", "MCC", "0", "*",
                "AccessZone_structMatTypeMeta",
            ])
            acoustic_signal = next(row for row in features if row[0] == "SubmarineAcousticSignal")
            self.assertIn("underwater sound", acoustic_signal[2])
            self.assertIn(["Release", "2026-2"], csv_rows(output / "Cover.csv"))
            self.assertEqual(len(csv_rows(output / "RWOI.csv")), 3329)
            readme = output / "README.md"
            self.assertTrue(readme.is_file(), "The export must include README.md")
            template = files("dgif_qea_to_csv").joinpath("export_readme.md")
            self.assertEqual(readme.read_bytes(), template.read_bytes())
            guide = readme.read_text(encoding="utf-8")
            for path in output.glob("*.csv"):
                self.assertIn(f"[{path.name}]({path.name})", guide)
            previous = (output / "FeatureType.csv").read_bytes()
            result = run_cli(NEW_MODEL, "-o", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((output / "FeatureType.csv").read_bytes(), previous)

    def test_invalid_database_does_not_leave_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "invalid.qea"
            output = Path(temp) / "invalid-csv"
            source.write_text("invalid SQLite data", encoding="utf-8")
            result = run_cli(source, "-o", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SQLite", result.stderr)
            self.assertFalse(output.exists())
