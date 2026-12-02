import os
from functools import lru_cache
from sqlalchemy import create_engine
from collections.abc import Generator
from sqlalchemy.orm import Session
from src.services.recipes.models import Base
from dotenv import load_dotenv
load_dotenv()
"""
EXAMPLE FOR THIS MODULE:

    first_engine = get_engine()
    second_engine = get_engine()
    
    Both variables refer to the same engine.
"""


@lru_cache #remembers the returned engine.
def get_engine():
    """Create and reuse the recipe service's database engine."""

    database_url = os.environ["DATABASE_URL"] # pulls DATABASE_URL key from environment

    return create_engine(
        database_url,
        pool_pre_ping=True, #checks that a reused connection is still working before using it
    )

def get_session() -> Generator[Session, None, None]:
    """Provide a database session and close it after the request."""

    with Session(get_engine()) as session:
        yield session

def create_tables() -> None:
    """Create any missing tables defined by the recipe service."""

    Base.metadata.create_all(bind=get_engine())