"""
pipeline.py — Phase 3: Data Extraction, Cleaning & Pipeline Engineering.

Runs as a single script: raw SQLite database -> analysis-ready CSV + data dictionary.

Usage:
    cd analytics
    python src/pipeline.py

Reads:  ../data/toxic_chat.db        (created by backend/seed.py)
Writes: ../data/cleaned_messages.csv
        ../data/data_dictionary.md
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # project root
DB_PATH = ROOT / "data" / "toxic_chat.db"
OUT_CSV = ROOT / "data" / "cleaned_messages.csv"
OUT_DICT = ROOT / "data" / "data_dictionary.md"


def extract(db_path: Path) -> pd.DataFrame:
    if not db_path.exists():
        sys.exit(
            f"Database not found at {db_path}\n"
            "Run the backend first: cd ml && python train.py, then cd ../backend && python seed.py"
        )
    with sqlite3.connect(db_path) as conn:
        messages = pd.read_sql_query("SELECT * FROM messages", conn)
        users = pd.read_sql_query("SELECT * FROM users", conn)
    df = messages.merge(
        users[["id", "username", "warning_count", "is_banned"]],
        left_on="user_id", right_on="id", suffixes=("", "_user"),
    )
    df = df.drop(columns=["id_user"])
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # --- Nulls ---
    df = df.dropna(subset=["message_text", "created_at", "username"])

    # --- Duplicates ---
    df = df.drop_duplicates(subset=["id"])

    # --- Datatypes ---
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df = df.dropna(subset=["created_at"])
    df["is_toxic"] = df["is_toxic"].astype(bool)
    df["is_banned"] = df["is_banned"].astype(bool)
    df["confidence_score"] = pd.to_numeric(df["confidence_score"], errors="coerce")
    df = df.dropna(subset=["confidence_score"])

    # --- Invalid values ---
    # Confidence scores must be in [0, 1]; anything else is a bad row.
    df = df[(df["confidence_score"] >= 0) & (df["confidence_score"] <= 1)]
    # Empty-string messages slipped past validation elsewhere shouldn't be analyzed as content.
    df = df[df["message_text"].str.strip().str.len() > 0]

    # --- Feature engineering ---
    df["message_date"] = df["created_at"].dt.date.astype(str)
    df["message_hour"] = df["created_at"].dt.hour
    df["message_weekday"] = df["created_at"].dt.day_name()
    df["message_length"] = df["message_text"].str.len()
    df["warning_bucket"] = pd.cut(
        df["warning_count"], bins=[-1, 0, 1, 2, np.inf],
        labels=["0", "1", "2", "3+"],
    )

    after = len(df)
    print(f"Cleaning: {before} rows -> {after} rows ({before - after} dropped)")
    return df.reset_index(drop=True)


def write_data_dictionary(df: pd.DataFrame, path: Path):
    lines = [
        "# Data Dictionary — cleaned_messages.csv",
        "",
        "Generated automatically by `analytics/src/pipeline.py`.",
        "",
        "| Column | Type | Description |",
        "|---|---|---|",
        "| id | int | Primary key from the source `messages` table |",
        "| user_id | int | Foreign key to `users` |",
        "| message_text | string | Raw message content |",
        "| is_toxic | bool | Model classification |",
        "| toxicity_category | string | 'toxic' or 'none' |",
        "| confidence_score | float | Model confidence in [0, 1] |",
        "| created_at | datetime | Message timestamp |",
        "| username | string | Author's username |",
        "| warning_count | int | Author's cumulative warning count at export time |",
        "| is_banned | bool | Whether the author is currently banned |",
        "| message_date | string | Date bucket, derived from created_at |",
        "| message_hour | int | Hour of day (0-23), derived from created_at |",
        "| message_weekday | string | Day name, derived from created_at |",
        "| message_length | int | Character length of message_text |",
        "| warning_bucket | category | Binned warning_count (0 / 1 / 2 / 3+) |",
        "",
        f"**Row count after cleaning:** {len(df)}",
    ]
    path.write_text("\n".join(lines))


def main():
    raw = extract(DB_PATH)
    cleaned = clean(raw)
    cleaned.to_csv(OUT_CSV, index=False)
    write_data_dictionary(cleaned, OUT_DICT)
    print(f"Wrote {OUT_CSV}")
    print(f"Wrote {OUT_DICT}")


if __name__ == "__main__":
    main()
