# Slide 1: Toxic Chat Detection & Moderation Platform
## Capstone Project Presentation
**Presenter:** Antigravity AI
**Date:** July 14, 2026

*   **Core Solution:** A fully integrated platform for real-time toxic chat classification, user warnings/banning, and business analytics.
*   **Technology Stack:** Python, FastAPI, SQLite, Scikit-learn, Pandas, Seaborn, and Plotly.
*   **Deliverables:** Live moderation API, machine learning training pipeline, automated data cleaning pipeline, and an interactive EDA insights dashboard.

---

# Slide 2: Platform Objectives & User Needs
## Aligning Technology with Business Needs

*   **Target Users:**
    *   *Moderators / Community Managers:* Need a live dashboard to monitor toxic traffic, trace warning history, and view active bans.
    *   *Business Stakeholders:* Need data-backed insights to optimize safety policies (e.g., escalations, staffing).
*   **Analytical Business Questions:**
    1.  What is the overall toxicity rate, and does it spike?
    2.  Which toxicity classifications are present?
    3.  Do warnings actually act as a deterrent, or do repeat offenders escalate?
    4.  What are the temporal (day/hour) patterns of toxic chat?

---

# Slide 3: System Architecture
## Isolated Components, Unified Python Stack

```
   Browser (Dashboard & Chat Client)
                  |
                  v
       FastAPI Application (app/)
                  |
        +---------+---------+
        |                   |
        v                   v
     SQLite DB         ML Service
(data/toxic_chat.db)  (ml/checkpoints/)
        |                   ^
        v (extract)         | (load model)
 analytics/src/pipeline.py  |
        |                   |
        v (clean CSV)       |
   Jupyter Notebook  <-- ml/train.py
```

*   **Benefits:** In-process inference using FastAPI keeps message latency low (<150ms) without multi-language plumbing.

---

# Slide 4: ML Retraining & Dataset
## Resolving Shipped Model Limitations

*   **Initial Constraint:** The system shipped with a binary classifier trained on a dummy 50-row smoke-test dataset (unfit for production).
*   **The Upgrade:**
    *   We retrained the classifier on **159,571 comments** from the Kaggle Jigsaw Toxic Comment Classification Challenge.
    *   Mapped and collapsed 6 toxicity labels (*toxic, severe_toxic, obscene, threat, insult, identity_hate*) into a binary target.
*   **Retrained Model Performance (Calibrated LinearSVC):**
    *   **Accuracy:** 95.83%
    *   **Precision:** 89.69%
    *   **Recall:** 66.72%
    *   **F1-Score:** 76.52%
*   **Tradeoff & Limitations Note:** Recall (66.72%) is lower than precision (89.69%), operating conservatively to avoid false positives. In chat moderation, false accusations (banning innocent users) are costlier than a missed message, making high precision a deliberate, reasonable tradeoff. However, lower recall remains a known limitation targeted for future improvement (e.g., class rebalancing, threshold tuning, or transformer sequence models).


---

# Slide 5: Data Analytics Pipeline
## raw SQLite -> Analysis-ready Dataset

*   **Extraction & Cleaning (`analytics/src/pipeline.py`):**
    1.  *Extraction:* Extracts 554 messages, joining message history with user warning/ban profiles.
    2.  *Null & Duplicate Handling:* Filters out empty messages, drops duplicate message IDs, and removes invalid timestamps.
    3.  *Data Types & Range Validation:* Coerces confidence scores, enforces range checks `[0, 1]`, and casts flags to booleans.
    4.  *Feature Engineering:* Generates message date, hour, day name, text length, and groups warnings into buckets (`0`, `1`, `2`, `3+`).
*   **Artifacts Generated:** `cleaned_messages.csv` and `data_dictionary.md` containing schema definitions.

---

# Slide 6: Finding 1 — Toxicity Rate Trends
## Message Volume vs. Toxicity Percentage

*   **Overall Toxicity Rate:** Stable around a baseline of **19.86%** (110 out of 554 messages).
*   **Observation:** Because daily message volumes are relatively small, the daily toxicity rate exhibits normal statistical noise.
*   **Daily Spikes:** Spikes of up to **33.33%** are observed on specific days, but do not indicate systemic failures.
*   **Policy Recommendation:** Monitor safety performance using a 7-day rolling moving average rather than reacting to minor day-to-day fluctuations.

---

# Slide 7: Finding 2 — Multi-Label Category Breakdown
## Real-Time Subcategory Classification Capabilities

*   **Multi-Label Intelligence:** The live classifier independently evaluates messages across 6 subcategories (*toxic*, *severe_toxic*, *obscene*, *threat*, *insult*, *identity_hate*).
*   **Per-Category Breakdown (564 total messages):**
    *   **Clean Messages:** 446 messages (79.08%)
    *   **General Toxic:** 118 messages (20.92%)
    *   **Insult:** 64 messages
    *   **Obscene:** 27 messages
    *   **Threat:** 3 messages
    *   **Severe Toxic / Identity Hate:** 0 messages
*   **Operational Capability:** Enables granular automated moderation — routine profanity or insults trigger temporary mutes, while direct threats (3 instances) trigger immediate fast-track suspensions.

---

# Slide 8: Finding 3 — Deterrence vs. Recidivism
## Does Toxicity Recur as Warnings Accumulate?

*   **Toxicity Rate by Warning Bucket:**
    *   **0 Warnings:** 0.00% toxicity rate (31 messages)
    *   **1 Warning:** 8.97% toxicity rate (78 messages)
    *   **2 Warnings:** 17.93% toxicity rate (145 messages)
    *   **3+ Warnings:** 25.67% toxicity rate (300 messages)
*   **Insight:** There is a clear pattern of escalation. Repeat offenders do *not* self-correct; their rate of toxicity increases steadily, reaching **25.67%** at 3+ warnings compared to 17.93% at 2 warnings.
*   **Recommendation:** Retain the 3-warning ban threshold, and introduce a temporary 24-hour mute at 2 warnings to disrupt toxic escalation before a permanent ban is triggered.

---

# Slide 9: Finding 4 — Temporal Spikes
## Weekly Peaks and Hourly Surges

*   **Weekly Pattern:** Toxicity rates peak mid-week and on Saturday:
    *   **Tuesday:** 27.85% toxicity rate (highest)
    *   **Wednesday:** 20.93% toxicity rate
    *   **Saturday:** 19.44% toxicity rate
    *   *Other days hover around a baseline of 17.6%.*
*   **Hourly Pattern:** Significant toxicity spikes occur during:
    *   *Mid-Afternoon:* 3:00 PM average of 45.83%
    *   *Late Night:* 1:00 AM average of 37.50%
    *   *Late Afternoon:* 4:00 PM average of 35.29%
    *   *Early Morning:* 4:00 AM average of 32.00%

---

# Slide 10: Summary Recommendations
## Actionable Business Strategy

1.  **Staffing Optimization:** Allocate moderation resources (human reviewers) to cover peak windows: Tuesday/Wednesday afternoons (1:00 PM to 4:00 PM) and late-night/early-morning windows (1:00 AM to 4:00 AM).
2.  **Safety Policy Adjustment:** Implement a temporary "cool-down" mute of 24 hours when a user hits 2 warnings. Do not wait for the 3rd warning to take containment action.
3.  **Model Evolution:** Support multi-label classification to route severe infractions (threats, identity hate) directly to bans, bypassing the warning count.
4.  **UI Metrics Integration:** Feed the 7-day rolling toxicity rate directly into the moderation dashboard to identify system-level surges.

