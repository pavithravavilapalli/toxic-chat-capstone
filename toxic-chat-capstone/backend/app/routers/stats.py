"""routers/stats.py — aggregate endpoints that power the moderation dashboard."""
import statistics
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, Integer
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Message
from ..schemas import SummaryStats, CategoryStat, TimeseriesPoint, AnomalyPoint, AnomalyResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/summary", response_model=SummaryStats)
def summary(db: Session = Depends(get_db)):
    total = db.query(func.count(Message.id)).scalar() or 0
    toxic = db.query(func.count(Message.id)).filter(Message.is_toxic.is_(True)).scalar() or 0
    banned = db.query(func.count(User.id)).filter(User.is_banned.is_(True)).scalar() or 0
    rate = round((toxic / total) * 100, 2) if total else 0.0
    return SummaryStats(
        total_messages=total, toxic_messages=toxic,
        toxicity_rate_pct=rate, banned_users=banned,
    )


@router.get("/by-category", response_model=list[CategoryStat])
def by_category(db: Session = Depends(get_db)):
    categories = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"]
    counts = {cat: 0 for cat in categories}

    messages = db.query(Message.toxicity_category, Message.is_toxic).all()
    for cat_str, is_toxic in messages:
        cats = set(c.strip() for c in cat_str.split(",") if c.strip()) if cat_str and cat_str != "none" else set()
        
        for cat in categories:
            if cat == "toxic":
                if is_toxic or "toxic" in cats:
                    counts["toxic"] += 1
            else:
                if cat in cats:
                    counts[cat] += 1

    return [CategoryStat(toxicity_category=cat, count=counts[cat]) for cat in categories]


@router.get("/timeseries", response_model=list[TimeseriesPoint])
def timeseries(days: int = Query(30, ge=1, le=180), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    rows = (
        db.query(
            func.date(Message.created_at).label("date"),
            func.count(Message.id).label("total"),
            func.sum(func.cast(Message.is_toxic, Integer)).label("toxic"),
        )
        .filter(Message.created_at >= since)
        .group_by(func.date(Message.created_at))
        .order_by(func.date(Message.created_at))
        .all()
    )
    result = []
    for date, total, toxic in rows:
        toxic = toxic or 0
        rate = round((toxic / total) * 100, 2) if total else 0.0
        result.append(TimeseriesPoint(date=str(date), total_messages=total,
                                       toxic_messages=toxic, toxicity_rate_pct=rate))
    return result


@router.get("/warnings-vs-recurrence")
def warnings_vs_recurrence(db: Session = Depends(get_db)):
    """Business question 3: does warning_count correlate with future toxicity rate?
    Returns, per warning-count bucket, the toxicity rate of that user's messages."""
    users = db.query(User).all()
    buckets = {}
    for user in users:
        bucket = min(user.warning_count, 5)  # cap the bucket for readability
        msgs = user.messages
        if not msgs:
            continue
        toxic_count = sum(1 for m in msgs if m.is_toxic)
        buckets.setdefault(bucket, {"total": 0, "toxic": 0})
        buckets[bucket]["total"] += len(msgs)
        buckets[bucket]["toxic"] += toxic_count

    return [
        {
            "warning_count_bucket": bucket,
            "toxicity_rate_pct": round((v["toxic"] / v["total"]) * 100, 2) if v["total"] else 0,
            "message_count": v["total"],
        }
        for bucket, v in sorted(buckets.items())
    ]


@router.get("/anomalies", response_model=AnomalyResponse)
def anomalies(days: int = Query(30, ge=1, le=180), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    rows = (
        db.query(
            func.date(Message.created_at).label("date"),
            func.count(Message.id).label("total"),
            func.sum(func.cast(Message.is_toxic, Integer)).label("toxic"),
        )
        .filter(Message.created_at >= since)
        .group_by(func.date(Message.created_at))
        .order_by(func.date(Message.created_at))
        .all()
    )

    day_points = []
    rates = []
    for date_str, total, toxic in rows:
        total = total or 0
        toxic = toxic or 0
        rate = round((toxic / total) * 100, 2) if total else 0.0
        day_points.append({
            "date": str(date_str),
            "total_messages": total,
            "toxic_messages": toxic,
            "toxicity_rate_pct": rate,
        })
        rates.append(rate)

    if not rates:
        return AnomalyResponse(
            anomalies=[],
            mean_rate_pct=0.0,
            std_dev_pct=0.0,
            threshold_pct=0.0,
            normal_range_min_pct=0.0,
            normal_range_max_pct=0.0,
            total_days_analyzed=0,
        )

    mean_val = statistics.mean(rates)
    std_val = statistics.stdev(rates) if len(rates) > 1 else 0.0
    threshold = mean_val + 2.0 * std_val

    anomalies_list = [
        AnomalyPoint(**pt) for pt in day_points if pt["toxicity_rate_pct"] > threshold
    ]

    min_range = max(0.0, mean_val - 2.0 * std_val)
    max_range = threshold

    return AnomalyResponse(
        anomalies=anomalies_list,
        mean_rate_pct=round(mean_val, 2),
        std_dev_pct=round(std_val, 2),
        threshold_pct=round(threshold, 2),
        normal_range_min_pct=round(min_range, 2),
        normal_range_max_pct=round(max_range, 2),
        total_days_analyzed=len(rates),
    )

