"""SQLite engine/session setup. DB path comes from config.yaml: api.db_path."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.utils.config import PROJECT_ROOT, load_config


class Base(DeclarativeBase):
    pass


def _db_path() -> str:
    relative = load_config()["api"]["db_path"]
    path = PROJECT_ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def build_engine(db_path: str | None = None):
    url = f"sqlite:///{db_path or _db_path()}"
    return create_engine(url, connect_args={"check_same_thread": False})


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
