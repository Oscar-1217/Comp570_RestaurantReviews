"""Compare collected individual ratings with displayed platform mean ratings.

Run from the project root:
    python scripts/integrity_check.py

Outputs are written to ``results/integrity_check``. DoorDash's categorical
individual ratings are documented but are not converted to an invented numeric
scale for comparison with its numeric displayed mean.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "merged_reviews.csv"
OUT = ROOT / "results" / "integrity_check"
PLATFORM_ORDER = ["Google Maps", "Uber Eats", "DoorDash"]


def build_group_audit(data):
    reviews = data.loc[data.review.fillna("").str.strip().ne("")].copy()
    reviews["individual_rating_numeric"] = pd.to_numeric(reviews.rating, errors="coerce")
    reviews["displayed_mean_numeric"] = pd.to_numeric(reviews.mean_rating, errors="coerce")

    rows = []
    for (restaurant_id, restaurant_name, platform), group in reviews.groupby(
        ["restaurant_id", "restaurant_name", "platform"], dropna=False, observed=True
    ):
        individual = group.individual_rating_numeric.dropna()
        displayed_values = group.displayed_mean_numeric.dropna()
        displayed = displayed_values.iloc[0] if not displayed_values.empty else np.nan
        raw_ratings = sorted(group.rating.dropna().astype(str).unique())

        if individual.empty:
            status = "excluded: individual ratings are non-numeric"
        elif pd.isna(displayed):
            status = "excluded: displayed platform mean is missing"
        else:
            status = "included"

        collected_mean = individual.mean() if not individual.empty else np.nan
        rows.append(
            {
                "restaurant_id": restaurant_id,
                "restaurant_name": restaurant_name,
                "platform": platform,
                "reviews_with_text": len(group),
                "reviews_with_numeric_rating": len(individual),
                "raw_individual_rating_values": " | ".join(raw_ratings),
                "collected_rating_mean": collected_mean,
                "collected_rating_sd": individual.std(ddof=1) if len(individual) > 1 else np.nan,
                "displayed_platform_mean": displayed,
                "difference_collected_minus_displayed": (
                    collected_mean - displayed
                    if not pd.isna(collected_mean) and not pd.isna(displayed)
                    else np.nan
                ),
                "comparison_status": status,
            }
        )

    return pd.DataFrame(rows).sort_values(["restaurant_id", "platform"])


def summarize(comparisons):
    included = comparisons.loc[comparisons.comparison_status.eq("included")].copy()
    frames = []
    for platform, group in included.groupby("platform", observed=True):
        frames.append(summary_row(platform, group))
    if not included.empty:
        frames.append(summary_row("Overall", included))
    return pd.DataFrame(frames)


def summary_row(platform, group):
    difference = group.difference_collected_minus_displayed
    return {
        "platform": platform,
        "restaurant_platform_groups": len(group),
        "displayed_mean_rating_mean": group.displayed_platform_mean.mean(),
        "displayed_mean_rating_sd": group.displayed_platform_mean.std(ddof=1),
        "collected_mean_rating_mean": group.collected_rating_mean.mean(),
        "collected_mean_rating_sd": group.collected_rating_mean.std(ddof=1),
        "difference_mean": difference.mean(),
        "difference_sd": difference.std(ddof=1),
        "absolute_difference_mean": difference.abs().mean(),
        "absolute_difference_sd": difference.abs().std(ddof=1),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(DATA)
    audit = build_group_audit(data)
    summary = summarize(audit)
    summary.round(3).to_csv(OUT / "integrity_summary.csv", index=False)
    print(f"Wrote {OUT / 'integrity_summary.csv'}")


if __name__ == "__main__":
    main()
