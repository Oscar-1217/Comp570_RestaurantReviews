"""Convert annotation files between CSV and Excel."""

import argparse
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter


DEFAULT_DIR = Path(__file__).resolve().parents[1] / "data/annotation"
TOPICS = [
    "Food & Beverage Quality",
    "Portion Size & Quantity",
    "Service Quality",
    "Speed & Timeliness",
    "Price & Value",
    "Order Fulfillment & Accuracy",
    "Environment",
    "Other / Unspecified",
]


def add_annotation_dropdown(sheet, column_name="annotation"):
    if sheet.max_row < 2:
        return
    column = next(cell.column for cell in sheet[1] if cell.value == column_name)
    letter = get_column_letter(column)
    validation = DataValidation(
        type="list", formula1='"' + ",".join(TOPICS) + '"',
        allow_blank=True, showDropDown=False, showErrorMessage=True,
        errorStyle="stop", errorTitle="Select a topic",
        error="Choose one of the eight topics from the dropdown.",
    )
    sheet.add_data_validation(validation)
    validation.add(f"{letter}2:{letter}{sheet.max_row}")


def write_annotation_excel(frame, excel_path):
    """Write annotation data with formatting and topic dropdowns."""
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Annotation")
        sheet = writer.sheets["Annotation"]
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        widths = {"review_id": 18, "platform": 18, "review": 80,
                  "annotation": 45, "initial_code": 45}
        for column in sheet.columns:
            header = column[0]
            header.font = Font(bold=True)
            sheet.column_dimensions[header.column_letter].width = widths.get(header.value, 20)
            for cell in column:
                # Keep IDs and free-text annotations as literal text, including '='.
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        if "annotation" in frame.columns:
            add_annotation_dropdown(sheet)


def csv_to_excel(csv_path, excel_path):
    frame = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    write_annotation_excel(frame, excel_path)


def excel_to_csv(excel_path, csv_path):
    frame = pd.read_excel(excel_path, dtype=str, keep_default_na=False)
    filename = Path(excel_path).name
    if "annotation" not in frame.columns and "adjudication" not in frame.columns:
        raise ValueError(f"{filename}: Excel row 1, field 'annotation' or 'adjudication': missing column")

    for row_number, row in enumerate(frame.itertuples(index=False, name=None), start=2):
        for field, value in zip(frame.columns, row):
            if not value.strip():
                raise ValueError(
                    f"{filename}: Excel row {row_number}, field '{field}': empty value"
                )
            if field == "annotation" or field == "adjudication":
                if value not in TOPICS: 
                    raise ValueError(
                        f"{filename}: Excel row {row_number}, field '{field}': "
                        f"invalid topic {value!r}; choose one of TOPICS"
                    )

    frame.to_csv(csv_path, index=False, encoding="utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", choices=["excel-to-csv", "csv-to-excel"])
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--output", type=Path, help="Output file for a single input file")
    args = parser.parse_args()

    if args.direction == "excel-to-csv":
        source_suffix, target_suffix, convert = ".xlsx", ".csv", excel_to_csv
    else:
        source_suffix, target_suffix, convert = ".csv", ".xlsx", csv_to_excel
    input_dir = args.input_dir or DEFAULT_DIR / source_suffix[1:]
    output_dir = args.output_dir or DEFAULT_DIR / target_suffix[1:]
    files = args.files or sorted(input_dir.glob(f"*{source_suffix}"))
    if args.output and (len(files) != 1 or args.output_dir):
        parser.error("--output requires exactly one input file and cannot be used with --output-dir")
    if args.output and args.output.suffix.lower() != target_suffix:
        parser.error(f"--output must have the {target_suffix} extension")
    for source in files:
        if source.suffix.lower() != source_suffix:
            parser.error(f"Input must be {source_suffix}: {source}; use --output to specify an output file")
    for source in files:
        if source.name.startswith(("~$", ".~")):
            continue
        target = args.output or output_dir / (source.stem + target_suffix)
        target.parent.mkdir(parents=True, exist_ok=True)
        convert(source, target)
        print(f"{source} -> {target}")


if __name__ == "__main__":
    main()
