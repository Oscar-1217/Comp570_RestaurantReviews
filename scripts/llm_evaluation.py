"""Annotate the double-annotated reviews with an LLM and compare it with the gold standard."""

import argparse
import json
import os
from pathlib import Path

import pandas as pd
from openai import OpenAI

from annotation_formats import TOPICS
from double_annotation_agreement import calculate_one_metrics_row


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CODEBOOK = PROJECT_ROOT / "docs/annotation_codebook/annotation_codebook_v2.md"

# Gemini is called through Google's OpenAI-compatible endpoint, so the openai
# package is used with a different address and key.
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-2.5-flash-lite"

# Codebook v2 was written while adjudicating the double-annotated reviews, and
# it quotes or paraphrases some of them as examples, so the prompt contains
# their answers. They are kept but flagged, and agreement is also reported
# without them. Each one was checked by hand against the codebook.
QUOTED_IN_CODEBOOK = {
    "GM31_002": 'Paraphrased in T1 "Quality versus price".',
    "UE49_004": 'Quoted in T1 "Quality versus price".',
    "DD03_001": 'Paraphrased in T2 "Quantity versus price".',
    "UE28_004": 'Quoted in T5 "Short value evaluations".',
    "UE06_002": 'Matches the T8 example "Perfect!".',
    "UE03_003": 'Quoted in T8 "Unspecified praise" and the tie-breaking table.',
    "DD43_002": 'Paraphrased in T8 "Loyalty and availability".',
}

INSTRUCTIONS = """You are annotating restaurant reviews from Google Maps, Uber Eats, and DoorDash.
Follow the codebook below exactly. Assign exactly one primary topic to each review,
using the topic definitions and the tie-breaking rules in order.
Answer with the topic name only, chosen from the allowed list.

"""


def load_gold_reviews():
    """Load the double-annotated reviews with both human labels and the gold label."""
    double = pd.read_csv(
        PROJECT_ROOT / "data/annotation/csv/merged_double_annotations.csv"
    )
    final = pd.read_csv(
        PROJECT_ROOT / "data/annotation/final/final_annotations.csv"
    )

    # The final annotations already hold the adjudicated label for these reviews.
    data = double.merge(
        final[["review_id", "annotation"]].rename(columns={"annotation": "gold"}),
        on="review_id",
        how="left",
        validate="one_to_one",
    )
    if data["gold"].isna().any():
        raise ValueError("Some double-annotated reviews have no gold label.")

    data["humans_agreed"] = data["annotation_1"] == data["annotation_2"]
    data["quoted_in_codebook"] = data["review_id"].isin(QUOTED_IN_CODEBOOK)
    return data


def build_prompt():
    return INSTRUCTIONS + CODEBOOK.read_text(encoding="utf-8")


def annotate(reviews, prompt, model, output_file):
    """Ask the LLM for one topic per review.

    reviews must contain only review_id and review, so no human or gold label
    can reach the model. Answers are saved after every review, and reviews
    already in output_file are skipped, so an interrupted run can continue
    without paying twice.
    """
    if list(reviews.columns) != ["review_id", "review"]:
        raise ValueError("Only review_id and review may be passed to the model.")

    if output_file.exists():
        done = pd.read_csv(output_file)
    else:
        done = pd.DataFrame(columns=["review_id", "llm", "model_version"])

    # The key is read from the environment so it is never saved in the code.
    # Extra retries wait out free-tier rate limits.
    client = OpenAI(api_key=os.environ["GEMINI_API_KEY"],
                    base_url=GEMINI_BASE_URL, max_retries=10)
    answer_format = {
        "type": "json_schema",
        "json_schema": {
            "name": "topic_annotation",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"topic": {"type": "string", "enum": TOPICS}},
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
    }

    for _, row in reviews.iterrows():
        if row["review_id"] in set(done["review_id"]):
            continue
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format=answer_format,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"Review: {row['review']}"},
            ],
        )
        topic = json.loads(response.choices[0].message.content)["topic"]
        done.loc[len(done)] = [row["review_id"], topic, response.model]
        done.to_csv(output_file, index=False, encoding="utf-8-sig")
        print(f"{row['review_id']}: {topic}")

    return done


