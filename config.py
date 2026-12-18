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

    # Envio de e-mails (Gmail SMTP)
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", MAIL_USERNAME)
