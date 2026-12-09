from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATA_DIR, DATABASE_URL

DATA_DIR.mkdir(parents=True, exist_ok=True)
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def initialize_database():
    Base.metadata.create_all(bind=engine)
    columns = {column["name"] for column in inspect(engine).get_columns("disease_information")}
    with engine.begin() as connection:
        if "class_name" not in columns:
            connection.execute(text("ALTER TABLE disease_information ADD COLUMN class_name VARCHAR(255)"))
        if "reference_url" not in columns:
            connection.execute(text("ALTER TABLE disease_information ADD COLUMN reference_url VARCHAR(500) NOT NULL DEFAULT ''"))
        connection.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_disease_information_class_name "
            "ON disease_information (class_name)"
        ))
