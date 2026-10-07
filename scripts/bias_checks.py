from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results" / "bias_checks"
PLATFORM_ORDER = ["Google Maps", "Uber Eats", "DoorDash"]
COLORS = {"Google Maps": "#4285F4", "Uber Eats": "#06C167", "DoorDash": "#FF3008"}


def save_table(frame, name):
    frame.to_csv(OUT / f"{name}.csv", index=False)


def finish_plot(name):
    plt.tight_layout()
    plt.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    plt.close()


def usable_reviews(data):
    return data.loc[data["review"].fillna("").str.strip().ne("")].copy()


def parse_review_dates(data):
    out = data.copy()
    raw = out["review_date"].astype("string").str.strip()
    month_only = raw.str.fullmatch(r"\d{4}-\d{2}", na=False)
    # ``mixed`` is required because Google often provides YYYY-MM while the
    # delivery platforms usually provide full YYYY-MM-DD dates.
    parsed = pd.to_datetime(raw, format="mixed", errors="coerce")
    retrieval = pd.to_datetime(out["retrieval_date"], errors="coerce")
    same_month = month_only & parsed.dt.to_period("M").eq(retrieval.dt.to_period("M"))
    month_start = parsed.loc[same_month]
    parsed.loc[month_only] = parsed.loc[month_only] + pd.Timedelta(days=14)
    # For the retrieval month, estimate within the observable date interval.
    parsed.loc[same_month] = month_start + (retrieval.loc[same_month] - month_start) / 2
    out["review_date_parsed"] = parsed
    out["retrieval_date_parsed"] = retrieval
    out["review_age_days"] = (retrieval - parsed).dt.total_seconds() / 86400
    out.loc[out.review_age_days < 0, "review_age_days"] = np.nan
    return out


def review_recency(data):
    dated = parse_review_dates(usable_reviews(data)).dropna(subset=["review_age_days"])
    table = (dated.groupby("platform", observed=True).review_age_days
             .agg(reviews_with_dates="count", mean_age_days="mean",
                  median_age_days="median", sd_age_days="std")
             .reset_index())
    table["mean_age_months"] = table.mean_age_days / 30.44
    table["median_age_months"] = table.median_age_days / 30.44
    table["sd_age_months"] = table.sd_age_days / 30.44
    save_table(table.round(2), "review_recency")
    order = [p for p in PLATFORM_ORDER if p in dated.platform.unique()]
    values = [dated.loc[dated.platform.eq(p), "review_age_days"] for p in order]
    plt.figure(figsize=(7.5, 4.8))
    boxes = plt.boxplot(values, tick_labels=order, showfliers=False, patch_artist=True)
    for box, platform in zip(boxes["boxes"], order):
        box.set_facecolor(COLORS[platform])
        box.set_alpha(.75)
    plt.ylabel("Review age at retrieval (days)")
    plt.title("Review recency by platform")
    plt.xlabel("Month-only dates use day 15; in the retrieval month,\n"
               "the midpoint between month start and retrieval is used.", fontsize=8)
    finish_plot("review_recency")


