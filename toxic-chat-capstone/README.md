# Toxic Chat Detection & Moderation Platform

A three-part capstone project: a FastAPI backend that classifies chat messages
in real time, an ML training pipeline (TF-IDF + Linear SVM), and a Python
analytics pipeline + EDA notebook that turn moderation data into insights.

## Architecture

```
Browser (dashboard + message form)
        |
        v
FastAPI REST API  <-->  SQLite (data/toxic_chat.db)
        |
        v (loads trained checkpoint at startup)
ml/checkpoints/ (best_model.pkl, tfidf_vectorizer.pkl)
        ^
        | (trained by)
ml/train.py  <---  ml/data/*.csv (labeled toxic comment dataset)

Separately:
Backend DB  -->  analytics/src/pipeline.py  -->  cleaned_messages.csv  -->  EDA notebook
```

## Why one language (Python) instead of the roadmap's default Node.js stack?

The roadmap template assumes Node.js for the app and Python for analytics.
For this project, the app's core feature — live ML classification — needs to
call the trained model on every request. Doing that from Node would mean
either a slow subprocess call per message or a second Python microservice
to talk to. Using FastAPI for the whole backend keeps the model in-process,
avoids cross-language plumbing, and still satisfies the roadmap's
"isolated `/app` and `/analytics` environments" requirement (`backend/`,
`ml/`, and `analytics/` each have their own `requirements.txt`).

## Repository structure

```
toxic-chat-capstone/
├── backend/                 FastAPI application
│   ├── app/
│   │   ├── main.py          Entry point, loads the model at startup
│   │   ├── database.py      SQLAlchemy engine/session
│   │   ├── models.py        User, Message ORM models
│   │   ├── schemas.py       Pydantic request/response models
│   │   ├── ml_service.py    Loads checkpoints, runs classification
│   │   └── routers/         messages.py, users.py, stats.py
│   ├── seed.py               Seeds ~550 messages, classified by the real model
│   ├── test_api.py           pytest suite (Phase 6)
│   └── requirements.txt
├── ml/                       Model training (separate from the live app)
│   ├── train.py               Trains + evaluates TF-IDF + LinearSVC
│   ├── predict.py             Standalone CLI for testing the model
│   ├── text_clean.py          Shared cleaning logic (used by train + inference)
│   ├── data/sample_labeled_data.csv   ~50-row SMOKE-TEST set — replace this
│   ├── checkpoints/            best_model.pkl, tfidf_vectorizer.pkl, metrics.json
│   └── requirements.txt
├── analytics/                 Python data pipeline & EDA
│   ├── src/pipeline.py         Extract -> clean -> feature-engineer -> CSV
│   ├── notebooks/eda_notebook.ipynb
│   └── requirements.txt
├── frontend/                  Static dashboard: index.html, style.css, app.js
├── data/                       Gitignored: toxic_chat.db, cleaned_messages.csv
├── docs/
│   ├── system_brief.md         Phase 1 deliverable
│   ├── schema.sql               Annotated DDL
│   └── insights_report.md       Phase 7 deliverable (fill in after EDA)
└── README.md
```

## ⚠️ Before you start: about the shipped model

`ml/checkpoints/` ships with a model **already trained** on
`ml/data/sample_labeled_data.csv` — a 50-row placeholder — purely so the app
runs out of the box for Day 1-5 development. **This model is not fit for
real evaluation.** Before Phase 4 (Day 8-9), download a real labeled dataset
(Kaggle's Jigsaw Toxic Comment Classification Challenge is standard) and
retrain — see `ml/train.py`'s docstring for the exact column format expected.

## Setup & run — 1. Train (or re-use) the model

```bash
cd ml
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python train.py --data data/sample_labeled_data.csv
```
You'll see accuracy/F1/confusion-matrix output and two files written to
`checkpoints/`. Test it directly:
```bash
python predict.py "you are so stupid"
python predict.py "thanks for your help today"
```

## Setup & run — 2. Backend API

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python seed.py          # seeds ~550 messages, classified by the model you just trained
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/` for the dashboard + message form.
Interactive API docs: `http://localhost:8000/docs`.

## Setup & run — 3. Tests

```bash
cd backend
pytest -v
```

## Setup & run — 4. Analytics pipeline + EDA

Run after seeding the database above:
```bash
cd analytics
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/pipeline.py       # writes data/cleaned_messages.csv + data_dictionary.md
jupyter notebook notebooks/eda_notebook.ipynb
```
Run all cells, then fill in the "Insight" markdown cells with what the charts
actually show.

## API reference

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/messages` | Submit + classify a message. Body: `{username, message_text}` |
| GET | `/api/messages` | List messages. Query: `is_toxic`, `username`, `limit`, `offset` |
| GET | `/api/messages/:id` | Fetch a single message |
| GET | `/api/users` | List users, sorted by warning count |
| GET | `/api/users/:id` | Fetch a single user |
| GET | `/api/stats/summary` | Total messages, toxic count, toxicity rate, banned count |
| GET | `/api/stats/by-category` | Message count by classification |
| GET | `/api/stats/timeseries?days=30` | Daily volume + toxicity rate |
| GET | `/api/stats/warnings-vs-recurrence` | Toxicity rate by warning-count bucket |

### Example: submit a message
```bash
curl -X POST http://localhost:8000/api/messages \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "message_text": "thanks for your help today"}'
```

## Security controls (Phase 6)
- All request bodies validated by Pydantic — malformed input returns `422`, never crashes the server.
- SQL is fully parameterized via SQLAlchemy's ORM (no raw string-concatenated queries).
- A global FastAPI exception handler prevents unhandled exceptions from leaking stack traces.
- Banned users are rejected server-side (`403`) on every new message, not just hidden client-side.

## Roadmap deliverables checklist

- [x] Isolated `backend/`, `ml/`, `analytics/` environments
- [x] Functional FastAPI backend with real-time classification
- [x] SQLite schema (`users`, `messages`) + seed script
- [x] ML training pipeline with evaluation metrics
- [x] Reproducible Python cleaning pipeline + data dictionary
- [x] EDA notebook scaffold with 4 business questions
- [x] Live moderation dashboard + message form
- [x] Automated test suite (`pytest`)
- [ ] Replace the smoke-test dataset with real labeled data and retrain
- [ ] Run the notebook and fill in the actual insight text
- [ ] Fill in `docs/insights_report.md`
- [ ] Build your 8–10 slide presentation deck for Phase 8
