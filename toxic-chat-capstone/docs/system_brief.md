# System Brief — Toxic Chat Detection & Moderation Platform

**Phase 1 deliverable.**

## Core feature
A chat application where every submitted message is classified for toxicity in
real time by a trained ML model (TF-IDF + Linear SVM). Toxic messages increment
the sender's warning count; repeat offenders are auto-banned. A companion
Python pipeline and EDA notebook turn the resulting moderation data into
business insights.

## Target users
- **Moderators / community managers** — watch the live dashboard, see who's
  being flagged and how often.
- **Business stakeholder** — reads the insights report to decide on policy
  (e.g. faster escalation, targeted intervention by time window).

## Data collected
Each message captures: author, text, toxicity classification, category,
model confidence, and timestamp. Each user tracks a running warning count and
ban status. See `docs/schema.sql` for the full DDL.

## Analytical business questions
1. What fraction of messages are toxic, and how does that trend over time?
2. Which toxicity categories are most common?
3. Does a user's warning count correlate with their future toxicity rate —
   do repeat offenders actually escalate?
4. Is there a time-of-day / day-of-week pattern to toxic message volume?

## Success KPIs
- **Model F1-score** on held-out labeled data (see `ml/checkpoints/metrics.json`).
- **Toxicity rate**: % of all messages classified toxic.
- **Escalation effectiveness**: toxicity rate among users with 3+ warnings vs. 0.
- **Inference latency**: time to classify one message (target: comfortably
  under 150ms so the live dashboard feels instant).

## Known limitation (be upfront about this in your presentation)
The shipped model is **binary** (toxic / not toxic), trained on a ~50-row
placeholder dataset just to prove the pipeline works. It is not fit to
evaluate seriously. Before Day 8, retrain on a real labeled dataset — the
standard choice is Kaggle's **Jigsaw Toxic Comment Classification** dataset,
which also supports a multi-label stretch goal (insult / threat / obscene /
identity_hate) if you want to go beyond binary classification.
