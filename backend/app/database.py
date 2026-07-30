"""
SQLAlchemy engine/session setup for the local analytics database.

Defaults to a SQLite file so there's zero setup for local dev. Set
DATABASE_URL (e.g. postgresql+psycopg://user:pass@host/db) to point at
Postgres in prod - nothing else in this module needs to change.
"""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

# `or` (not the getenv default arg) so an empty DATABASE_URL= line in .env
# still falls back to SQLite instead of passing "" to create_engine.
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./instagram_analytics.db"

# Only SQLite needs this: it forbids sharing a connection across threads by
# default, which breaks FastAPI's one-thread-per-request handling. It's a
# no-op for other drivers.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: yields a session and always closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
