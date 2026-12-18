"""Serviços de recuperação de senha por e-mail."""

import hashlib
import hmac
import secrets
import smtplib
from email.message import EmailMessage

from flask import current_app
from werkzeug.security import generate_password_hash

from app.repositories import user_repository


def _hash_codigo(codigo):
    """Gera hash HMAC para impedir validação offline simples do código."""

    chave = current_app.config["SECRET_KEY"].encode("utf-8")
    return hmac.new(chave, codigo.encode("utf-8"), hashlib.sha256).hexdigest()


def _enviar_codigo(email, nome, codigo):
    """Envia o código pelo servidor SMTP configurado."""

    servidor = current_app.config.get("MAIL_SERVER")
    usuario = current_app.config.get("MAIL_USERNAME")
    senha = current_app.config.get("MAIL_PASSWORD")
    remetente = current_app.config.get("MAIL_DEFAULT_SENDER")
    porta = current_app.config.get("MAIL_PORT", 587)

    if not all((servidor, usuario, senha, remetente)):
        raise RuntimeError("Configuração de e-mail incompleta.")

    mensagem = EmailMessage()
    mensagem["Subject"] = "Recuperação de senha | SIAAG"
    mensagem["From"] = remetente
    mensagem["To"] = email
    mensagem.set_content(
        f"""Olá, {nome}.

Foi solicitada uma redefinição de senha para sua conta no SIAAG.

Seu código de verificação é: {codigo}

Ele expira em 10 minutos e só pode ser utilizado uma vez.
Se você não solicitou esta alteração, ignore este e-mail.

SIAAG - Sistema Integrado de Administração Agropecuária
"""
    )

    with smtplib.SMTP(servidor, porta, timeout=15) as smtp:
        if current_app.config.get("MAIL_USE_TLS", True):
            smtp.starttls()
        smtp.login(usuario, senha)
        smtp.send_message(mensagem)


def solicitar_recuperacao(email):
    """Solicita código sem revelar se o endereço está cadastrado."""

    email = (email or "").strip()
    if not email:
        return

    usuario = user_repository.buscar_usuario_ativo_por_email(email)
    if not usuario:
        return

    if user_repository.existe_solicitacao_recente(usuario["id"]):
        return

    user_repository.invalidar_tokens_redefinicao(usuario["id"])

    codigo = f"{secrets.randbelow(1_000_000):06d}"
    user_repository.criar_token_redefinicao(
        usuario["id"],
        _hash_codigo(codigo)
    )

    try:
        _enviar_codigo(usuario["email"], usuario["nome"], codigo)
    except Exception:
        # Invalida o código que não pôde ser enviado.
        user_repository.invalidar_tokens_redefinicao(usuario["id"])
        raise


def redefinir_senha(email, codigo, nova_senha):
    """Valida código, limite de tentativas e atualiza a senha."""

    email = (email or "").strip()
    codigo = (codigo or "").strip()

    if not email:
        return False

    if len(codigo) != 6 or not codigo.isdigit():
        user_repository.incrementar_tentativas_por_email(email)
        return False

    token_hash = _hash_codigo(codigo)
    token = user_repository.buscar_token_redefinicao(email, token_hash)

    if not token:
        user_repository.incrementar_tentativas_por_email(email)
        return False

    senha_hash = generate_password_hash(nova_senha)
    return user_repository.atualizar_senha_e_consumir_token(
        token["id"],
        token["user_id"],
        senha_hash
    )
