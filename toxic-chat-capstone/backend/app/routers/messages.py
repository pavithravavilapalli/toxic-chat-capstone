"""
routers/messages.py — the core endpoint: submit a message, classify it,
persist it, and auto-escalate warnings/bans for repeat offenders.
"""
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Message
from ..schemas import MessageCreate, MessageOut
from ..ml_service import get_toxicity_service

router = APIRouter(prefix="/api/messages", tags=["messages"])

WARNING_THRESHOLD = int(os.getenv("TOXICITY_THRESHOLD_FOR_WARNING", 3))


def _get_or_create_user(db: Session, username: str) -> User:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        user = User(username=username)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@router.post("", response_model=MessageOut, status_code=201)
def create_message(payload: MessageCreate, db: Session = Depends(get_db)):
    user = _get_or_create_user(db, payload.username)

    if user.is_banned:
        raise HTTPException(status_code=403, detail="This user is banned from posting.")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if user.muted_until and user.muted_until > now:
        remaining = user.muted_until - now
        seconds_remaining = int(remaining.total_seconds())
        if seconds_remaining > 3600:
            hours = seconds_remaining // 3600
            mins = (seconds_remaining % 3600) // 60
            time_str = f"{hours}h {mins}m"
        else:
            mins = max(1, seconds_remaining // 60)
            time_str = f"{mins}m"
        raise HTTPException(
            status_code=403,
            detail=f"This user is temporarily muted. Cooldown ends in {time_str}."
        )

    service = get_toxicity_service()
    result = service.classify(payload.message_text)

    message = Message(
        user_id=user.id,
        message_text=payload.message_text,
        is_toxic=result["is_toxic"],
        toxicity_category=result["toxicity_category"],
        confidence_score=result["confidence_score"],
        contributing_terms=result.get("contributing_terms", []),
    )
    db.add(message)

    # Auto-escalation: warning count rises with every toxic message; mute at 2, ban at threshold.
    if result["is_toxic"]:
        user.warning_count += 1
        if user.warning_count == 2:
            user.muted_until = now + timedelta(hours=24)
        elif user.warning_count >= WARNING_THRESHOLD:
            user.is_banned = True

    db.commit()
    db.refresh(message)
    return message


@router.get("", response_model=list[MessageOut])
def list_messages(
    is_toxic: Optional[bool] = Query(None),
    username: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Message)
    if is_toxic is not None:
        q = q.filter(Message.is_toxic == is_toxic)
    if username:
        q = q.join(User).filter(User.username == username)
    return q.order_by(Message.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/{message_id}", response_model=MessageOut)
def get_message(message_id: int, db: Session = Depends(get_db)):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message
