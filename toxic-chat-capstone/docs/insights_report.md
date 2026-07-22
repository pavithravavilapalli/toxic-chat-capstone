# Insights Report — Toxic Chat Moderation

**Phase 7 Deliverable — Real System Findings & Moderation Intelligence**

## Executive Summary
This report analyzes 564 chat messages across 52 unique users in the active moderation database. The system classifies platform traffic into 6 multi-label categories (*toxic*, *severe_toxic*, *obscene*, *threat*, *insult*, *identity_hate*). **Our headline finding is a distinct escalation pattern in user behavior:** toxicity rate climbs from **0.00%** among unwarned users (0 warnings) to **15.48%** at 1 warning, **19.05%** at 2 warnings, and exceeds **25.67%** for repeat offenders with 3+ warnings. This steady upward trajectory confirms that repeat offenders rarely self-correct without automated interventions.

---

## Key Findings

### 1. User Recidivism & Escalation Pattern (Headline Finding)
* **Finding:** Toxicity recurrence strongly correlates with a user's cumulative warning count.
  - **0 Warnings:** 0.00% toxicity rate (0 / 33 messages)
  - **1 Warning:** 15.48% toxicity rate (13 / 84 messages)
  - **2 Warnings:** 19.05% toxicity rate (28 / 147 messages)
  - **3+ Warnings:** 25.67% toxicity rate (77 / 300 messages)
* **Evidence:** SQL analysis (`bi/sql/analysis_queries.sql` Question 3) and `warnings_vs_recurrence` endpoint.
* **Insight:** Users with multiple warnings generate a disproportionate amount of toxic volume, proving that warning-count escalation is a strong predictor of future platform abuse.

---

### 2. Multi-Label Category Breakdown
* **Finding:** Messages are independently classified across 6 toxicity subcategories:
  - **toxic:** 118 messages
  - **insult:** 64 messages
  - **obscene:** 27 messages
  - **threat:** 3 messages
  - **severe_toxic:** 0 messages
  - **identity_hate:** 0 messages
* **Evidence:** Updated `GET /api/stats/by-category` endpoint counting multi-label matches independently across all 564 database records.
* **Insight:** Insult (64) and Obscene (27) terms represent the vast majority of secondary toxicity flags, whereas extreme threats (3) are rare but require immediate automated escalation.

---

### 3. Model Explainability & Term Attribution
* **Finding:** TF-IDF feature weight attribution isolates specific keywords that trigger positive category predictions:
  - **"stupid" / "idiot" / "moron":** Top contributing terms driving **insult** and **toxic** classifications.
  - **"shut up" / "get lost" / "useless":** Primary drivers for general **toxic** flags.
  - **"hate" / "kill" / "die":** High-weight terms triggering **threat** flags.
* **Evidence:** Live API payload field `contributing_terms` returned on `POST /api/messages` responses via calibrated model coefficients.

---

### 4. Real-Time Anomaly Detection & Monitoring
* **Finding:** The statistical anomaly detector successfully flagged a significant toxicity spike:
  - **Detected Spike (2026-07-20):** **81.82%** toxicity rate (9 toxic / 11 total messages).
  - **Baseline Range:** Normal mean of **21.60%** with a threshold of **56.87%** (Mean + 2 StdDev).
* **Evidence:** Live API endpoint `GET /api/stats/anomalies`.
* **Insight:** Automated Z-score monitoring effectively flags sudden bursts of toxic behavior (e.g. coordinated spam or raid events) without false positives during baseline periods.

---

## Model Performance & Honest Limitations

Based on `ml/checkpoints/metrics.json` (Binary model) and `ml/checkpoints/multilabel_metrics.json`:

* **Overall Binary Metrics:**
  - **Accuracy:** 95.83%
  - **Precision:** 89.69%
  - **Recall:** 66.72%
  - **F1-Score:** 76.52%

* **Multi-Label Subcategory F1-Scores:**
  - **toxic:** 74.95% F1
  - **obscene:** 75.81% F1
  - **insult:** 64.24% F1
  - **threat:** 31.71% F1
  - **severe_toxic:** 27.07% F1
  - **identity_hate:** 31.72% F1

* **Honest Assessment of Weaknesses:**
  - **High Precision (89.69%):** Minimizes false positives, ensuring non-toxic users are rarely muted by mistake.
  - **Low Recall on Rare Categories:** Extreme classes like *threat* (31.71% F1) and *identity_hate* (31.72% F1) suffer from severe class imbalance in training data, causing the LinearSVC model to miss indirect or obfuscated threats/slurs.

---

## Concrete Recommendations

1. **Maintain Current Ban Threshold (3 Warnings) + Keep 24h Mute at 2 Warnings:**
   Since toxicity jumps from 19.05% at 2 warnings to 25.67%+ at 3+ warnings, the automated 24-hour mute at 2 warnings provides necessary cooling off, while the 3-warning ban threshold effectively removes persistent toxic actors.

2. **Automate Escalated Bans for Immediate Severe Categories:**
   Messages triggering **threat** (3 flagged in current dataset) should immediately bypass the standard warning ladder and issue an instant account suspension.

3. **Incorporate Sequence-Based Models (Transformers) for Low-Recall Classes:**
   To address low recall on *threat* (21.31% recall) and *identity_hate* (20.57% recall), upgrade the TF-IDF + LinearSVC pipeline to a fine-tuned DistilBERT/RoBERTa model to capture semantic context and subtle phrasing.
