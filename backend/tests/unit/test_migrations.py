"""Alembic migrations stay in step with the ORM models (PLAN §4: deployment runs migrations)."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import CheckConstraint, create_engine, inspect

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.db.base import Base

BACKEND_DIR = Path(__file__).resolve().parents[2]


def test_migrations_build_exactly_the_schema_the_models_describe(tmp_path: Path) -> None:
    """Tests use create_all, production uses migrations: this keeps the two from drifting."""
    url = f"sqlite:///{(tmp_path / 'migrated.db').as_posix()}"
    config = Config()
    config.set_main_option("script_location", (BACKEND_DIR / "alembic").as_posix())
    config.set_main_option("sqlalchemy.url", url)

    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    finally:
        engine.dispose()
    assert differences == []


def test_migrations_create_the_check_constraints_the_models_declare(tmp_path: Path) -> None:
    """CONC-04: autogenerate (above) cannot see CHECK constraints, so compare them by name."""
    url = f"sqlite:///{(tmp_path / 'migrated.db').as_posix()}"
    config = Config()
    config.set_main_option("script_location", (BACKEND_DIR / "alembic").as_posix())
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        inspector = inspect(engine)
        migrated = {
            (table, check["name"])
            for table in Base.metadata.tables
            for check in inspector.get_check_constraints(table)
        }
    finally:
        engine.dispose()
    declared = {
        (table.name, constraint.name)
        for table in Base.metadata.tables.values()
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    }
    assert declared
    assert migrated == declared
