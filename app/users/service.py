
# Desenvolvido por: Fábio Barbosa

from app.repositories.user_repository import listar_usuarios as buscar_usuarios


def listar_usuarios():
    """Obtém a lista de usuários cadastrados."""

    return buscar_usuarios()


from werkzeug.security import generate_password_hash
from app.repositories import user_repository


class UserServiceError(Exception):
    """Erro de validação ou operação administrativa de usuários."""


FUNCOES_REFERENCIA = (
    "Coordenador Principal",
    "Professor",
    "Funcionário Operacional",
    "Responsável Veterinário",
    "Usuário de Pesquisa ou Acadêmico",
)


def _validar_dados(dados, exigir_senha=False):
    if not isinstance(dados, dict):
        raise UserServiceError("Dados do usuário inválidos.")
    nome = str(dados.get("nome") or "").strip()
    login = str(dados.get("login") or "").strip()
    senha = str(dados.get("senha") or "")
    funcao = str(dados.get("funcao_referencia") or "").strip() or None
    if not nome or len(nome) > 150:
        raise UserServiceError("Informe um nome válido, com até 150 caracteres.")
    if not login or len(login) > 100 or any(c.isspace() for c in login):
        raise UserServiceError("Informe um login válido, sem espaços e com até 100 caracteres.")
    if funcao and funcao not in FUNCOES_REFERENCIA:
        raise UserServiceError("Selecione uma função de referência válida.")
    if exigir_senha and len(senha) < 8:
        raise UserServiceError("A senha inicial deve ter pelo menos 8 caracteres.")
    if senha and len(senha) < 8:
        raise UserServiceError("A nova senha deve ter pelo menos 8 caracteres.")
    return {
        "nome": nome,
        "login": login,
        "funcao_referencia": funcao,
        "senha_hash": generate_password_hash(senha) if senha else None,
    }


def criar_usuario(dados, criado_por):
    dados = _validar_dados(dados, exigir_senha=True)
    try:
        return user_repository.criar_usuario(dados, criado_por)
    except Exception as erro:
        # A mensagem do banco não é exposta ao usuário.
        raise UserServiceError("Não foi possível cadastrar. Verifique se o login já está em uso.") from erro


def editar_usuario(usuario_id, dados, atualizado_por):
    dados = _validar_dados(dados)
    try:
        if not user_repository.atualizar_usuario(usuario_id, dados, atualizado_por):
            raise UserServiceError("Usuário não encontrado.")
        return True
    except UserServiceError:
        raise
    except Exception as erro:
        raise UserServiceError("Não foi possível atualizar o usuário. Verifique se o login já está em uso.") from erro


def alterar_status(usuario_id, ativo, alterado_por):
    if not isinstance(ativo, bool):
        raise UserServiceError("Situação de conta inválida.")
    try:
        if not user_repository.alterar_status_usuario(usuario_id, ativo, alterado_por):
            raise UserServiceError("Usuário não encontrado.")
        return True
    except UserServiceError:
        raise
    except Exception as erro:
        raise UserServiceError("Não foi possível alterar a situação do usuário.") from erro
