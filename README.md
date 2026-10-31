# Comp570_RestaurantReviews

Restaurant and review data collection for COMP 570, covering Google Maps, Uber Eats, and DoorDash in Montréal.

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

`pandas` supports restaurant filtering and sampling. `openpyxl` reads the manually corrected Excel workbooks.

## Project 1: Data Collection

### Data directories

```text
data/
├── raw/                    # Review CSV files before field standardization
├── manual_corrections/     # Excel workbooks used for manual review and corrections
├── unified/                # Standardized review CSV exports
└── restaurant_selection/   # Restaurant source, filtering, and sampling files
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

### Sampling

Run from the project root to initialize the annotation files:

```bash
python scripts/sample_annotation.py
```

Sampling creates only Excel workbooks in `data/annotation/xlsx/`. CSV files are generated after saving annotations using the conversion command below.

The script samples non-empty reviews from `data/merged_reviews.csv` using seed `570`:

| File name                                     | Reviews  | Purpose                                               |
| --------------------------------------------- | -------- | ----------------------------------------------------- |
| `open_coding`                                 | 140      | Topic development and final topic annotation          |
| `double_annotation_1` / `double_annotation_2` | 150 each | Same reviews, independently labeled by two annotators |
| `single_annotation`                           | 318      | Remaining reviews                                     |

The open-coding, double-annotation, and single-annotation sets do not overlap.
**Run sampling only for initialization: it overwrites codes and annotations in Excel.**

```text
data/annotation/
├── xlsx/    # Excel workbooks for annotation
└── csv/     # Matching CSV files for analysis
```

### Annotate in Excel

Open your assigned workbook from `data/annotation/xlsx/`, for example on macOS:

```bash
open data/annotation/xlsx/open_coding.xlsx
```

Keep the existing `initial_code` column in open coding. Select exactly one topic from the `annotation` dropdown, following the [annotation codebook](docs/annotation_codebook/annotation_codebook_v1.md).

Double annotators work independently without viewing each other's labels.

### Save Excel and update CSV

After saving your Excel changes, update all matching CSVs in `data/annotation/csv/`:

```bash
python scripts/annotation_formats.py excel-to-csv
```

To update only one file:

```bash
python scripts/annotation_formats.py excel-to-csv data/annotation/xlsx/open_coding.xlsx
```

All cells must be non-empty, and `annotation` must match one of the eight topics. Invalid data stops conversion with a file/row/field error; the failing CSV is not overwritten.

Excel workbooks are the main annotation files; CSVs are for analysis. The converter also supports `csv-to-excel` and custom `--input-dir` / `--output-dir` folders.
