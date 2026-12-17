import re
from werkzeug.security import generate_password_hash

from app.repositories.user_repository import (
    listar_usuarios as buscar_usuarios,
    buscar_usuario_por_id,
    login_existe,
    criar_usuario as persistir_usuario,
    atualizar_usuario as persistir_edicao,
    atualizar_status_usuario as persistir_status,
)


def listar_usuarios():
    return buscar_usuarios()


def obter_usuario(usuario_id):
    return buscar_usuario_por_id(usuario_id)


def validar_dados(nome, login, funcao_referencia, senha=None, exigir_senha=False):
    nome = (nome or "").strip()
    login = (login or "").strip().lower()
    funcao_referencia = (funcao_referencia or "").strip() or None

    if not nome or not login:
        return None, "Nome e login são obrigatórios."

    if len(nome) > 150 or len(login) > 100:
        return None, "Nome ou login excede o limite permitido."

    if not re.fullmatch(r"[a-z0-9._-]+", login):
        return None, "O login deve conter apenas letras minúsculas, números, ponto, hífen ou sublinhado."

    if funcao_referencia and len(funcao_referencia) > 100:
        return None, "A função de referência deve ter até 100 caracteres."

    if exigir_senha and not senha:
        return None, "Informe uma senha inicial."

    if senha and len(senha) < 8:
        return None, "A senha deve ter pelo menos 8 caracteres."

    return {
        "nome": nome,
        "login": login,
        "funcao_referencia": funcao_referencia,
        "senha_hash": generate_password_hash(senha) if senha else None,
    }, None


def cadastrar_usuario(dados, criado_por):
    if login_existe(dados["login"]):
        return None, "Este login já está em uso."
    usuario_id = persistir_usuario(
        dados["nome"], dados["login"], dados["senha_hash"],
        dados["funcao_referencia"], criado_por
    )
    return usuario_id, None


def editar_usuario(usuario_id, dados, alterado_por):
    if login_existe(dados["login"], ignorar_usuario_id=usuario_id):
        return False, "Este login já está em uso."
    atualizado = persistir_edicao(
        usuario_id, dados["nome"], dados["login"],
        dados["funcao_referencia"], dados["senha_hash"], alterado_por
    )
    if not atualizado:
        return False, "Usuário não encontrado."
    return True, None


def alterar_status(usuario_id, ativo, alterado_por):
    return persistir_status(usuario_id, ativo, alterado_por)
