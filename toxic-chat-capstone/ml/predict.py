"""
predict.py — loads the trained checkpoints and classifies new text.
Used standalone for testing, and imported by the backend's ml_service.

Usage:
    python predict.py "you are so stupid"
"""
import sys
from pathlib import Path

import joblib

from text_clean import clean_text

CHECKPOINT_DIR = Path(__file__).parent / "checkpoints"


import numpy as np


def get_contributing_terms(vectorizer, vec, model_or_models, is_toxic: bool, top_n: int = 5) -> list[str]:
    """Extract top N words/n-grams that positively contributed to toxic classification."""
    if not is_toxic:
        return []

    if isinstance(model_or_models, dict):
        coef_list = [
            np.mean([cc.estimator.coef_[0] for cc in m.calibrated_classifiers_], axis=0)
            for m in model_or_models.values()
            if hasattr(m, "calibrated_classifiers_")
        ]
        if not coef_list:
            return []
        coefs = np.mean(coef_list, axis=0)
    elif hasattr(model_or_models, "calibrated_classifiers_"):
        coefs = np.mean([cc.estimator.coef_[0] for cc in model_or_models.calibrated_classifiers_], axis=0)
    elif hasattr(model_or_models, "coef_"):
        coefs = model_or_models.coef_[0]
    else:
        return []

    non_zero_indices = vec.nonzero()[1]
    feature_names = vectorizer.get_feature_names_out()

    contributions = []
    for idx in non_zero_indices:
        word = feature_names[idx]
        tfidf_val = vec[0, idx]
        coef = coefs[idx]
        contrib = tfidf_val * coef
        if contrib > 0:
            contributions.append((word, contrib))

    contributions.sort(key=lambda x: x[1], reverse=True)
    return [word for word, contrib in contributions[:top_n]]


class ToxicityClassifier:
    def __init__(self, checkpoint_dir: Path = CHECKPOINT_DIR):
        multi_path = checkpoint_dir / "multilabel_model.pkl"
        model_path = checkpoint_dir / "best_model.pkl"
        vec_path = checkpoint_dir / "tfidf_vectorizer.pkl"

        if multi_path.exists():
            checkpoint = joblib.load(multi_path)
            self.is_multilabel = True
            self.models = checkpoint["models"]
            self.vectorizer = checkpoint["vectorizer"]
            self.categories = checkpoint["categories"]
        elif model_path.exists() and vec_path.exists():
            self.is_multilabel = False
            self.model = joblib.load(model_path)
            self.vectorizer = joblib.load(vec_path)
        else:
            raise FileNotFoundError(
                f"No trained model found in {checkpoint_dir}. Run train.py or train_multilabel.py first."
            )

    def predict(self, text: str) -> dict:
        cleaned = clean_text(text)
        vec = self.vectorizer.transform([cleaned])

        if getattr(self, "is_multilabel", False):
            triggered = []
            max_conf = 0.0
            for cat in self.categories:
                proba = float(self.models[cat].predict_proba(vec)[0][1])
                if proba >= 0.50:
                    triggered.append(cat)
                    if proba > max_conf:
                        max_conf = proba

            is_toxic = len(triggered) > 0
            confidence = max_conf if is_toxic else float(1.0 - float(self.models["toxic"].predict_proba(vec)[0][1]))
            contributing_terms = get_contributing_terms(
                self.vectorizer, vec, {cat: self.models[cat] for cat in (triggered or ["toxic"])}, is_toxic
            )

            return {
                "is_toxic": is_toxic,
                "toxicity_category": ",".join(triggered) if triggered else "none",
                "toxicity_categories": triggered,
                "confidence_score": round(confidence, 4),
                "contributing_terms": contributing_terms,
            }
        else:
            proba = self.model.predict_proba(vec)[0]
            is_toxic = bool(proba[1] >= 0.5)
            confidence = float(proba[1] if is_toxic else proba[0])
            contributing_terms = get_contributing_terms(self.vectorizer, vec, self.model, is_toxic)

            return {
                "is_toxic": is_toxic,
                "toxicity_category": "toxic" if is_toxic else "none",
                "toxicity_categories": ["toxic"] if is_toxic else [],
                "confidence_score": round(confidence, 4),
                "contributing_terms": contributing_terms,
            }


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "you are so stupid"
    clf = ToxicityClassifier()
    result = clf.predict(text)
    print(f"Input: {text!r}")
    print(result)