def review_completeness(data):
    temp = data.assign(usable=data.review.fillna("").str.strip().ne(""))
    counts = (temp.groupby(["restaurant_id", "platform"], observed=True).usable.sum()
              .unstack(fill_value=0).reindex(columns=PLATFORM_ORDER, fill_value=0))
    # Every restaurant/platform should be represented, even if its placeholder has no review.
    ids = sorted(data.restaurant_id.dropna().unique())
    counts = counts.reindex(ids, fill_value=0)
    counts.index.name = "restaurant_id"
    save_table(counts.reset_index(), "reviews_by_restaurant_platform")
    rows = []
    for platform in PLATFORM_ORDER:
        c = counts[platform]
        rows.append({"platform": platform, "restaurants": len(c), "total_usable_reviews": int(c.sum()),
                     "mean_per_restaurant": c.mean(), "median_per_restaurant": c.median(),
                     "restaurants_with_5_reviews": int((c == 5).sum()),
                     "percent_with_5_reviews": 100 * (c == 5).mean(),
                     "restaurants_with_0_reviews": int((c == 0).sum())})
    summary = pd.DataFrame(rows)
    save_table(summary.round(2), "review_completeness_summary")
    plt.figure(figsize=(9, 5.2))
    maximum = max(5, int(counts.max().max()))
    review_counts = np.arange(0, maximum + 1, 1)
    width = .25
    offsets = np.arange(len(PLATFORM_ORDER)) - (len(PLATFORM_ORDER) - 1) / 2
    for offset, platform in zip(offsets, PLATFORM_ORDER):
        frequencies = counts[platform].value_counts().reindex(review_counts, fill_value=0)
        bars = plt.bar(review_counts + offset * width, frequencies, width=width,
                       label=platform, color=COLORS[platform])
        plt.gca().bar_label(bars, labels=[str(int(n)) for n in frequencies],
                            padding=3, fontsize=9)
    plt.xticks(review_counts)
    plt.xlabel("Collected text reviews per restaurant\n"
               "0 = no text review collected; platform information may still be present.")
    plt.ylabel("Number of restaurants")
    plt.title(f"Collected review counts by platform (n = {len(counts)} restaurants each)")
    plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))
    plt.ylim(0, max(1, len(counts)) * 1.15)
    plt.legend()
    finish_plot("review_completeness")


def borough_balance(data):
    restaurants = data.sort_values("restaurant_id").drop_duplicates("restaurant_id")
    table = restaurants.groupby("borough", dropna=False).restaurant_id.nunique().sort_values(ascending=False).rename("restaurants").reset_index()
    table["percent"] = 100 * table.restaurants / table.restaurants.sum()
    save_table(table.round(2), "borough_distribution")
    plt.figure(figsize=(10, max(4, .55*len(table))))
    bars = plt.barh(table.borough.astype(str)[::-1], table.restaurants[::-1])
    labels = [f"{int(n)} ({p:.1f}%)" for n, p in
              zip(table.restaurants[::-1], table.percent[::-1])]
    plt.gca().bar_label(bars, labels=labels, padding=5, fontsize=10)
    plt.gca().xaxis.set_major_locator(MaxNLocator(integer=True))
    plt.xlim(0, max(1, table.restaurants.max()) * 1.3)
    plt.xlabel("Number of restaurants")
    plt.title(f"Borough representation (n = {len(restaurants)} restaurants)")
    finish_plot("borough_distribution")


def cuisine_balance(data):
    cuisines = data[["restaurant_id", "cuisine_label"]].dropna().copy()
    cuisines["cuisine"] = cuisines.cuisine_label.str.split(",")
    cuisines = cuisines.explode("cuisine")
    cuisines["cuisine"] = cuisines.cuisine.str.strip()
    cuisines = cuisines.loc[cuisines.cuisine.ne("")].drop_duplicates(["restaurant_id", "cuisine"])
    table = cuisines.groupby("cuisine").restaurant_id.nunique().sort_values(ascending=False).rename("restaurants").reset_index()
    table["percent_of_restaurants"] = 100 * table.restaurants / data.restaurant_id.nunique()
    save_table(table.round(2), "cuisine_distribution")
    plot = table.head(15).sort_values("restaurants")
    plt.figure(figsize=(10, 7))
    bars = plt.barh(plot.cuisine, plot.restaurants)
    labels = [f"{int(n)} ({p:.1f}%)" for n, p in
              zip(plot.restaurants, plot.percent_of_restaurants)]
    plt.gca().bar_label(bars, labels=labels, padding=5, fontsize=10)
    plt.gca().xaxis.set_major_locator(MaxNLocator(integer=True))
    plt.xlim(0, max(1, plot.restaurants.max()) * 1.3)
    plt.xlabel("Number of restaurants\n"
               "Raw labels pooled across platforms; a restaurant can have multiple labels.")
    plt.title(f"Top 15 platform-provided labels (n = {data.restaurant_id.nunique()} restaurants)")
    finish_plot("cuisine_distribution")


