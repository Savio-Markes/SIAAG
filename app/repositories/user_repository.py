
# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


# ============================================================
# ACESSO AOS DADOS DOS USUÁRIOS
# ============================================================

def buscar_por_login(login):
    """Busca um usuário pelo login, incluindo sua função de referência."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                nome,
                login,
                senha_hash,
                funcao_referencia,
                ativo
            FROM usuarios
            WHERE login = %s
            LIMIT 1
            """,
            (login,)
        )

        return cursor.fetchone()


def listar_usuarios():
    """Lista usuários sem expor suas senhas."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                nome,
                login,
                funcao_referencia,
                ativo
            FROM usuarios
            ORDER BY nome ASC
            """
        )

        return cursor.fetchall()
