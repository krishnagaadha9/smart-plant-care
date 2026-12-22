from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event

from backend.config import database_path, photos_dir

MIGRATIONS = Path(__file__).resolve().parent / "migrations"


def make_engine() -> Engine:
    engine = create_engine(f"sqlite:///{database_path().as_posix()}")

    @event.listens_for(engine, "connect")
    def turn_on_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


def prepare_database() -> Engine:
    """Create the private folders and bring the database up to date. Safe to repeat."""
    photos_dir().mkdir(parents=True, exist_ok=True)
    engine = make_engine()
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS).replace("%", "%%"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    return engine
