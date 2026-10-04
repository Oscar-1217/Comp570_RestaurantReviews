"""Merge unified review CSV files without changing their values or removing rows."""

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIELDS = [
    "restaurant_name", "mean_rating", "number_of_ratings", "ratings_count_type",
    "price_tier", "cuisine_label", "borough", "retrieval_date", "review",
    "rating", "platform", "restaurant_id", "review_date", "reviewer_id",
]


def merge_reviews(input_dir, output):
    files = [p for p in sorted(input_dir.glob("*.csv"))
             if p.resolve() != output.resolve()]
    if not files:
        raise ValueError(f"No input CSV files found in {input_dir}")

    frames = []
    counts = []
    for path in files:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False,
                            encoding="utf-8-sig")
        if list(frame.columns) != FIELDS:
            raise ValueError(f"{path.name}: headers must match the 14 unified fields")
        frames.append(frame)
        counts.append((path.name, len(frame)))

    merged = pd.concat(frames, ignore_index=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output, index=False, encoding="utf-8", lineterminator="\n")
    return counts, len(merged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path,
                        default=PROJECT_ROOT / "data/unified")
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "data/merged_reviews.csv")
    args = parser.parse_args()
    try:
        counts, total = merge_reviews(args.input_dir, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    for name, count in counts:
        print(f"{name}: {count} rows")
    print(f"Merged {len(counts)} files into {args.output} ({total} rows)")


if __name__ == "__main__":
    main()
