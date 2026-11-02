"""Print and export the ten highest-scoring TF-IDF words for each topic."""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def characterize_topics(reviews):
    # Treat all reviews in each topic as one document.
    documents = reviews.groupby("annotation")["review"].apply(" ".join)
    vectorizer = TfidfVectorizer(stop_words="english")
    scores = vectorizer.fit_transform(documents).toarray()
    words = vectorizer.get_feature_names_out()

    rows = []
    for topic, topic_scores in zip(documents.index, scores):
        top_indices = topic_scores.argsort()[::-1][:10]
        for rank, index in enumerate(top_indices, start=1):
            rows.append({
                "topic": topic,
                "rank": rank,
                "word": words[index],
                "tfidf_score": topic_scores[index],
            })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=PROJECT_ROOT / "results/annotation_analysis/topic_tfidf.csv")
    args = parser.parse_args()

    reviews = pd.read_csv(
        PROJECT_ROOT / "data/annotation/final/final_annotations.csv"
    )
    df = characterize_topics(reviews)
    print(df.to_string(index=False, float_format="{:.4f}".format))
    
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False, encoding="utf-8-sig", float_format="%.4f")
    print(f"Saved topic TF-IDF scores to {args.output}")


if __name__ == "__main__":
    main()
