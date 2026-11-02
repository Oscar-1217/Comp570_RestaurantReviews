# Cross-Platform Analysis

`scripts/platform_analysis.py` compares what reviews talk about, and how they rate restaurants, across Google Maps, Uber Eats, and DoorDash. It supports the Project 2 question of whether the three platform ratings measure the same thing and can be combined into one score.

## How to run

Run from the project root:

```bash
python scripts/platform_analysis.py
```

It takes about 20 seconds. Results are printed to the terminal and saved to `results/annotation_analysis/platform_analysis/`. Use `--output DIR` to save them to another folder.

The script uses a fixed random seed (`570`), so every run gives the same confidence intervals and p-value.

## Input files

| File                                          | What it provides                                                                                                                                                       |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data/annotation/final/final_annotations.csv` | The main input: all 608 reviews with their final topic label (`annotation`) and `platform`.                                                                            |
| `data/merged_reviews.csv`                     | The Project 1 dataset. Supplies each review's `rating` and `restaurant_id`, which `final_annotations.csv` does not contain. |

The two files are joined on the review ID (`review_id` in the annotations, `reviewer_id` in the Project 1 data). Rows in `merged_reviews.csv` without a review (restaurant information only) are skipped. The script stops with an error if any annotated review cannot be found in the Project 1 data.

Ratings differ by platform:

- **Google Maps**: 1–5 stars.
- **Uber Eats**: 1–5 stars, but every collected review is 5 stars.
- **DoorDash**: three labels, `Loved`, `Liked`, and `Didn't like`. These are not converted to numbers, consistent with the Project 1 integrity check.

## What the script does

1. **Joins** topic labels to ratings and restaurants.
2. **Topic distribution:** computes the share of each topic on each platform. The 95% confidence intervals come from 5,000 bootstrap resamples of *restaurants* rather than individual reviews, because reviews of the same restaurant are not independent.
3. **Permutation test:** tests whether the topic mix differs across platforms. Platform labels are shuffled 5,000 times, but only among reviews of the same restaurant, so the restaurant is held constant and only the platform varies. The test statistic is the chi-square statistic of the platform-by-topic table.
4. **Rating by topic:** for each platform and topic, reports mean stars with a 95% bootstrap interval (Google Maps, Uber Eats) or the share of each label (DoorDash). Groups with fewer than 10 reviews are flagged.
5. **Platform summary:** describes the reviews a customer sees on each platform: length, share positive, and share of vague (Other / Unspecified) and food-focused reviews.

## Output files

All files are saved in `results/annotation_analysis/platform_analysis/`.

### `topic_by_platform.csv`

What each platform's reviews talk about. One row per platform and topic (3 × 8 = 24 rows).

| Column           | Meaning                                                 |
| ---------------- | ------------------------------------------------------- |
| `platform`       | Google Maps, Uber Eats, or DoorDash.                    |
| `topic`          | One of the eight codebook topics.                       |
| `n`              | Number of reviews on this platform with this topic.     |
| `platform_total` | Total reviews on this platform.                         |
| `share`          | `n / platform_total`.                                   |
| `ci_low`         | Lower limit of the 95% restaurant-bootstrap interval.  |
| `ci_high`        | Upper limit of the 95% restaurant-bootstrap interval.  |

**How to read it:** if the intervals of two platforms for the same topic do not overlap, the difference is unlikely to be chance. A difference of a few percentage points with overlapping intervals is not a finding.

### `rating_by_topic_platform.csv`

How positive reviews are for each topic within each platform. One row per platform and topic that has at least one review.

| Column                                             | Meaning                                                             |
| -------------------------------------------------- | ------------------------------------------------------------------- |
| `platform`, `topic`                                | As above.                                                           |
| `n`                                                | Number of reviews in this group.                                    |
| `small_sample`                                     | `True` if `n` is below 10; treat these rows as unreliable.          |
| `mean_stars`                                       | Mean star rating (Google Maps and Uber Eats only).                  |
| `ci_low`, `ci_high`                                | 95% bootstrap interval for `mean_stars`, resampling reviews.        |
| `share_Loved`, `share_Liked`, `share_Didn't like`  | Share of each DoorDash label (DoorDash only).                       |

Columns that do not apply to a platform are empty.

**How to read it:** if some topics receive much lower ratings than others, a platform's overall rating partly depends on which topics its reviewers tend to write about.

### `platform_summary.csv`

The picture of a restaurant that each platform's reviews present. One row per platform.

| Column           | Meaning                                                                                                     |
| ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `reviews`        | Number of annotated reviews.                                                                                |
| `restaurants`    | Number of restaurants with at least one review on this platform.                                            |
| `mean_words`     | Mean review length in words.                                                                                |
| `median_words`   | Median review length in words.                                                                              |
| `share_positive` | Share of positive reviews: 4–5 stars, or `Loved`/`Liked` on DoorDash.                                       |
| `share_other`    | Share labelled Other / Unspecified, that is, reviews that do not evaluate a specific aspect.                |
| `share_food`     | Share labelled Food & Beverage Quality.                                                                     |

**How to read it:** Uber Eats no longer shows the automatically generated tags described in the assignment, so this table describes what Uber Eats shows customers instead, compared with the other two platforms.

### `platform_permutation_test.csv`

One row with the result of the permutation test.

| Column         | Meaning                                                                                       |
| -------------- | --------------------------------------------------------------------------------------------- |
| `test`         | Description of the test.                                                                      |
| `chi_square`   | Chi-square statistic of the observed platform-by-topic table.                                 |
| `permutations` | Number of within-restaurant shuffles.                                                         |
| `p_value`      | Share of shuffles with a statistic at least as large as observed (with a +1 correction).      |

**How to read it:** a small p-value (below 0.05) means the topic mix differs across platforms by more than chance would produce for the same restaurants. The smallest possible value with 5,000 permutations is about 0.0002.

## Limitations

- **DoorDash is small.** It has 90 reviews from 35 of the 60 restaurants, and several DoorDash topic groups have fewer than 10 reviews.
- **Uber Eats ratings do not vary.** Every collected review is 5 stars, so mean rating by topic is not informative for Uber Eats.
- **Rating intervals resample reviews, not restaurants.** They may be slightly too narrow when several reviews come from the same restaurant. Topic-share intervals and the permutation test do account for restaurants.
- **Restaurants without reviews on every platform** contribute only to the platforms they appear on, so platform comparisons are not fully balanced by restaurant.
