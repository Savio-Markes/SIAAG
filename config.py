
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

    # Conexão PostgreSQL / Supabase
    DATABASE_URL = os.getenv("DATABASE_URL")

    # Sessão
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE", "false"
    ).lower() == "true"

    # Configurações gerais do banco
    DATABASE_CONNECT_TIMEOUT = 10
