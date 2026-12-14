
import psycopg
from psycopg.rows import dict_row
from flask import current_app, g


def get_db():
    """Obtém ou cria a conexão com o PostgreSQL."""

    if "db" not in g:
        database_url = current_app.config.get("DATABASE_URL")

        if not database_url:
            raise RuntimeError(
                "A variável DATABASE_URL não foi configurada."
            )

        g.db = psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=current_app.config.get(
                "DATABASE_CONNECT_TIMEOUT", 10
            )
        )

    return g.db


def close_db(error=None):
    """Encerra a conexão ao finalizar a requisição."""

    connection = g.pop("db", None)

    if connection is not None and not connection.closed:
        connection.close()
