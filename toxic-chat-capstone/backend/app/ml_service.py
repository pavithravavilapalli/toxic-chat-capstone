"""
ml_service.py — bridges the trained model (in /ml) into the live API.
Loaded once at startup (see main.py) so each request just does inference,
not a fresh model load.
"""
import re
import sys
from pathlib import Path
from functools import lru_cache

import joblib

BACKEND_DIR = Path(__file__).resolve().parent.parent
ML_DIR = BACKEND_DIR.parent / "ml"
CHECKPOINT_DIR = ML_DIR / "checkpoints"

# Reuse the exact same cleaning logic used at training time — using a
# different cleaner at inference time is a classic, silent bug.
sys.path.insert(0, str(ML_DIR))
from text_clean import clean_text  # noqa: E402


class ToxicityService:
    """Thin wrapper the API layer talks to. Supports multi-label classification
    checkpoint (multilabel_model.pkl) falling back to binary model if needed."""

    def __init__(self):
        multi_path = CHECKPOINT_DIR / "multilabel_model.pkl"
        model_path = CHECKPOINT_DIR / "best_model.pkl"
        vec_path = CHECKPOINT_DIR / "tfidf_vectorizer.pkl"

        if multi_path.exists():
            checkpoint = joblib.load(multi_path)
            self.is_multilabel = True
            self.models = checkpoint["models"]
            self.vectorizer = checkpoint["vectorizer"]
            self.categories = checkpoint["categories"]
            self.category_thresholds = {
                "toxic": 0.50,
                "severe_toxic": 0.30,
                "obscene": 0.50,
                "threat": 0.30,
                "insult": 0.50,
                "identity_hate": 0.30,
            }
        elif model_path.exists() and vec_path.exists():
            self.is_multilabel = False
            self.model = joblib.load(model_path)
            self.vectorizer = joblib.load(vec_path)
        else:
            raise FileNotFoundError(
                f"No trained model found at {CHECKPOINT_DIR}. "
                "Run `python train.py` or `python train_multilabel.py` inside /ml."
            )

    def classify(self, text: str) -> dict:
        cleaned = clean_text(text)
        vec = self.vectorizer.transform([cleaned])
        import numpy as np

        if getattr(self, "is_multilabel", False):
            triggered = []
            max_conf = 0.0

            for cat in self.categories:
                proba = float(self.models[cat].predict_proba(vec)[0][1])
                thresh = self.category_thresholds.get(cat, 0.50)
                if proba >= thresh:
                    triggered.append(cat)
                    if proba > max_conf:
                        max_conf = proba

            is_toxic = len(triggered) > 0
            if not is_toxic:
                toxic_prob = float(self.models["toxic"].predict_proba(vec)[0][1])
                confidence = float(1.0 - toxic_prob)
            else:
                confidence = float(max_conf)

            contributing_terms = []
            if is_toxic:
                cats_to_check = triggered if triggered else ["toxic"]
                coef_list = [
                    np.mean([cc.estimator.coef_[0] for cc in self.models[cat].calibrated_classifiers_], axis=0)
                    for cat in cats_to_check
                ]
                coefs = np.mean(coef_list, axis=0)
                non_zero_indices = vec.nonzero()[1]
                feature_names = self.vectorizer.get_feature_names_out()

                contributions = []
                for idx in non_zero_indices:
                    word = feature_names[idx]
                    tfidf_val = vec[0, idx]
                    coef = coefs[idx]
                    contrib = tfidf_val * coef
                    if contrib > 0:
                        contributions.append((word, contrib))

                contributions.sort(key=lambda x: x[1], reverse=True)
                contributing_terms = [word for word, contrib in contributions[:5]]

            return {
                "is_toxic": is_toxic,
                "toxicity_category": ",".join(triggered) if triggered else "none",
                "toxicity_categories": triggered,
                "confidence_score": round(confidence, 4),
                "contributing_terms": contributing_terms,
            }
        else:
            proba = self.model.predict_proba(vec)[0]  # [P(non-toxic), P(toxic)]
            is_toxic = bool(proba[1] >= 0.5)
            confidence = float(proba[1] if is_toxic else proba[0])

            contributing_terms = []
            if is_toxic:
                coefs = np.mean([cc.estimator.coef_[0] for cc in self.model.calibrated_classifiers_], axis=0)
                non_zero_indices = vec.nonzero()[1]
                feature_names = self.vectorizer.get_feature_names_out()

                contributions = []
                for idx in non_zero_indices:
                    word = feature_names[idx]
                    tfidf_val = vec[0, idx]
                    coef = coefs[idx]
                    contrib = tfidf_val * coef
                    if contrib > 0:
                        contributions.append((word, contrib))

                contributions.sort(key=lambda x: x[1], reverse=True)
                contributing_terms = [word for word, contrib in contributions[:5]]

            return {
                "is_toxic": is_toxic,
                "toxicity_category": "toxic" if is_toxic else "none",
                "toxicity_categories": ["toxic"] if is_toxic else [],
                "confidence_score": round(confidence, 4),
                "contributing_terms": contributing_terms,
            }


@lru_cache(maxsize=1)
def get_toxicity_service() -> ToxicityService:
    """Cached singleton — the model loads once per process, not once per request."""
    return ToxicityService()
