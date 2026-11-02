# Comp570_RestaurantReviews

Restaurant review collection, annotation, and topic analysis for COMP 570, covering Google Maps, Uber Eats, and DoorDash in Montréal.

## Setup

Use Python 3.12 or newer. Run these commands from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Alternatively, if you use Conda:

```bash
conda create -n restaurant-reviews python=3.12
conda activate restaurant-reviews
python -m pip install -r requirements.txt
```

## Project 1: Data Collection

### Data directories

```text
data/
├── raw/                    # Review CSV files before field standardization
├── manual_corrections/     # Excel workbooks used for manual review and corrections
├── unified/                # Standardized review CSV exports
├── restaurant_selection/   # Restaurant source, filtering, and sampling files
├── merged_reviews.csv      # Combined standardized reviews
└── annotation/
    ├── xlsx/               # Manual annotation and adjudication workbooks
    ├── csv/                # Annotation exports and merged double annotations
    └── final/              # Final annotation dataset
```

`restaurant_selection/` contains `businesses.csv`, `filtered_restaurants.csv`, `missing.csv`, `out_dated.csv`, and `sampled.csv`.

### Data collection strategy

#### Select restaurants

The restaurant source is available from [Open Government Canada](https://open.canada.ca/data/en/dataset/c1d65779-d3cb-44e8-af0a-b9f2c5f7766d/resource/9d819301-b92e-4f3e-9f9e-4946fc270259).

1. Filter to open businesses with type `Restaurant`, `Restaurant service rapide`, or `Casse-croûte` in Montréal and its boroughs.
2. Randomly sample a restaurant from the filtered pool. The current code selects a `city` label from restaurant rows, then a restaurant with that label, giving each restaurant equal selection probability per draw.
3. Check that the restaurant is listed on Google Maps, Uber Eats, and DoorDash.

To regenerate `filtered_restaurants.csv`, run the filter from the `scripts` directory because it uses relative data paths:

```bash
cd scripts
python filter.py
cd ..
```

To print five sampled restaurants, run from the project root:

```bash
python -m scripts.sample_restaurant data/restaurant_selection/filtered_restaurants.csv 5
```

#### Team assignments

The 60 restaurants in `data/restaurant_selection/sampled.csv` are divided among four team members, with 15 restaurants per person. The IDs below refer to the `id` column in `sampled.csv` and the `restaurant_id` field in the review data.

`sampled.csv` uses UTF-8. Its `borough` values are classified from restaurant addresses and coordinates against [Montréal's administrative boundaries](https://open.canada.ca/data/dataset/9797a946-9da8-41ec-8815-f6b276dec7e9), using the [official borough names](https://montreal.ca/en/about), rather than the source `city` labels. Borough names use ASCII hyphens (`-`) for consistent string matching. The same borough values are used in the standardized Excel sheets and exported CSV files. The sample covers 13 boroughs and is not balanced by borough.

| Team member | Restaurant IDs | Number of restaurants |
| ----------- | -------------- | --------------------- |
| Oscar       | 1–15           | 15                    |
| Vishvak     | 16–30          | 15                    |
| Winnie      | 31–45          | 15                    |
| Balaji      | 46–60          | 15                    |

Each member collects reviews and platform-level restaurant information from Google Maps, Uber Eats, and DoorDash for their assigned restaurants, then checks and corrects their data using the shared 14-field format.

#### Collect and standardize reviews

Keep original review CSV files in `data/raw/`. Use Excel workbooks in `data/manual_corrections/` to standardize the 14 fields before exporting to `data/unified/`.

Each restaurant should have a record for all three platforms. When no reviews are available on a platform, retain one row with its basic restaurant information and leave the review, rating, review date, and reviewer ID empty.

Separate multiple cuisine labels with an English comma without surrounding spaces, for example `Sushi,Japanese,Asian`. Preserve spaces within individual labels, such as `Middle Eastern`.

### Review attributes

The unified CSV files use these 14 attributes in the following order:

| Attribute            | Description                                                                                                                                             |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `restaurant_name`    | Restaurant name.                                                                                                                                        |
| `mean_rating`        | Restaurant's overall rating on the specified platform, distinct from an individual review's rating.                                                     |
| `number_of_ratings`  | Platform-reported rating count; for a count such as `100+`, stores `100`.                                                                               |
| `ratings_count_type` | `exact` for an exact count; `lower_bound` for a count reported as a minimum, such as `100+`.                                                            |
| `price_tier`         | Platform-reported price range or tier, for example `10-20`.                                                                                             |
| `cuisine_label`      | Cuisine or category labels, separated by English commas without surrounding spaces, for example `Sushi,Japanese,Asian`.                                 |
| `borough`            | Restaurant's Montréal borough, determined from its address, for example `Anjou` or `Ville-Marie`.                                                       |
| `retrieval_date`     | Date the data was collected, in `YYYY-MM-DD` format.                                                                                                    |
| `review`             | Text of an individual review.                                                                                                                           |
| `rating`             | Individual review's rating: numeric stars or a platform label such as `Loved`, `Liked`, or `Didn't like`.                                               |
| `platform`           | Source platform: `Google Maps`, `Uber Eats`, or `DoorDash`.                                                                                             |
| `restaurant_id`      | Restaurant identifier in this dataset, shared across its platform records.                                                                              |
| `review_date`        | Review's publication date: `YYYY-MM-DD`, or `YYYY-MM` when only the month is known.                                                                     |
| `reviewer_id`        | Dataset-assigned review identifier, for example `GM31_001`; prefixes `GM`, `UE`, and `DD` identify the platform. This is not the reviewer's account ID. |

Empty cells indicate unavailable information. Rows containing only platform-level restaurant information leave `review`, `rating`, `review_date`, and `reviewer_id` empty.

### Export Excel reviews to CSV

Run from the project root:

```bash
python scripts/excel_to_csv.py
```

Converts `.xlsx` files in `data/manual_corrections/` to CSV in `data/unified/`, using `Corrected Data` or the only sheet. Existing CSV files are replaced; dates and empty values are preserved.

To control merge order, name the Excel files with two-digit prefixes, such as `01_oscar_reviews.xlsx`, `02_vishvak_reviews.xlsx`, `03_winnie_reviews.xlsx`, and `04_balaji_reviews.xlsx`. Conversion preserves the filename: `01_oscar_reviews.xlsx` becomes `01_oscar_reviews.csv`. When renaming existing workbooks, remove their old unprefixed CSV exports from `data/unified/` to avoid merging both copies.

### Merge review datasets

```bash
python scripts/merge_reviews.py
```

Combines CSV files in `data/unified/` in filename order into `data/merged_reviews.csv`, preserving all rows and values. Existing output is replaced.

### Generate bias checks

```bash
python scripts/bias_checks.py
```

This writes PDF figures and their underlying CSV tables to
`results/bias_checks` for review recency, review completeness, borough and
cuisine representation, review length, and displayed platform ratings by
borough and cuisine.

For review recency, exact dates are used as recorded. Month-only dates are estimated as the 15th, except in the retrieval month, when the midpoint between the first day and the retrieval date is used. Ages retain fractional days; negative ages are excluded. Months are calculated as days divided by 30.44.

### Run rating integrity check

```bash
python scripts/integrity_check.py
```

This compares the mean of collected numeric individual ratings with the
displayed platform mean for each restaurant/platform and saves it into
`results/integrity_check/integrity_summary.csv`. DoorDash categorical ratings
are not converted to an arbitrary numeric scale.

## Project 2: Annotation and Analysis

For subsequent annotation, follow the [annotation codebook v2](docs/annotation_codebook/annotation_codebook_v2.md).
Each review receives one of eight topics. Run commands from the project root.

### 1. Initialize annotation workbooks

```bash
python scripts/sample_annotation.py
```

Samples non-empty reviews from `data/merged_reviews.csv` with seed `570` and
writes Excel files to `data/annotation/xlsx/`:

| Workbook                                               | Reviews  | Purpose                                         |
| ------------------------------------------------------ | -------- | ----------------------------------------------- |
| `open_coding.xlsx`                                     | 140      | Develop topics and assign final labels          |
| `double_annotation_1.xlsx`, `double_annotation_2.xlsx` | 150 each | Two independent annotations of the same reviews |
| `single_annotation.xlsx`                               | 318      | Annotate the remaining reviews                  |

The three review sets do not overlap. **Run sampling only for initialization;
it overwrites existing workbooks.**

### 2. Annotate and export CSV

Edit the Excel workbooks, select one `annotation` topic per review, and save.

Keep `initial_code` in the open-coding workbook. Double annotators work independently without viewing each other's labels.

Convert a completed workbook:

```bash
python scripts/annotation_formats.py excel-to-csv data/annotation/xlsx/open_coding.xlsx
```

CSV files are saved to `data/annotation/csv/`. The converter rejects empty cells and invalid topics in `annotation` or `adjudication`.

Omit the filename to convert all workbooks, or use `--output PATH` to specify an output file for one input. It also supports `csv-to-excel`.

### 3. Calculate agreement

```bash
python scripts/double_annotation_agreement.py
```

Exports both annotators' Excel files to `data/annotation/csv/` and joins them
by `review_id` into `merged_double_annotations.csv`.
The existing agreement metrics are based on independent annotations made using
[codebook v1](docs/annotation_codebook/annotation_codebook_v1.md). Version 2 clarifies
boundaries after adjudication; the existing labels and metrics have not been
regenerated under v2. Agreement is calculated **before adjudication**:

- Raw percentage agreement, Cohen's kappa, and nominal Krippendorff's alpha.
- Overall multiclass and per-topic one-vs-rest results.
- Alpha's 95% bootstrap confidence interval using 5,000 paired-review resamples.

Output: `results/double_annotation/agreement_metrics.csv`.

### 4. Resolve disagreements

```bash
python scripts/double_annotation_adjudication.py
```

Creates `data/annotation/xlsx/double_annotation_disagreements.xlsx`.

Fill in `adjudication` using the 8 topics dropdown and explain each decision in `reasons`. **Do not rerun the export after editing; it clears those fields.**

Save the workbook, then export the completed decisions:

```bash
python scripts/annotation_formats.py excel-to-csv data/annotation/xlsx/double_annotation_disagreements.xlsx
```

### 5. Merge final annotations

```bash
python scripts/finalize_annotations.py
```

Combines open coding, double annotation, and single annotation. Agreed labels are retained; disagreements are replaced by `adjudication`, matched by `review_id`. Complete and export all labels and decisions before running.

Output: `data/annotation/final/final_annotations.csv` with 608 reviews and
four columns: `review_id`, `platform`, `review`, `annotation`.
Original independent labels and adjudication reasons remain in the source files.

### 6. Extract topic keywords

```bash
python scripts/topic_characterization.py
```

Combines reviews within each topic into one document, removes English stop
words, and computes TF-IDF across the 8 topic documents. Prints the ten
highest-scoring words per topic and saves
`results/annotation_analysis/topic_tfidf.csv`.

Columns: `topic`, `rank`, `word`, `tfidf_score`.
Use `--output PATH` to choose another CSV location.

### 7. Compare topics across platforms

```bash
python scripts/platform_analysis.py
```

Joins `final_annotations.csv` to `merged_reviews.csv` by review ID and saves
four tables to `results/annotation_analysis/platform_analysis/`:

| File                           | Contents                                                                                                                                  |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `topic_by_platform.csv`        | Topic counts and shares per platform with 95% CIs from 5,000 bootstrap resamples of restaurants.                                          |
| `rating_by_topic_platform.csv` | Mean stars with 95% bootstrap CIs (Google Maps, Uber Eats) or label shares (DoorDash) per topic; cells with fewer than 10 reviews flagged. |
| `platform_summary.csv`         | Reviews, restaurants, review length, share positive, and share of Other and Food topics per platform.                                     |

Also runs a permutation test of whether the topic mix differs across
platforms. Platform labels are shuffled within each restaurant, so the
restaurant is held constant. The result is printed and saved to
`platform_permutation_test.csv`. Use `--output DIR` to choose another folder.
See [docs/platform_analysis.md](docs/platform_analysis.md) for the method and
every output column.

### 8. Evaluate an LLM annotator

```bash
export GEMINI_API_KEY=...   # PowerShell: $env:GEMINI_API_KEY = "..."
python scripts/llm_evaluation.py
```

Labels all 150 double-annotated reviews with Gemini 2.5 Flash-Lite, called
through Google's OpenAI-compatible endpoint with the `openai` package, using codebook
v2 as the prompt, and compares the answers with the adjudicated gold labels
from `final_annotations.csv`. The model receives only the codebook and the
review text, never a human or gold label. Seven reviews are quoted or
paraphrased as examples in codebook v2, so the prompt reveals their answers;
they are kept but flagged, and agreement is also reported without them. The
list and reasons are in `QUOTED_IN_CODEBOOK` in the script.

Results are saved to `results/annotation_analysis/llm_evaluation/`:

| File                        | Contents                                                                                                    |
| --------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `llm_prompt.txt`            | The exact prompt sent with every review.                                                                    |
| `llm_raw_answers.csv`       | The model's answer and exact model version for each review.                                                 |
| `llm_annotations.csv`       | Both human labels, the gold label, the LLM label, whether the LLM matched gold, and the codebook-quote flag. |
| `llm_agreement_metrics.csv` | Agreement statistics as for the human annotators: LLM vs gold overall (also without quoted reviews) and per topic, plus human-vs-human and LLM-vs-each-annotator on the same reviews. |
| `llm_confusion_matrix.csv`  | Gold labels (rows) against LLM labels (columns).                                                            |
| `llm_topic_errors.csv`      | Per-topic counts, precision, and recall.                                                                    |
| `llm_error_breakdown.csv`   | LLM accuracy by platform, by whether the two humans agreed, and by whether the codebook quotes the review.  |
| `llm_quoted_reviews.csv`    | Reviews quoted in codebook v2 and where.                                                                    |

Answers are saved after each review. Rerunning skips reviews already in
`llm_raw_answers.csv`; delete that file to annotate again, for example with
another model. Use `--model NAME` to choose another Gemini model (default
`gemini-2.5-flash-lite`) and
`--output DIR` to choose another folder.
