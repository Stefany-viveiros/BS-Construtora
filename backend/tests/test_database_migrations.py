from sqlalchemy import create_engine, inspect, text

import database_migrations


def test_migrate_schema_preserves_existing_budget_and_is_idempotent(monkeypatch):
    legacy_engine = create_engine("sqlite://")
    monkeypatch.setattr(database_migrations, "engine", legacy_engine)

    try:
        with legacy_engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE orcamentos (
                        id INTEGER PRIMARY KEY,
                        nome VARCHAR(150) NOT NULL,
                        telefone VARCHAR(30) NOT NULL,
                        email VARCHAR(150),
                        tipo VARCHAR(100) NOT NULL,
                        cidade VARCHAR(100),
                        descricao TEXT,
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO orcamentos
                        (id, nome, telefone, tipo, created_at)
                    VALUES
                        (7, 'Cliente legado', '11999990000',
                         'Residencial', '2026-01-15 10:30:00')
                    """
                )
            )

        database_migrations.migrate_schema()
        database_migrations.migrate_schema()

        inspector = inspect(legacy_engine)
        columns = {column["name"] for column in inspector.get_columns("orcamentos")}
        indexes = {index["name"] for index in inspector.get_indexes("orcamentos")}

        with legacy_engine.connect() as connection:
            row = connection.execute(
                text("SELECT id, nome, status FROM orcamentos WHERE id = 7")
            ).one()

        assert "status" in columns
        assert "ix_orcamentos_status" in indexes
        assert row.id == 7
        assert row.nome == "Cliente legado"
        assert row.status == "Recebido"
    finally:
        legacy_engine.dispose()
