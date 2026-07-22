"""
main.py — FastAPI application entry point.

Run with:
    cd backend
    uvicorn app.main:app --reload --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .routers import messages, users, stats
from .ml_service import get_toxicity_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables if they don't exist, and load the ML model once
    # so the first real request isn't slowed down by a cold model load.
    Base.metadata.create_all(bind=engine)
    
    # Run simple migration to add contributing_terms column if it doesn't exist
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE messages ADD COLUMN contributing_terms TEXT"))
            conn.commit()
        print("Database migrated: added contributing_terms column to messages table.")
    except Exception:
        # Ignore error if column already exists
        pass

    try:
        get_toxicity_service()
        print("Toxicity model loaded successfully.")
    except FileNotFoundError as e:
        print(f"WARNING: {e}")
        print("The API will start, but /api/messages will fail until you train a model.")
    yield


app = FastAPI(
    title="Toxic Chat Detection API",
    description="Classifies chat messages for toxicity and tracks repeat offenders.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_cache_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# Centralized error handling — never let an unhandled exception crash the process
# or leak a stack trace to the client.
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(messages.router)
app.include_router(users.router)
app.include_router(stats.router)

# Serve the dashboard frontend (see frontend/ folder) as static files.
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
