from sqlalchemy import inspect, text

from database import engine
from models import Base


def migrate_schema():
    """Apply additive changes while preserving existing budget records."""
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("orcamentos")}
    if "status" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE orcamentos "
                    "ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'Recebido'"
                )
            )
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_orcamentos_status "
                "ON orcamentos (status)"
            )
        )
