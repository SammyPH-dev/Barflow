import os
from functools import lru_cache
from sqlalchemy import create_engine
from collections.abc import Generator
from sqlalchemy.orm import Session
from src.services.recipes.models import Base
from dotenv import load_dotenv
from .default_recipes import default_recipes_if_db_empty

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
    """Create missing tables and populate an empty recipe catalog."""

    engine = get_engine()

    # Create the tables before checking whether they contain recipes.
    Base.metadata.create_all(bind=engine)

    # Save all default recipes and their ingredients together.
    with Session(engine) as session:
        default_recipes_if_db_empty(session)
        session.commit()