def review_length(data):
    reviews = usable_reviews(data)
    reviews["word_count"] = reviews.review.str.findall(r"\b\w+[’'-]?\w*\b").str.len()
    reviews["character_count"] = reviews.review.str.len()
    table = reviews.groupby("platform", observed=True).agg(
        usable_reviews=("review", "size"), mean_words=("word_count", "mean"),
        median_words=("word_count", "median"), mean_characters=("character_count", "mean"),
        median_characters=("character_count", "median"),
        sd_words=("word_count", "std"),
        sd_characters=("character_count", "std")).reset_index()
    save_table(table.round(2), "review_length")
    order = [p for p in PLATFORM_ORDER if p in reviews.platform.unique()]
    values = [reviews.loc[reviews.platform.eq(p), "word_count"] for p in order]
    plt.figure(figsize=(7.5, 4.8))
    boxes = plt.boxplot(values, tick_labels=order, showfliers=False, patch_artist=True)
    for box, platform in zip(boxes["boxes"], order):
        box.set_facecolor(COLORS[platform])
        box.set_alpha(.75)
    plt.ylabel("Words per review"); plt.title("Review length by platform")
    finish_plot("review_length")


def restaurant_platform_ratings(data):
    """Return one displayed mean rating per restaurant/platform."""
    ratings = data[["restaurant_id", "restaurant_name", "platform", "borough",
                    "cuisine_label", "mean_rating"]].copy()
    ratings["mean_rating"] = pd.to_numeric(ratings.mean_rating, errors="coerce")
    return (ratings.dropna(subset=["mean_rating"])
            .drop_duplicates(["restaurant_id", "platform"]))


def plot_grouped_ratings(ratings, category, categories, title, filename):
    """Plot platform rating distributions side by side within each category."""
    x = np.arange(len(categories))
    width = .25
    offsets = np.arange(len(PLATFORM_ORDER)) - (len(PLATFORM_ORDER) - 1) / 2
    plt.figure(figsize=(max(8, .7 * len(categories)), 5.5))
    for offset, platform in zip(offsets, PLATFORM_ORDER):
        for index, label in enumerate(categories):
            values = ratings.loc[
                ratings.platform.eq(platform) & ratings[category].eq(label),
                "mean_rating",
            ].dropna()
            if values.empty:
                continue
            box = plt.boxplot(
                [values], positions=[x[index] + offset * width], widths=width * .82,
                patch_artist=True, showfliers=False, manage_ticks=False,
            )
            box["boxes"][0].set_facecolor(COLORS[platform])
            box["boxes"][0].set_alpha(.8)
    plt.xticks(x, categories, rotation=45, ha="right")
    plt.ylabel("Displayed platform mean rating")
    plt.ylim(0, 5.4)
    plt.title(title)
    plt.legend(handles=[Patch(facecolor=COLORS[p], label=p) for p in PLATFORM_ORDER])
    finish_plot(filename)


def ratings_by_borough(data):
    ratings = restaurant_platform_ratings(data).dropna(subset=["borough"])
    table = (ratings.groupby(["borough", "platform"], observed=True).mean_rating
             .agg(restaurants="count", rating_mean="mean", rating_sd="std")
             .reset_index())
    save_table(table.round(3), "ratings_by_borough")
    categories = (ratings.groupby("borough").restaurant_id.nunique()
                  .sort_values(ascending=False).index.tolist())
    plot_grouped_ratings(ratings, "borough", categories,
                         "Displayed ratings by borough and platform",
                         "ratings_by_borough")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(DATA / "merged_reviews.csv")
    review_recency(data)
    review_completeness(data)
    borough_balance(data)
    cuisine_balance(data)
    review_length(data)
    ratings_by_borough(data)
    print(f"Wrote bias-check tables and figures to {OUT}")


if __name__ == "__main__":
    main()
