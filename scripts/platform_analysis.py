"""Compare review topics and ratings across Google Maps, Uber Eats, and DoorDash."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

BOOTSTRAP_SAMPLES = 5000
PERMUTATIONS = 5000

# A fixed seed gives the same results every time the script is run.
RANDOM_SEED = 570

# Cells with fewer reviews than this are flagged as unreliable.
SMALL_SAMPLE = 10

DOORDASH_LABELS = ["Loved", "Liked", "Didn't like"]


def load_reviews():
    """Join the final topic labels to the Project 1 review data."""
    annotations = pd.read_csv(
        PROJECT_ROOT / "data/annotation/final/final_annotations.csv"
    )
    reviews = pd.read_csv(PROJECT_ROOT / "data/merged_reviews.csv")
    # Rows with only restaurant information have no review ID.
    reviews = reviews.dropna(subset=["reviewer_id"])
    reviews = reviews.rename(columns={"reviewer_id": "review_id"})

    data = annotations.merge(
        reviews[["review_id", "restaurant_id", "rating"]],
        on="review_id",
        how="left",
        validate="one_to_one",
    )
    if data["restaurant_id"].isna().any():
        raise ValueError("Some annotated reviews are missing from merged_reviews.csv.")
    return data


def topic_distribution(data):
    """Topic shares per platform with restaurant-level bootstrap 95% CIs."""
    random_generator = np.random.default_rng(RANDOM_SEED)
    topics = sorted(data["annotation"].unique())
    rows = []

    for platform, platform_data in data.groupby("platform"):
        # One row per restaurant, one column per topic. Reviews from the same
        # restaurant are related, so whole restaurants are resampled together.
        counts = pd.crosstab(platform_data["restaurant_id"], platform_data["annotation"])
        counts = counts.reindex(columns=topics, fill_value=0).to_numpy()
        number_of_restaurants = len(counts)

        bootstrap_shares = []
        for _ in range(BOOTSTRAP_SAMPLES):
            sampled_rows = random_generator.integers(
                0, number_of_restaurants, size=number_of_restaurants
            )
            sampled_counts = counts[sampled_rows].sum(axis=0)
            bootstrap_shares.append(sampled_counts / sampled_counts.sum())
        bootstrap_shares = np.array(bootstrap_shares)

        totals = counts.sum(axis=0)
        for index, topic in enumerate(topics):
            rows.append({
                "platform": platform,
                "topic": topic,
                "n": totals[index],
                "platform_total": totals.sum(),
                "share": totals[index] / totals.sum(),
                "ci_low": np.percentile(bootstrap_shares[:, index], 2.5),
                "ci_high": np.percentile(bootstrap_shares[:, index], 97.5),
            })
    return pd.DataFrame(rows)


def chi_square_statistic(platforms, topics):
    """Chi-square statistic of the platform-by-topic table."""
    observed = pd.crosstab(platforms, topics).to_numpy()
    expected = observed.sum(axis=1, keepdims=True) * observed.sum(axis=0) / observed.sum()
    return ((observed - expected) ** 2 / expected).sum()


def permutation_test(data):
    """Test whether the topic mix differs across platforms.

    Platform labels are shuffled only within each restaurant, so the test
    compares platforms while holding the restaurant constant.
    """
    random_generator = np.random.default_rng(RANDOM_SEED)
    platforms = data["platform"].to_numpy()
    topics = data["annotation"].to_numpy()
    restaurant_positions = list(data.groupby("restaurant_id").indices.values())

    observed = chi_square_statistic(platforms, topics)
    at_least_as_extreme = 0
    for _ in range(PERMUTATIONS):
        shuffled = platforms.copy()
        for positions in restaurant_positions:
            shuffled[positions] = random_generator.permutation(platforms[positions])
        if chi_square_statistic(shuffled, topics) >= observed:
            at_least_as_extreme += 1

    p_value = (at_least_as_extreme + 1) / (PERMUTATIONS + 1)
    return observed, p_value


def rating_by_topic(data):
    """Rating conditional on topic within each platform.

    Google Maps and Uber Eats use stars, so the mean is reported. DoorDash
    uses three labels, so the share of each label is reported instead.
    """
    random_generator = np.random.default_rng(RANDOM_SEED)
    rows = []

    for (platform, topic), group in data.groupby(["platform", "annotation"]):
        row = {"platform": platform, "topic": topic, "n": len(group),
               "small_sample": len(group) < SMALL_SAMPLE}

        if platform == "DoorDash":
            for label in DOORDASH_LABELS:
                row[f"share_{label}"] = (group["rating"] == label).mean()
        else:
            stars = pd.to_numeric(group["rating"]).to_numpy()
            bootstrap_means = [
                random_generator.choice(stars, size=len(stars)).mean()
                for _ in range(BOOTSTRAP_SAMPLES)
            ]
            row["mean_stars"] = stars.mean()
            row["ci_low"] = np.percentile(bootstrap_means, 2.5)
            row["ci_high"] = np.percentile(bootstrap_means, 97.5)
        rows.append(row)
    return pd.DataFrame(rows)


def platform_summary(data):
    """Describe the picture of a restaurant that each platform's reviews show."""
    rows = []
    for platform, group in data.groupby("platform"):
        if platform == "DoorDash":
            positive = group["rating"].isin(["Loved", "Liked"])
        else:
            positive = pd.to_numeric(group["rating"]) >= 4
        rows.append({
            "platform": platform,
            "reviews": len(group),
            "restaurants": group["restaurant_id"].nunique(),
            "mean_words": group["review"].str.split().str.len().mean(),
            "median_words": group["review"].str.split().str.len().median(),
            "share_positive": positive.mean(),
            "share_other": (group["annotation"] == "Other / Unspecified").mean(),
            "share_food": (group["annotation"] == "Food & Beverage Quality").mean(),
        })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "results/annotation_analysis/platform_analysis")
    args = parser.parse_args()

    data = load_reviews()
    tables = {
        "topic_by_platform.csv": topic_distribution(data),
        "rating_by_topic_platform.csv": rating_by_topic(data),
        "platform_summary.csv": platform_summary(data),
    }

    args.output.mkdir(parents=True, exist_ok=True)
    for file_name, table in tables.items():
        print(f"\n{file_name}")
        print(table.to_string(index=False, float_format="{:.3f}".format))
        table.to_csv(args.output / file_name, index=False,
                     encoding="utf-8-sig", float_format="%.4f")

    statistic, p_value = permutation_test(data)
    print(f"\nPermutation test of topic mix across platforms "
          f"(within restaurant, {PERMUTATIONS} permutations): "
          f"chi-square = {statistic:.2f}, p = {p_value:.4f}")
    pd.DataFrame([{
        "test": "topic mix across platforms, shuffled within restaurant",
        "chi_square": statistic,
        "permutations": PERMUTATIONS,
        "p_value": p_value,
    }]).to_csv(args.output / "platform_permutation_test.csv", index=False,
               encoding="utf-8-sig", float_format="%.4f")
    print(f"Saved results to {args.output}")


if __name__ == "__main__":
    main()
