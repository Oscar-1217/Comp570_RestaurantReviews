import math
from pathlib import Path

import numpy as np
import pandas as pd


# Find the project folder. This script is inside the project's scripts folder.
PROJECT_FOLDER = Path(__file__).resolve().parents[1]

# Folder containing the two Excel files.
INPUT_FOLDER = PROJECT_FOLDER / "data" / "annotation" / "xlsx"

# Annotation data and calculated metrics are saved separately.
ANNOTATION_FOLDER = PROJECT_FOLDER / "data" / "annotation" / "csv"
OUTPUT_FOLDER = PROJECT_FOLDER / "results" / "double_annotation"

BOOTSTRAP_SAMPLES = 5000

# A fixed seed gives the same bootstrap results every time the script is run.
RANDOM_SEED = 0


def excel_to_csv(excel_file, csv_file):
    """Load one Excel file and save it as a CSV file."""
    data = pd.read_excel(excel_file)
    data.to_csv(csv_file, index=False)
    print(f"Converted {excel_file.name} to {csv_file.name}")


def merge_csv_files(first_csv_file, second_csv_file, merged_csv_file):
    """Merge the two CSV files by review_id and save the result."""
    first_data = pd.read_csv(first_csv_file)
    second_data = pd.read_csv(second_csv_file)

    # Give each annotator's annotation column a different name.
    first_data = first_data.rename(columns={"annotation": "annotation_1"})
    second_data = second_data.rename(columns={"annotation": "annotation_2"})

    # Match rows that describe the same review.
    merged_data = pd.merge(
        first_data,
        second_data[["review_id", "annotation_2"]],
        on="review_id",
        how="inner",
        validate="one_to_one",
    )

    # Make sure no reviews were accidentally lost during the merge.
    if len(merged_data) != len(first_data) or len(merged_data) != len(second_data):
        raise ValueError("The two CSV files do not contain the same review IDs.")

    merged_data.to_csv(merged_csv_file, index=False)
    print(f"Merged both CSV files into {merged_csv_file.name}")


def raw_percentage_agreement(annotation_1, annotation_2):
    """Calculate the percentage of annotations that are exactly the same."""
    number_of_matches = sum(annotation_1 == annotation_2)
    return (number_of_matches / len(annotation_1)) * 100


def cohens_kappa(annotation_1, annotation_2):
    """Calculate Cohen's kappa, which corrects agreement for chance."""
    number_of_items = len(annotation_1)

    # Observed agreement is the proportion of exact matches.
    observed_agreement = sum(annotation_1 == annotation_2) / number_of_items

    # Expected agreement uses how often each annotator selected each label.
    labels = set(annotation_1) | set(annotation_2)
    expected_agreement = 0

    for label in labels:
        proportion_1 = sum(annotation_1 == label) / number_of_items
        proportion_2 = sum(annotation_2 == label) / number_of_items
        expected_agreement += proportion_1 * proportion_2

    if math.isclose(expected_agreement, 1.0):
        return np.nan

    return (
        (observed_agreement - expected_agreement)
        / (1 - expected_agreement)
    )


def krippendorffs_alpha(annotation_1, annotation_2):
    """Calculate Krippendorff's alpha for nominal category labels."""
    number_of_items = len(annotation_1)

    # Observed disagreement is the proportion of annotation pairs that differ.
    observed_disagreement = sum(annotation_1 != annotation_2) / number_of_items

    # Pool both annotators' labels to calculate disagreement expected by chance.
    all_annotations = pd.concat([
        pd.Series(annotation_1),
        pd.Series(annotation_2),
    ])
    label_counts = all_annotations.value_counts()
    total_annotations = len(all_annotations)

    expected_agreement = sum(
        count * (count - 1) for count in label_counts
    ) / (total_annotations * (total_annotations - 1))
    expected_disagreement = 1 - expected_agreement

    if math.isclose(expected_disagreement, 0.0):
        return np.nan

    return 1 - (observed_disagreement / expected_disagreement)


