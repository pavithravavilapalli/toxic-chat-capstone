"""
database.py — SQLAlchemy engine, session factory, and declarative base.
Single source of truth for the DB connection, per roadmap Section 2.3.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR.parent / "data" / "toxic_chat.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")

# Resolve relative sqlite paths against the backend dir so `sqlite:///../data/x.db`
# in .env behaves the same no matter where uvicorn is launched from.
if DATABASE_URL.startswith("sqlite:///../"):
    relative = DATABASE_URL.replace("sqlite:///", "")
    DATABASE_URL = f"sqlite:///{(BACKEND_DIR / relative).resolve()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a session, always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
