"""
train.py — Phase 4: trains the toxicity classifier.

IMPORTANT: ml/data/sample_labeled_data.csv is a ~50-row SMOKE-TEST dataset only,
meant to prove the pipeline runs end-to-end. It is far too small to produce a
model that generalizes. Before Day 8, replace it with a real labeled dataset —
the standard choice is the Kaggle "Jigsaw Toxic Comment Classification
Challenge" dataset (column: comment_text, label columns: toxic, severe_toxic,
obscene, threat, insult, identity_hate). This script expects a binary `label`
column (1 = toxic, 0 = not), so if you use Jigsaw's multi-label columns,
collapse them first: label = 1 if any of the 6 columns is 1, else 0.

Usage:
    cd ml
    python train.py --data data/sample_labeled_data.csv
    python train.py --data data/jigsaw_binary.csv     # once you have real data
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    confusion_matrix, classification_report,
)
from sklearn.model_selection import train_test_split
from sklearn.svm import LinearSVC

from text_clean import clean_text

CHECKPOINT_DIR = Path(__file__).parent / "checkpoints"
CHECKPOINT_DIR.mkdir(exist_ok=True)


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "comment_text" not in df.columns or "label" not in df.columns:
        raise ValueError(
            f"{path} must have columns 'comment_text' and 'label'. Found: {list(df.columns)}"
        )
    df = df.dropna(subset=["comment_text", "label"])
    df["label"] = df["label"].astype(int)
    return df


def train(df: pd.DataFrame, test_size: float = 0.25, random_state: int = 42):
    df["clean_text"] = df["comment_text"].apply(clean_text)
    df = df[df["clean_text"].str.len() > 0]

    X_train, X_test, y_train, y_test = train_test_split(
        df["clean_text"], df["label"],
        test_size=test_size, random_state=random_state,
        stratify=df["label"] if df["label"].nunique() > 1 else None,
    )

    vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=1)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    # CalibratedClassifierCV wraps LinearSVC so we get predict_proba (needed
    # for the confidence_score field the API returns) — plain LinearSVC only
    # gives a decision-function distance, not a probability.
    n_splits = min(3, y_train.value_counts().min()) if y_train.nunique() > 1 else 2
    n_splits = max(n_splits, 2)
    base_svm = LinearSVC(class_weight="balanced", max_iter=5000)
    model = CalibratedClassifierCV(base_svm, cv=n_splits)
    model.fit(X_train_vec, y_train)

    y_pred = model.predict(X_test_vec)
    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "f1_score": round(f1_score(y_test, y_pred, zero_division=0), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }
    report = classification_report(y_test, y_pred, zero_division=0)
    return model, vectorizer, metrics, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/sample_labeled_data.csv")
    args = parser.parse_args()

    print(f"Loading {args.data} ...")
    df = load_data(args.data)
    print(f"Loaded {len(df)} labeled rows "
          f"({df['label'].sum()} toxic / {len(df) - df['label'].sum()} non-toxic)")

    if len(df) < 200:
        print(
            "\n*** WARNING: fewer than 200 rows. This is fine to smoke-test the "
            "pipeline, but this model is NOT ready for real evaluation. Swap in "
            "the full Jigsaw dataset before trusting these metrics. ***\n"
        )

    model, vectorizer, metrics, report = train(df)

    joblib.dump(model, CHECKPOINT_DIR / "best_model.pkl")
    joblib.dump(vectorizer, CHECKPOINT_DIR / "tfidf_vectorizer.pkl")
    (CHECKPOINT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))

    print("\n=== Evaluation ===")
    print(report)
    print("Metrics:", json.dumps(metrics, indent=2))
    print(f"\nSaved checkpoints to {CHECKPOINT_DIR}/")


if __name__ == "__main__":
    main()
