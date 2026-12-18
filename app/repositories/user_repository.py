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


def buscar_perfil_usuario(user_id):
    """Retorna os dados básicos do perfil do usuário autenticado."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, nome, login, email, funcao_referencia
            FROM usuarios
            WHERE id = %s AND ativo = TRUE
            LIMIT 1
            """,
            (user_id,)
        )
        return cursor.fetchone()


def atualizar_email_usuario(user_id, email):
    """Cadastra ou atualiza o e-mail do próprio usuário."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            UPDATE usuarios
            SET email = %s, atualizado_em = NOW()
            WHERE id = %s AND ativo = TRUE
            """,
            (email, user_id)
        )
        atualizado = cursor.rowcount == 1

    if atualizado:
        conexao.commit()
    else:
        conexao.rollback()

    return atualizado


def buscar_usuario_ativo_por_email(email):
    """Busca conta ativa pelo e-mail, sem expor dados sensíveis."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, nome, email
            FROM usuarios
            WHERE LOWER(TRIM(email)) = LOWER(TRIM(%s))
              AND ativo = TRUE
            LIMIT 1
            """,
            (email,)
        )
        return cursor.fetchone()


def existe_solicitacao_recente(user_id):
    """Evita reenvio contínuo de códigos para a mesma conta."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT 1 FROM password_reset_tokens
            WHERE user_id = %s
              AND created_at > NOW() - INTERVAL '60 seconds'
            LIMIT 1
            """,
            (user_id,)
        )
        return cursor.fetchone() is not None


def incrementar_tentativas_por_email(email):
    """Registra tentativas inválidas para o código mais recente."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET attempts = attempts + 1
            WHERE id = (
                SELECT t.id
                FROM password_reset_tokens t
                JOIN usuarios u ON u.id = t.user_id
                WHERE LOWER(TRIM(u.email)) = LOWER(TRIM(%s))
                  AND t.used_at IS NULL
                  AND t.expires_at > NOW()
                  AND t.attempts < 5
                ORDER BY t.created_at DESC
                LIMIT 1
            )
            """,
            (email,)
        )
    conexao.commit()


def invalidar_tokens_redefinicao(user_id):
    """Invalida solicitações anteriores do usuário."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = NOW()
            WHERE user_id = %s AND used_at IS NULL
            """,
            (user_id,)
        )
    conexao.commit()


def criar_token_redefinicao(user_id, token_hash):
    """Armazena somente o hash do código de recuperação."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO password_reset_tokens
                (user_id, token_hash, expires_at, attempts)
            VALUES (%s, %s, NOW() + INTERVAL '10 minutes', 0)
            """,
            (user_id, token_hash)
        )
    conexao.commit()


def buscar_token_redefinicao(email, token_hash):
    """Localiza um código válido e ainda não utilizado."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT t.id, t.user_id, t.attempts
            FROM password_reset_tokens t
            JOIN usuarios u ON u.id = t.user_id
            WHERE LOWER(TRIM(u.email)) = LOWER(TRIM(%s))
              AND t.token_hash = %s
              AND t.used_at IS NULL
              AND t.expires_at > NOW()
              AND t.attempts < 5
              AND u.ativo = TRUE
            ORDER BY t.created_at DESC
            LIMIT 1
            """,
            (email, token_hash)
        )
        return cursor.fetchone()


def registrar_tentativa_token(token_id):
    """Conta tentativa de validação de código."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET attempts = attempts + 1
            WHERE id = %s AND used_at IS NULL
            """,
            (token_id,)
        )
    conexao.commit()


def atualizar_senha_e_consumir_token(token_id, user_id, senha_hash):
    """Atualiza a senha e consome o código na mesma transação."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            UPDATE usuarios
            SET senha_hash = %s, atualizado_em = NOW()
            WHERE id = %s AND ativo = TRUE
            """,
            (senha_hash, user_id)
        )

        if cursor.rowcount != 1:
            conexao.rollback()
            return False

        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = NOW()
            WHERE id = %s AND user_id = %s AND used_at IS NULL
              AND expires_at > NOW() AND attempts < 5
            """,
            (token_id, user_id)
        )

        if cursor.rowcount != 1:
            conexao.rollback()
            return False

    conexao.commit()
    return True
