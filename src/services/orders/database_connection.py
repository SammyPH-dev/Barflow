"""SQLAlchemy engine, session factory, and request-scoped database dependency."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..orders import model

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is not configured")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

model.Base.metadata.create_all(engine)

def get_db():
    """Yield a database session for one request and close it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
