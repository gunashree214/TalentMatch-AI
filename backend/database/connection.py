
import os
from pathlib import Path
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, declarative_base

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def required_setting(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not configured")
    return value


DB_DRIVER = os.getenv("DB_DRIVER", "sqlite+pysqlite")

if DB_DRIVER == "sqlite+pysqlite":
    sqlite_path = (BASE_DIR / os.getenv("SQLITE_DB_NAME", "talentmatch.db")).resolve()
    DATABASE_URL = URL.create(
        drivername=DB_DRIVER,
        database=str(sqlite_path),
    )
else:
    DATABASE_URL = URL.create(
        drivername=DB_DRIVER,
        username=required_setting("DB_USER"),
        password=required_setting("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=required_setting("DB_NAME"),
    )

engine_options = {
    "pool_pre_ping": True,
    "echo": os.getenv("SQL_ECHO", "false").lower() == "true",
}
if DB_DRIVER != "sqlite+pysqlite":
    engine_options.update(
        pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
        pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
    )
else:
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_options)

if DB_DRIVER == "sqlite+pysqlite":
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
