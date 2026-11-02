"""Export annotation disagreements to Excel for manual adjudication."""

import argparse
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font

from annotation_formats import add_annotation_dropdown


def write_disagreements_excel(frame, excel_path):
    """Write the original annotations and blank adjudication fields."""
    excel_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Disagreements")
        sheet = writer.sheets["Disagreements"]
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        widths = {"review_id": 18, "platform": 18, "review": 80,
                  "annotation_1": 35, "annotation_2": 35,
                  "adjudication": 35, "reasons": 60}
        for column in sheet.columns:
            header = column[0]
            header.font = Font(bold=True)
            sheet.column_dimensions[header.column_letter].width = widths.get(header.value, 20)
            for cell in column:
                # Keep IDs and free-text annotations as literal text, including '='.
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        add_annotation_dropdown(sheet, column_name="adjudication")


def export_disagreements(input_path, output_path):
    if output_path.suffix.lower() != ".xlsx":
        raise ValueError("Output must be an .xlsx file.")
    df = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    required = {"review_id", "review", "annotation_1", "annotation_2"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    disagreements = df.loc[df['annotation_1'] != df['annotation_2']].copy()
    disagreements["adjudication"] = ""
    disagreements["reasons"] = ""
    write_disagreements_excel(disagreements, output_path)
    return len(disagreements)
   

def main():
    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=PROJECT_ROOT / "data/annotation/csv/merged_double_annotations.csv")
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "data/annotation/xlsx/double_annotation_disagreements.xlsx")
    args = parser.parse_args()
    
    try:
        counts = export_disagreements(args.input, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))

    print(f"Exported {counts} disagreements to {args.output}")

    
if __name__ == '__main__':
    main()
