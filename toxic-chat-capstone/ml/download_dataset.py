import subprocess
import sys
from pathlib import Path

# Install datasets if not installed
try:
    import datasets
except ImportError:
    print("Installing Hugging Face datasets library...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "datasets"])
    import datasets

import pandas as pd
from datasets import load_dataset

print("Downloading dataset from Hugging Face...")
# Try the Jigsaw dataset first
try:
    print("Loading thesofakillers/jigsaw-toxic-comment-classification-challenge...")
    dataset = load_dataset("thesofakillers/jigsaw-toxic-comment-classification-challenge", split="train")
    df = pd.DataFrame(dataset)
    print("Mapping Jigsaw dataset columns...")
    label_cols = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"]
    df["label"] = df[label_cols].any(axis=1).astype(int)
    
    # Save binary version
    out_binary = Path(__file__).parent / "data" / "jigsaw_binary.csv"
    out_binary.parent.mkdir(exist_ok=True)
    df_binary = df[["comment_text", "label"]]
    df_binary.to_csv(out_binary, index=False)
    print(f"Saved {len(df_binary)} rows to {out_binary}")
    
    # Save multilabel version
    out_multi = Path(__file__).parent / "data" / "jigsaw_multilabel.csv"
    df_multi = df[["comment_text", "label"] + label_cols]
    df_multi.to_csv(out_multi, index=False)
    print(f"Saved {len(df_multi)} rows to {out_multi}")
except Exception as e:
    print(f"Failed to download Jigsaw dataset: {e}")
    print("Attempting to fallback to lmsys/toxic-chat dataset...")
    # fallback to lmsys/toxic-chat
    dataset = load_dataset("lmsys/toxic-chat", "toxicchat0124", split="train")
    df = pd.DataFrame(dataset)
    print("Mapping Toxic-Chat dataset columns...")
    df = df.rename(columns={"user_input": "comment_text", "toxicity": "label"})
    label_cols = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"]
    for col in label_cols:
        if col not in df.columns:
            df[col] = df["label"] if col == "toxic" else 0
    
    out_binary = Path(__file__).parent / "data" / "jigsaw_binary.csv"
    out_binary.parent.mkdir(exist_ok=True)
    df[["comment_text", "label"]].to_csv(out_binary, index=False)
    
    out_multi = Path(__file__).parent / "data" / "jigsaw_multilabel.csv"
    df[["comment_text", "label"] + label_cols].to_csv(out_multi, index=False)
    print(f"Saved fallback dataset to {out_multi}")
