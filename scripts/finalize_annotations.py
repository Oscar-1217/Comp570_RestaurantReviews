"""Combine open coding, adjudicated double annotations, and single annotations."""

import argparse
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FINAL_COLUMNS = ["review_id", "platform", "review", "annotation"]


def merge_annotations(input_dir, output_file):
    """Apply every adjudication by review_id and save one label per review."""
    double = pd.read_csv(input_dir / "merged_double_annotations.csv")
    decisions = pd.read_csv(input_dir / "double_annotation_disagreements.csv")
    open_coding = pd.read_csv(input_dir / "open_coding.csv")
    single = pd.read_csv(input_dir / "single_annotation.csv")

    # Start with annotator 1's labels, then replace disagreements with decisions.
    double["annotation"] = double["annotation_1"]
    for _, row in decisions.iterrows():
        double.loc[double["review_id"] == row["review_id"], "annotation"] = row["adjudication"]

    # Keep the same four columns from each annotation set.
    merged = pd.concat([
        double[FINAL_COLUMNS],
        open_coding[FINAL_COLUMNS],
        single[FINAL_COLUMNS],
    ], ignore_index=True)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_file, index=False, encoding="utf-8-sig")
    return len(merged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=PROJECT_ROOT / "data/annotation/csv")
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "data/annotation/final/final_annotations.csv")
    args = parser.parse_args()
    try:
        count = merge_annotations(args.input, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Saved {count} final annotations to {args.output}")


if __name__ == "__main__":
    main()
