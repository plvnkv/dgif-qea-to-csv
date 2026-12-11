import argparse
import re
import sqlite3
import sys
from pathlib import Path

from .model import read_model
from .csv_export import write_csv_export


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export DGIF Content Workbook View tables from a QEA database to CSV."
    )
    parser.add_argument("source", type=Path, help="DGIF .qea file")
    parser.add_argument("-o", "--output", type=Path, help="New directory for the CSV files")
    parser.add_argument("--release", help="Release label shown in Cover.csv")
    args = parser.parse_args()

    try:
        source = args.source.resolve()
        output = args.output or source.with_name(f"{source.stem}_csv")
        if not source.is_file():
            raise ValueError(f"Input file does not exist: {source}")
        if output.exists():
            raise FileExistsError(f"Output already exists: {output}. Choose a new directory.")
        release_match = re.search(r"(?<!\d)(\d{4})[-_](\d+)$", source.stem)
        release = args.release or (
            f"{release_match[1]}-{int(release_match[2])}" if release_match else source.stem
        )
        sheets = read_model(source)
        write_csv_export(output, source.name, release, sheets)
    except sqlite3.Error as error:
        print(f"Error reading the QEA SQLite database: {error}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Created {output.resolve()}")
    for name, rows in sheets.items():
        print(f"  {name}: {len(rows):,} rows")
    return 0
