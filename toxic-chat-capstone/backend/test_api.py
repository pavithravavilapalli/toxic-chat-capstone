"""
test_api.py — automated tests for the Toxic Chat Detection API (Phase 6).

Requires a trained model to exist (run ml/train.py first). Uses a separate
test database so it never touches your dev data.

Run with:
    cd backend
    pytest -v
"""
import os
import sys
from pathlib import Path

TEST_DB_PATH = Path(__file__).parent.parent / "data" / "test_toxic_chat.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent))


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    from app.main import app
    with TestClient(app) as c:
        yield c
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except PermissionError:
            pass


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_create_benign_message(client):
    res = client.post("/api/messages", json={
        "username": "alice",
        "message_text": "thanks so much for your help today",
    })
    assert res.status_code == 201
    body = res.json()
    assert body["is_toxic"] is False
    assert body["toxicity_category"] == "none"


def test_create_toxic_message_increments_warning(client):
    res = client.post("/api/messages", json={
        "username": "bob",
        "message_text": "you are so stupid and worthless",
    })
    assert res.status_code == 201
    body = res.json()
    assert body["is_toxic"] is True

    user_res = client.get("/api/users")
    bob = next(u for u in user_res.json() if u["username"] == "bob")
    assert bob["warning_count"] == 1


def test_repeat_toxicity_bans_user(client):
    # Post 1
    client.post("/api/messages", json={
        "username": "carol",
        "message_text": "you're an idiot get lost",
    })
    # Post 2 -> warnings = 2, muted
    client.post("/api/messages", json={
        "username": "carol",
        "message_text": "you're an idiot get lost",
    })

    # Mock the expiration of the mute in the DB so they can post warning #3
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import User
    
    db = SessionLocal()
    try:
        user_db = db.query(User).filter(User.username == "carol").first()
        user_db.muted_until = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=10)
        db.commit()
    finally:
        db.close()

    # Post 3 -> warnings = 3, banned
    client.post("/api/messages", json={
        "username": "carol",
        "message_text": "you're an idiot get lost",
    })

    user_res = client.get("/api/users")
    carol = next(u for u in user_res.json() if u["username"] == "carol")
    assert carol["is_banned"] is True

    # A banned user's next message must be rejected, not silently accepted.
    res = client.post("/api/messages", json={
        "username": "carol",
        "message_text": "hello",
    })
    assert res.status_code == 403


def test_rejects_empty_message(client):
    res = client.post("/api/messages", json={"username": "dave", "message_text": ""})
    assert res.status_code == 422  # FastAPI validation error, not a 500


def test_get_nonexistent_message_returns_404(client):
    res = client.get("/api/messages/999999")
    assert res.status_code == 404


def test_stats_summary_shape(client):
    res = client.get("/api/stats/summary")
    assert res.status_code == 200
    body = res.json()
    for key in ("total_messages", "toxic_messages", "toxicity_rate_pct", "banned_users"):
        assert key in body


def test_stats_anomalies_shape(client):
    res = client.get("/api/stats/anomalies")
    assert res.status_code == 200
    body = res.json()
    for key in ("anomalies", "mean_rate_pct", "std_dev_pct", "threshold_pct", "normal_range_min_pct", "normal_range_max_pct"):
        assert key in body
    assert isinstance(body["anomalies"], list)


def test_stats_by_category_shape(client):
    res = client.get("/api/stats/by-category")
    assert res.status_code == 200
    body = res.json()
    assert isinstance(body, list)
    expected_categories = {"toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"}
    categories_found = {item["toxicity_category"] for item in body}
    assert categories_found == expected_categories


def test_unknown_route_returns_404(client):
    res = client.get("/api/does-not-exist")
    assert res.status_code == 404


def test_temporary_mute_cooldown(client):
    # 1. Post first toxic message for emily -> warnings = 1
    res = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "you are so stupid and worthless",
    })
    assert res.status_code == 201
    assert res.json()["is_toxic"] is True

    user_res = client.get("/api/users")
    emily = next(u for u in user_res.json() if u["username"] == "emily")
    assert emily["warning_count"] == 1
    assert emily["muted_until"] is None
    assert emily["is_banned"] is False

    # 2. Post second toxic message -> warnings = 2, muted for 24h
    res2 = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "you are so stupid and worthless",
    })
    assert res2.status_code == 201
    assert res2.json()["is_toxic"] is True

    user_res = client.get("/api/users")
    emily = next(u for u in user_res.json() if u["username"] == "emily")
    assert emily["warning_count"] == 2
    assert emily["muted_until"] is not None
    assert emily["is_banned"] is False

    # 3. Next message immediately must be rejected with 403 (Muted)
    res3 = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "hello",
    })
    assert res3.status_code == 403
    assert "temporarily muted" in res3.json()["detail"]

    # 4. Mock the expiration of the mute in the DB
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    from app.models import User
    
    db = SessionLocal()
    try:
        user_db = db.query(User).filter(User.username == "emily").first()
        user_db.muted_until = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=10)
        db.commit()
    finally:
        db.close()

    # 5. Posting a clean message after mute expires should work
    res4 = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "thanks so much for the help",
    })
    assert res4.status_code == 201
    assert res4.json()["is_toxic"] is False

    # 6. Post third toxic message -> warnings = 3, banned
    res5 = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "you're an idiot get lost",
    })
    assert res5.status_code == 201
    assert res5.json()["is_toxic"] is True

    user_res = client.get("/api/users")
    emily = next(u for u in user_res.json() if u["username"] == "emily")
    assert emily["warning_count"] == 3
    assert emily["is_banned"] is True

    # 7. Next post should be rejected with 403 (Banned)
    res6 = client.post("/api/messages", json={
        "username": "emily",
        "message_text": "hello",
    })
    assert res6.status_code == 403
    assert "banned" in res6.json()["detail"]

