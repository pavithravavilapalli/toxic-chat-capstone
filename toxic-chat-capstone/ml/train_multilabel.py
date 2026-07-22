"""
train_multilabel.py — Trains 6 separate calibrated LinearSVC classifiers (one per category)
for multi-label toxicity classification on the Jigsaw dataset.

Categories: toxic, severe_toxic, obscene, threat, insult, identity_hate

Usage:
    cd ml
    python train_multilabel.py --data data/jigsaw_multilabel.csv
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
CATEGORIES = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"]


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "comment_text" not in df.columns:
        raise ValueError(f"{path} must have column 'comment_text'. Found: {list(df.columns)}")
    for cat in CATEGORIES:
        if cat not in df.columns:
            raise ValueError(f"Missing category column '{cat}' in {path}")
        df[cat] = df[cat].astype(int)
    df = df.dropna(subset=["comment_text"])
    return df


def train_multilabel(df: pd.DataFrame, test_size: float = 0.25, random_state: int = 42):
    print("Cleaning text...")
    df["clean_text"] = df["comment_text"].apply(clean_text)
    df = df[df["clean_text"].str.len() > 0]

    train_df, test_df = train_test_split(
        df, test_size=test_size, random_state=random_state
    )

    print("Fitting TfidfVectorizer...")
    vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=1)
    X_train_vec = vectorizer.fit_transform(train_df["clean_text"])
    X_test_vec = vectorizer.transform(test_df["clean_text"])

    models = {}
    metrics_per_cat = {}

    print(f"\nTraining {len(CATEGORIES)} category classifiers...")
    for cat in CATEGORIES:
        y_train = train_df[cat]
        y_test = test_df[cat]
        
        pos_train = y_train.sum()
        pos_test = y_test.sum()
        
        base_svm = LinearSVC(class_weight="balanced", max_iter=5000, random_state=random_state)
        n_splits = min(3, max(2, pos_train))
        model = CalibratedClassifierCV(base_svm, cv=n_splits)
        model.fit(X_train_vec, y_train)

        y_pred = model.predict(X_test_vec)
        
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        acc = accuracy_score(y_test, y_pred)
        cm = confusion_matrix(y_test, y_pred).tolist()

        models[cat] = model
        metrics_per_cat[cat] = {
            "positives_test": int(pos_test),
            "accuracy": round(float(acc), 4),
            "precision": round(float(prec), 4),
            "recall": round(float(rec), 4),
            "f1_score": round(float(f1), 4),
            "confusion_matrix": cm,
        }
        
        print(f"[{cat.upper()}] Test Positives: {pos_test} | Precision: {prec:.4f} | Recall: {rec:.4f} | F1: {f1:.4f}")

    checkpoint_data = {
        "models": models,
        "vectorizer": vectorizer,
        "categories": CATEGORIES,
        "metrics": metrics_per_cat,
    }

    out_file = CHECKPOINT_DIR / "multilabel_model.pkl"
    joblib.dump(checkpoint_data, out_file)
    print(f"\nSaved multi-label model checkpoint to {out_file}")

    json_metrics_file = CHECKPOINT_DIR / "multilabel_metrics.json"
    with open(json_metrics_file, "w") as f:
        json.dump(metrics_per_cat, f, indent=2)
    print(f"Saved metrics JSON to {json_metrics_file}")

    return checkpoint_data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/jigsaw_multilabel.csv")
    args = parser.parse_args()

    print(f"Loading dataset: {args.data}...")
    df = load_data(args.data)
    print(f"Loaded {len(df)} rows.")

    train_multilabel(df)


if __name__ == "__main__":
    main()
