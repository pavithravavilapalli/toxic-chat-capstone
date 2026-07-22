"""
models.py — SQLAlchemy ORM models: User and Message.
See docs/schema.sql for the annotated DDL this mirrors.
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False, index=True)
    warning_count = Column(Integer, nullable=False, default=0)
    is_banned = Column(Boolean, nullable=False, default=False)
    muted_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    messages = relationship("Message", back_populates="user")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    message_text = Column(String, nullable=False)
    is_toxic = Column(Boolean, nullable=False, index=True)
    toxicity_category = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    contributing_terms_raw = Column("contributing_terms", String, nullable=True)

    user = relationship("User", back_populates="messages")

    @property
    def contributing_terms(self) -> list[str]:
        if not self.contributing_terms_raw:
            return []
        return [t.strip() for t in self.contributing_terms_raw.split(",") if t.strip()]

    @contributing_terms.setter
    def contributing_terms(self, val: list[str]):
        if not val:
            self.contributing_terms_raw = None
        else:
            self.contributing_terms_raw = ",".join(val)

    @property
    def toxicity_categories(self) -> list[str]:
        if not self.toxicity_category or self.toxicity_category == "none":
            return []
        return [c.strip() for c in self.toxicity_category.split(",") if c.strip()]
