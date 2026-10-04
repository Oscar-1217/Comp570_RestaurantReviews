"""Export unified restaurant reviews from Excel to CSV.
"""

import argparse
import csv
from datetime import date, datetime, time
from pathlib import Path
from tempfile import NamedTemporaryFile

import openpyxl


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIELDS = [
    "restaurant_name", "mean_rating", "number_of_ratings", "ratings_count_type",
    "price_tier", "cuisine_label", "borough", "retrieval_date", "review",
    "rating", "platform", "restaurant_id", "review_date", "reviewer_id",
]


def csv_value(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        if value.time() != time():
            raise ValueError(f"Expected a date without a time, got {value!r}")
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def read_reviews(path, sheet_name=None):
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        requested = sheet_name or "Corrected Data"
        matches = [s for s in workbook.worksheets
                   if s.title.strip().casefold() == requested.strip().casefold()]
        if matches:
            sheet = matches[0]
        elif sheet_name is None and len(workbook.worksheets) == 1:
            sheet = workbook.worksheets[0]
        else:
            raise ValueError(f"{path.name}: sheet {requested!r} not found; "
                             f"available sheets: {workbook.sheetnames}")

        source_rows = sheet.iter_rows(values_only=True)
        header = list(next(source_rows, ()))
        if header[:len(FIELDS)] != FIELDS or any(
                v is not None for v in header[len(FIELDS):]):
            raise ValueError(f"{path.name}: headers must match the 14 unified fields")

        rows = []
        for row_number, row in enumerate(source_rows, 2):
            if all(v is None for v in row):
                continue
            if row[0] is None:
                raise ValueError(f"{path.name}: row {row_number} has no restaurant_name")
            if any(v is not None for v in row[len(FIELDS):]):
                raise ValueError(f"{path.name}: row {row_number} has extra populated columns")
            rows.append([csv_value(v) for v in row[:len(FIELDS)]])
        return sheet.title, rows
    finally:
        workbook.close()


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                dir=path.parent, suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, help="Excel files to convert")
    parser.add_argument("--input-dir", type=Path,
                        default=PROJECT_ROOT / "data/manual_corrections")
    parser.add_argument("--output-dir", type=Path,
                        default=PROJECT_ROOT / "data/unified")
    parser.add_argument("--sheet", help="Sheet name; defaults to Corrected Data or the only sheet")
    args = parser.parse_args()
    files = args.files or sorted(args.input_dir.glob("*.xlsx"))
    files = [path for path in files if not path.name.startswith("~$")]
    if not files:
        parser.error("No Excel files found")

    # Validate the entire batch before replacing any CSV files.
    exports = []
    destinations = set()
    try:
        for path in files:
            sheet, rows = read_reviews(path, args.sheet)
            filename = path.stem + ".csv"
            destination = args.output_dir / filename
            if destination in destinations:
                raise ValueError(f"Multiple Excel files would overwrite {destination}")
            destinations.add(destination)
            exports.append((path, sheet, destination, rows))
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))

    for source, sheet, destination, rows in exports:
        write_csv(destination, rows)
        print(f"{source.name} [{sheet}] -> {destination} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
