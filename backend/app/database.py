from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os


class Base(DeclarativeBase):
    pass


database_url = os.getenv("DATABASE_URL", "sqlite:///./artifacts/fraud.db")
engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    if database_url.startswith("sqlite"):
        with engine.begin() as connection:
            columns = {
                row[1]
                for row in connection.exec_driver_sql("PRAGMA table_info(users)").fetchall()
            }
            migrations = {
                "email": "VARCHAR(255)",
                "full_name": "VARCHAR(150)",
                "password_hash": "VARCHAR(255)",
                "is_active": "BOOLEAN NOT NULL DEFAULT 1",
            }
            for name, column_type in migrations.items():
                if name not in columns:
                    connection.exec_driver_sql(
                        f"ALTER TABLE users ADD COLUMN {name} {column_type}"
                    )
