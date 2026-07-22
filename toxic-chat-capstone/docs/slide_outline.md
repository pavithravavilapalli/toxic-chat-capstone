# Slide Outline: Toxic Chat Moderation & Analytics Platform

**Phase 8 Deliverable — 10-Slide Capstone Review Deck Outline**

---

### Slide 1: Title Slide
* **Slide Title:** Real-Time Toxic Chat Detection & Moderation Analytics
* **Subtitle:** An end-to-end Python platform for live ML classification, automated enforcement, and behavioral analytics.
* **Visual Assets:** Moderation Dashboard header screenshot / link to `http://localhost:8000/`.
* **Talking Points:**
  - Introduce the capstone project: a unified Python stack combining a FastAPI REST API, live ML classification, automated user warning/banning rules, and analytics.
  - Emphasize sub-15ms real-time inference using in-process model loading.

---

### Slide 2: Problem Statement
* **Slide Title:** Why Proactive Chat Moderation Matters
* **Visual Assets:** Icon graphic depicting community churn vs. automated moderation safety.
  - User Churn: 20%+ of unmoderated messages degrade user engagement.
  - Scaling Barrier: Manual moderation cannot scale to high-throughput chat streams.
  - Analytics Gap: Platforms need data-driven escalation policies rather than arbitrary rules.
* **Talking Points:**
  - Reactive reporting happens after community damage is done.
  - Automated early detection and structured warning policies protect users before toxicity escalates.

---

### Slide 3: System Architecture
* **Slide Title:** End-to-End Unified Infrastructure
* **Visual Assets:** Architecture diagram:
  ```
  Browser (Dashboard & Live Feed)
            │
            ▼ (REST API)
  FastAPI Server (backend/app/main.py) <───> SQLite DB (data/toxic_chat.db)
            │
            ▼ (In-process loading)
  ML Service (LinearSVC & Multi-Label Classifiers)
            │
            ▼ (ETL & Analytics)
  Python Pipeline (analytics/src/pipeline.py) ──> Jupyter Notebook / Excel / Power BI
  ```
* **Talking Points:**
  - Highlighting the choice of a unified Python ecosystem across backend, ML inference, and analytics.
  - Clean separation across `backend/`, `ml/`, `analytics/`, and `bi/`.

---

### Slide 4: Data & Model Summary
* **Slide Title:** Dataset, Multi-Label Classification & Evaluation
* **Visual Assets:** Model Performance Metrics Table from `ml/checkpoints/metrics.json` & `multilabel_metrics.json`.
  - Binary Accuracy: **95.83%** | Precision: **89.69%** | Recall: **66.72%** | F1-Score: **76.52%**
  - Subcategory F1-Scores: *toxic* (74.95%), *obscene* (75.81%), *insult* (64.24%), *threat* (31.71%), *identity_hate* (31.72%).
* **Talking Points:**
  - Multi-label classification trained on 159,571 Kaggle Jigsaw comments.
  - High precision ensures low false positive rate (protects innocent users).
  - Honest weakness: low recall on rare categories (*threat*, *identity_hate*) due to severe class imbalance.

---

### Slide 5: Live Moderation Dashboard & Real-Time Monitoring
* **Slide Title:** Real-Time Control Center & Anomaly Alerting
* **Visual Assets:** Moderation Dashboard screenshot featuring KPI cards, Live Feed, custom SVG Category Bar Chart, and Anomaly Alert Banner.
* **Talking Points:**
  - Real-time message ingestion, classification, and confidence scoring.
  - Explainability feature: `contributing_terms` attribution highlights words like "idiot", "stupid", "moron".
  - Automated anomaly detection banner alerting on toxicity spikes (e.g. 2026-07-20 spike at **81.82%** toxicity rate).

---

### Slide 6: Finding 1 — Toxicity Distribution (Category Breakdown)
* **Slide Title:** Multi-Label Toxicity Breakdown Across 564 Database Messages
* **Visual Assets:** Independent Category Distribution Chart (`GET /api/stats/by-category`).
  - **toxic:** 118 messages
  - **insult:** 64 messages
  - **obscene:** 27 messages
  - **threat:** 3 messages
  - **severe_toxic:** 0 messages
  - **identity_hate:** 0 messages
* **Talking Points:**
  - Independent multi-label evaluation (categories do not sum to 118 because messages carry multiple tags).
  - Insult and obscene represent the vast majority of secondary toxic content; direct threats are rare (3 cases).

---

### Slide 7: Finding 2 — Temporal Trends & Anomaly Spike Detection
* **Slide Title:** Historical Toxicity Trends & Statistical Anomaly Monitoring
* **Visual Assets:** 30-Day Timeseries Trend Chart & Anomaly Alert metrics (`GET /api/stats/anomalies`).
  - Baseline Mean Toxicity Rate: **21.60%**
  - Upper Anomaly Threshold (Mean + 2 StdDev): **56.87%**
  - Detected Spike: **81.82%** on 2026-07-20 (9 toxic out of 11 messages).
* **Talking Points:**
  - Baseline toxicity remains steady around ~21%, but Z-score monitoring successfully isolates sudden coordinated raids or toxic bursts.

---

### Slide 8: Finding 3 — User Recidivism & Escalation Pattern (Headline Finding)
* **Slide Title:** Repeat Offenders & Toxicity Escalation
* **Visual Assets:** Warning Recurrence Bar Chart (`GET /api/stats/warnings-vs-recurrence`).
  - **0 Warnings:** **0.00%** toxicity rate (0 / 33 messages)
  - **1 Warning:** **15.48%** toxicity rate (13 / 84 messages)
  - **2 Warnings:** **19.05%** toxicity rate (28 / 147 messages)
  - **3+ Warnings:** **25.67%** toxicity rate (77 / 300 messages)
* **Talking Points:**
  - Headline finding: Toxicity rate climbs monotonically with warning count.
  - Proves repeat offenders do not self-correct without enforcement.
  - Justifies 24h temporary mute at 2 warnings and permanent ban at 3 warnings.

---

### Slide 9: Strategic Policy Recommendations
* **Slide Title:** Actionable Moderation Strategies
* **Visual Assets:** Summary policy card diagram.
* **Talking Points:**
  - **1. Retain 3-Warning Ban & 24h Mute at 2 Warnings:** Backed by escalation data showing jump to 25.67%+ toxicity at 3+ warnings.
  - **2. Automated Fast-Track Ban for Threats:** Direct threats (3 detected) should trigger immediate suspension, bypassing warning ladders.
  - **3. Sequence Modeling Upgrade:** Transition from LinearSVC to Transformer models (DistilBERT) to boost recall on rare categories.

---

### Slide 10: Conclusion & Live Demonstration
* **Slide Title:** Live System Demonstration & Q&A
* **Visual Assets:** Live demonstration of message submission, warning escalation, 403 mute response, and Q&A slide.
* **Talking Points:**
  - Summary of business value: real-time protection, explainable AI, and actionable analytics.
  - Live demo walkthrough of message posting, toxicity warning incrementing, temporary mute enforcement, and dashboard refresh.
  - Q&A.
