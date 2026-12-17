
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


def buscar_por_id(usuario_id):
    """Busca dados administrativos de uma conta sem retornar o hash."""
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, login, funcao_referencia, ativo, criado_em,
                   atualizado_em, ultimo_login_em
            FROM usuarios
            WHERE id = %s
            LIMIT 1
        """, (usuario_id,))
        return cursor.fetchone()


def listar_permissoes_disponiveis():
    """Lista o catálogo oficial de permissões cadastradas."""
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT codigo, modulo, acao, descricao
            FROM permissoes
            ORDER BY modulo, acao, codigo
        """)
        return cursor.fetchall()


def criar_usuario(dados, criado_por):
    """Cria uma conta e registra a operação na mesma transação."""
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO usuarios
                    (nome, login, senha_hash, funcao_referencia, ativo,
                     criado_em, atualizado_em)
                VALUES (%s, %s, %s, %s, TRUE, NOW(), NOW())
                RETURNING id
            """, (dados["nome"], dados["login"], dados["senha_hash"],
                  dados.get("funcao_referencia")))
            usuario_id = cursor.fetchone()["id"]
            cursor.execute("""
                INSERT INTO logs_auditoria
                    (usuario_id, data_hora, modulo, acao, entidade,
                     registro_id, resultado, detalhes_resumidos)
                VALUES (%s, NOW(), 'usuarios', 'criar_usuario',
                        'usuarios', %s, 'sucesso', %s)
            """, (criado_por, usuario_id,
                  f"Conta {dados['login']} criada."))
        conexao.commit()
        return usuario_id
    except Exception:
        conexao.rollback()
        raise


def atualizar_usuario(usuario_id, dados, atualizado_por):
    """Atualiza dados da conta; senha só muda quando uma nova é fornecida."""
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            if dados.get("senha_hash"):
                cursor.execute("""
                    UPDATE usuarios
                    SET nome = %s, login = %s, funcao_referencia = %s,
                        senha_hash = %s, atualizado_em = NOW()
                    WHERE id = %s
                """, (dados["nome"], dados["login"],
                      dados.get("funcao_referencia"), dados["senha_hash"],
                      usuario_id))
            else:
                cursor.execute("""
                    UPDATE usuarios
                    SET nome = %s, login = %s, funcao_referencia = %s,
                        atualizado_em = NOW()
                    WHERE id = %s
                """, (dados["nome"], dados["login"],
                      dados.get("funcao_referencia"), usuario_id))
            if cursor.rowcount == 0:
                conexao.rollback()
                return False
            cursor.execute("""
                INSERT INTO logs_auditoria
                    (usuario_id, data_hora, modulo, acao, entidade,
                     registro_id, resultado, detalhes_resumidos)
                VALUES (%s, NOW(), 'usuarios', 'editar_usuario',
                        'usuarios', %s, 'sucesso', %s)
            """, (atualizado_por, usuario_id,
                  f"Dados da conta {dados['login']} atualizados."))
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise


def alterar_status_usuario(usuario_id, ativo, alterado_por):
    """Ativa ou bloqueia uma conta e registra a mudança."""
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                UPDATE usuarios
                SET ativo = %s, atualizado_em = NOW()
                WHERE id = %s
                RETURNING login
            """, (bool(ativo), usuario_id))
            usuario = cursor.fetchone()
            if not usuario:
                conexao.rollback()
                return False
            cursor.execute("""
                INSERT INTO logs_auditoria
                    (usuario_id, data_hora, modulo, acao, entidade,
                     registro_id, resultado, detalhes_resumidos)
                VALUES (%s, NOW(), 'usuarios', %s, 'usuarios', %s,
                        'sucesso', %s)
            """, (alterado_por,
                  "ativar_usuario" if ativo else "bloquear_usuario",
                  usuario_id,
                  f"Conta {usuario['login']} {'ativada' if ativo else 'bloqueada'}."))
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise
