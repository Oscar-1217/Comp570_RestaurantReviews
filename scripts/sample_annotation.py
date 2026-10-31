"""Sample reviews for open coding, double annotation, and single annotation."""

import argparse
from pathlib import Path

import pandas as pd

from annotation_formats import write_annotation_excel


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QUOTAS = {
    "open_coding": {"Google Maps": 50, "Uber Eats": 50, "DoorDash": 40},
    "double_annotation": 50,
}
SEED = 570


def filter_restaurants_no_reviews(df):
    return df[df["review"].str.strip().ne("")]


def sample_by_platform(reviews, quotas, seed):
    return pd.concat([
        reviews[reviews["platform"] == platform].sample(n=count, random_state=seed)
        for platform, count in quotas.items()
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=PROJECT_ROOT / "data/merged_reviews.csv")
    parser.add_argument("--output-dir", type=Path,
                        default=PROJECT_ROOT / "data/annotation")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    reviews = filter_restaurants_no_reviews(df)

    # Sample open coding reviews using platform-specific quotas.
    open_coding = sample_by_platform(reviews, QUOTAS["open_coding"], args.seed)
    review_ids = set(open_coding["reviewer_id"])
    remaining = reviews[~reviews["reviewer_id"].isin(review_ids)]

    # 2 members independently annotate the same 50 reviews per platform.
    double_quotas = {
        platform: QUOTAS["double_annotation"]
        for platform in QUOTAS["open_coding"]
    }
    double_annotation = sample_by_platform(remaining, double_quotas, args.seed)
    review_ids.update(double_annotation["reviewer_id"])

    # All remaining reviews are assigned to single annotation.
    single_annotation = reviews[~reviews["reviewer_id"].isin(review_ids)]
    outputs = {
        "open_coding": open_coding,
        "double_annotation_1": double_annotation,
        "double_annotation_2": double_annotation,
        "single_annotation": single_annotation,
    }

    excel_dir = args.output_dir / "xlsx"
    excel_dir.mkdir(parents=True, exist_ok=True)
    print(f"Input: {len(df)} rows; with review text: {len(reviews)}; "
          f"excluded: {len(df) - len(reviews)}")
    for name, frame in outputs.items():
        annotation = frame[["reviewer_id", "platform", "review"]].rename(
            columns={"reviewer_id": "review_id"}
        )
        if name == "open_coding":
            annotation["initial_code"] = ""
        annotation["annotation"] = ""
        write_annotation_excel(annotation, excel_dir / f"{name}.xlsx")
        print(f"{name}: {len(frame)} reviews "
              f"{frame['platform'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