def agreement_metrics(data):
    """LLM-versus-gold agreement, using the statistics applied to the humans.

    Human-versus-human and LLM-versus-each-annotator rows on the same reviews
    are added for comparison, and LLM-versus-gold is repeated without the
    reviews whose answers the codebook reveals.
    """
    rows = []
    not_quoted = data[~data["quoted_in_codebook"]]
    comparisons = {
        "llm_vs_gold": (data, "llm", "gold"),
        "llm_vs_gold_not_quoted_in_codebook": (not_quoted, "llm", "gold"),
        "annotator_1_vs_annotator_2": (data, "annotation_1", "annotation_2"),
        "llm_vs_annotator_1": (data, "llm", "annotation_1"),
        "llm_vs_annotator_2": (data, "llm", "annotation_2"),
    }
    for comparison, (subset, first, second) in comparisons.items():
        rows.append({"comparison": comparison, **calculate_one_metrics_row(
            "overall", "ALL_TOPICS",
            subset[first].reset_index(drop=True),
            subset[second].reset_index(drop=True),
        )})

    # Per-topic one-vs-rest results, as for the human annotators.
    for topic in TOPICS:
        rows.append({"comparison": "llm_vs_gold", **calculate_one_metrics_row(
            "per_topic_one_vs_rest",
            topic,
            data["llm"].apply(lambda label: "present" if label == topic else "absent"),
            data["gold"].apply(lambda label: "present" if label == topic else "absent"),
        )})
    return pd.DataFrame(rows)


def topic_errors(data):
    """Per-topic counts, precision, and recall, to show which topics the LLM over- or under-uses."""
    rows = []
    for topic in TOPICS:
        gold_count = (data["gold"] == topic).sum()
        llm_count = (data["llm"] == topic).sum()
        both = ((data["gold"] == topic) & (data["llm"] == topic)).sum()
        rows.append({
            "topic": topic,
            "gold_count": gold_count,
            "llm_count": llm_count,
            "correct": both,
            "precision": both / llm_count if llm_count else float("nan"),
            "recall": both / gold_count if gold_count else float("nan"),
        })
    return pd.DataFrame(rows)


def error_breakdown(data):
    """LLM accuracy by platform, by whether the two humans agreed, and by
    whether the codebook quotes the review."""
    correct = data["llm"] == data["gold"]
    rows = []
    for group_name, groups in [
        ("platform", data["platform"]),
        ("humans_agreed", data["humans_agreed"]),
        ("quoted_in_codebook", data["quoted_in_codebook"]),
    ]:
        for value, group_correct in correct.groupby(groups):
            rows.append({
                "group": group_name,
                "value": value,
                "n": len(group_correct),
                "llm_accuracy": group_correct.mean(),
            })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"Gemini model name (default: {DEFAULT_MODEL}).")
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "results/annotation_analysis/llm_evaluation")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    reviews = load_gold_reviews()
    print(f"Evaluating {len(reviews)} double-annotated reviews "
          f"({len(QUOTED_IN_CODEBOOK)} quoted in codebook v2 are flagged).")

    # Save the exact prompt for the Methods section.
    prompt = build_prompt()
    (args.output / "llm_prompt.txt").write_text(prompt, encoding="utf-8")

    # The model sees only the review text; labels are joined back afterwards.
    answers = annotate(reviews[["review_id", "review"]], prompt, args.model,
                       args.output / "llm_raw_answers.csv")
    data = reviews.merge(answers, on="review_id", how="left", validate="one_to_one")
    data["correct"] = data["llm"] == data["gold"]

    pd.DataFrame(
        [{"review_id": review_id, "reason": reason}
         for review_id, reason in QUOTED_IN_CODEBOOK.items()]
    ).to_csv(args.output / "llm_quoted_reviews.csv", index=False, encoding="utf-8-sig")

    tables = {
        "llm_annotations.csv": data[[
            "review_id", "platform", "review", "annotation_1", "annotation_2",
            "humans_agreed", "quoted_in_codebook", "gold", "llm", "correct",
            "model_version",
        ]],
        "llm_agreement_metrics.csv": agreement_metrics(data),
        # Rows are gold labels, columns are LLM labels, in codebook order.
        "llm_confusion_matrix.csv": pd.crosstab(
            data["gold"], data["llm"], rownames=["gold"], colnames=["llm"]
        ).reindex(index=TOPICS, columns=TOPICS, fill_value=0).reset_index(),
        "llm_topic_errors.csv": topic_errors(data),
        "llm_error_breakdown.csv": error_breakdown(data),
    }

    for file_name, table in tables.items():
        if file_name != "llm_annotations.csv":
            print(f"\n{file_name}")
            print(table.drop(columns=["resampling_unit", "resampling_reason"],
                             errors="ignore")
                  .to_string(index=False, float_format="{:.3f}".format))
        table.to_csv(args.output / file_name, index=False,
                     encoding="utf-8-sig", float_format="%.4f")
    print(f"\nSaved results to {args.output}")


if __name__ == "__main__":
    main()
