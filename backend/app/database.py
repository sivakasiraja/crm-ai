from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.settings import settings

# NOTE:
# Do not eagerly create the SQLAlchemy engine at import time.
# Some modules (routers/LLM logic) are imported before env vars are loaded.
# Creating the engine eagerly crashes with "Could not parse SQLAlchemy URL from string ''".

engine = None
SessionLocal = None


def _get_engine():
    global engine, SessionLocal
    if engine is not None and SessionLocal is not None:
        return engine

    if not settings.database_url:
        raise RuntimeError("Missing DATABASE_URL (settings.database_url)")

    engine = create_engine(settings.database_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return engine



def get_db():
    _get_engine()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


