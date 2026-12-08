import os
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env na raiz do projeto.
load_dotenv()


class Config:
    # Segurança da aplicação
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "chave-temporaria-apenas-desenvolvimento"
    )

    # Configuração do MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "siaag")

    # Sessão
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE", "false"
    ).lower() == "true"

    # Banco de dados
    MYSQL_CHARSET = "utf8mb4"
    MYSQL_AUTOCOMMIT = False