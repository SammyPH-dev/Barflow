import os
from threading import Lock

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .default_users import default_users_if_db_empty
from .models import Base

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is not configured")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)

_tables_initialized = False
_initialization_lock = Lock()


def initialize_database():
    """Create missing mapped tables without modifying existing tables or rows."""
    global _tables_initialized
    if _tables_initialized:
        return

    with _initialization_lock:
        if not _tables_initialized:
            Base.metadata.create_all(bind=engine)
            # default_users_if_db_empty(SessionLocal)
            with SessionLocal.begin() as session:
                default_users_if_db_empty(session)
            _tables_initialized = True


def get_db():
    initialize_database()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()