def bootstrap_alpha_confidence_interval(annotation_1, annotation_2):
    """Calculate a bootstrapped 95% confidence interval for alpha."""
    random_generator = np.random.default_rng(RANDOM_SEED)
    number_of_items = len(annotation_1)
    bootstrap_alphas = []

    for _ in range(BOOTSTRAP_SAMPLES):
        # Sample review positions with replacement. A position selects both
        # annotations for that review, so the annotator pair stays together.
        sampled_positions = random_generator.integers(
            0, number_of_items, size=number_of_items
        )

        sampled_annotation_1 = annotation_1.iloc[sampled_positions]
        sampled_annotation_2 = annotation_2.iloc[sampled_positions]

        alpha = krippendorffs_alpha(
            sampled_annotation_1,
            sampled_annotation_2,
        )

        # Alpha is undefined if a rare sample contains only one label.
        if not np.isnan(alpha):
            bootstrap_alphas.append(alpha)

    lower_limit = np.percentile(bootstrap_alphas, 2.5)
    upper_limit = np.percentile(bootstrap_alphas, 97.5)

    return lower_limit, upper_limit, len(bootstrap_alphas)


def calculate_one_metrics_row(scope, topic, annotation_1, annotation_2):
    """Calculate all requested metrics for one pair of annotation columns."""
    lower_limit, upper_limit, valid_samples = (
        bootstrap_alpha_confidence_interval(annotation_1, annotation_2)
    )

    return {
        "scope": scope,
        "topic": topic,
        "n_items": len(annotation_1),
        "raw_percentage_agreement": raw_percentage_agreement(
            annotation_1, annotation_2
        ),
        "cohens_kappa": cohens_kappa(annotation_1, annotation_2),
        "krippendorffs_alpha": krippendorffs_alpha(
            annotation_1, annotation_2
        ),
        "alpha_ci_95_lower": lower_limit,
        "alpha_ci_95_upper": upper_limit,
        "bootstrap_resamples": BOOTSTRAP_SAMPLES,
        "bootstrap_valid_resamples": valid_samples,
        "resampling_unit": "review_id (paired annotated item)",
        "resampling_reason": (
            "Each review is an independent item. Resampling whole reviews "
            "keeps the two annotators' judgments paired."
        ),
    }


def calculate_and_save_metrics(merged_csv_file, metrics_csv_file):
    """Calculate overall and per-topic metrics, then save them as CSV."""
    merged_data = pd.read_csv(merged_csv_file)
    annotation_1 = merged_data["annotation_1"]
    annotation_2 = merged_data["annotation_2"]

    results = []

    # Overall metrics use the original multiclass topic labels.
    results.append(
        calculate_one_metrics_row(
            "overall",
            "ALL_TOPICS",
            annotation_1,
            annotation_2,
        )
    )

    # Per-topic metrics use one-vs-rest coding. For each topic, the annotation
    # is changed to either "present" or "absent".
    topics = sorted(set(annotation_1) | set(annotation_2))

    for topic in topics:
        topic_annotation_1 = annotation_1.apply(
            lambda label: "present" if label == topic else "absent"
        )
        topic_annotation_2 = annotation_2.apply(
            lambda label: "present" if label == topic else "absent"
        )

        results.append(
            calculate_one_metrics_row(
                "per_topic_one_vs_rest",
                topic,
                topic_annotation_1,
                topic_annotation_2,
            )
        )

    results_data = pd.DataFrame(results)
    results_data.to_csv(metrics_csv_file, index=False, float_format="%.6f")
    print(f"Saved agreement metrics to {metrics_csv_file.name}")


def main():
    # Create the output folder if it does not already exist.
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    ANNOTATION_FOLDER.mkdir(parents=True, exist_ok=True)

    first_excel_file = INPUT_FOLDER / "double_annotation_1.xlsx"
    second_excel_file = INPUT_FOLDER / "double_annotation_2.xlsx"

    first_csv_file = ANNOTATION_FOLDER / "double_annotation_1.csv"
    second_csv_file = ANNOTATION_FOLDER / "double_annotation_2.csv"
    merged_csv_file = ANNOTATION_FOLDER / "merged_double_annotations.csv"
    metrics_csv_file = OUTPUT_FOLDER / "agreement_metrics.csv"

    excel_to_csv(first_excel_file, first_csv_file)
    excel_to_csv(second_excel_file, second_csv_file)
    merge_csv_files(first_csv_file, second_csv_file, merged_csv_file)
    calculate_and_save_metrics(merged_csv_file, metrics_csv_file)


if __name__ == "__main__":
    main()
