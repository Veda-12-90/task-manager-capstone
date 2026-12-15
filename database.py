import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base

# Overridable via DATABASE_URL (e.g. tests); defaults to the local SQLite file
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///tasks.db")

# 1. Create an Engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True,          # opt-in to SQLAlchemy 2.0 style
)

# 2. Configure a session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)

def init_db() -> None:
    """
    Create all tables (if they don't exist yet) based on models' metadata.
    """
    Base.metadata.create_all(bind=engine)
