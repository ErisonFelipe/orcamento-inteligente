"""
Deixa o banco no formato que esta versão do app espera, ao iniciar.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

import app.models  # noqa: F401 - registra os modelos na Base.metadata
from app.db.base import Base

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"
# Até esta versão, a API criava as tabelas sem anotar a migração. As migrações
# seguintes aceitam encontrar as tabelas já criadas.
LAST_UNTRACKED = "9207ae3c54ee"


def prepare_database(engine: Engine) -> None:
    # Tudo em uma transação: se a migração falhar, o banco fica como estava.
    with engine.begin() as connection:
        # A API roda em mais de um processo, e todos passam por aqui. A trava
        # evita que dois mexam nas tabelas ao mesmo tempo.
        connection.execute(text("SELECT pg_advisory_xact_lock(20261224)"))
        config = Config(str(ALEMBIC_INI))
        config.set_main_option("script_location", str(ALEMBIC_INI.parent / "alembic"))
        config.attributes["connection"] = connection

        tables = inspect(connection).get_table_names()
        if "transactions" not in tables:
            Base.metadata.create_all(connection)
            command.stamp(config, "head")
            return
        if "alembic_version" not in tables:
            command.stamp(config, LAST_UNTRACKED)
        command.upgrade(config, "head")
