"""
schemas.py — Pydantic request/response models. Kept separate from the
SQLAlchemy models (models.py) so the API contract can evolve independently
of the DB schema.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class MessageCreate(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    message_text: str = Field(..., min_length=1, max_length=2000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    message_text: str
    is_toxic: bool
    toxicity_category: Optional[str]
    confidence_score: float
    created_at: datetime
    contributing_terms: list[str] = []
    toxicity_categories: list[str] = []


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    warning_count: int
    is_banned: bool
    muted_until: Optional[datetime] = None
    created_at: datetime


class SummaryStats(BaseModel):
    total_messages: int
    toxic_messages: int
    toxicity_rate_pct: float
    banned_users: int


class CategoryStat(BaseModel):
    toxicity_category: str
    count: int


class TimeseriesPoint(BaseModel):
    date: str
    total_messages: int
    toxic_messages: int
    toxicity_rate_pct: float


class AnomalyPoint(BaseModel):
    date: str
    toxicity_rate_pct: float
    total_messages: int
    toxic_messages: int


class AnomalyResponse(BaseModel):
    anomalies: list[AnomalyPoint]
    mean_rate_pct: float
    std_dev_pct: float
    threshold_pct: float
    normal_range_min_pct: float
    normal_range_max_pct: float
    total_days_analyzed: int

