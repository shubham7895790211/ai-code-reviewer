"""
Database configuration.

Uses SQLite by default (a single local file, zero setup) so the project runs
out of the box. Swap DATABASE_URL in .env to a PostgreSQL URL for production -
no other code changes needed, since SQLAlchemy abstracts the underlying engine.

Example production value:
  DATABASE_URL=postgresql://user:password@host:5432/dbname
"""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./code_reviewer.db")

# check_same_thread is only needed for SQLite (it's not thread-safe by default;
# FastAPI runs handlers in threads, so we relax that restriction).
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: yields a DB session and always closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
