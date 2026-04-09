from __future__ import annotations

from sqlalchemy import text

from app.db.base import Base
from app.db import models  # noqa: F401
from app.db.session import DATABASE_URL, engine


def init_db() -> None:
    _ensure_vector_extension()
    Base.metadata.create_all(bind=engine)


def _ensure_vector_extension() -> None:
    if not DATABASE_URL.startswith("postgresql"):
        return
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
