from app.extensions import get_db


def buscar_por_login(login):
    conexao = get_db()
    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, login, senha_hash, funcao_referencia, ativo
            FROM usuarios
            WHERE login = %s
            LIMIT 1
        """, (login,))
        return cursor.fetchone()


def buscar_usuario_por_id(usuario_id):
    conexao = get_db()
    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, login, funcao_referencia, ativo
            FROM usuarios
            WHERE id = %s
            LIMIT 1
        """, (usuario_id,))
        return cursor.fetchone()


def usuario_esta_ativo(usuario_id):
    conexao = get_db()
    with conexao.cursor() as cursor:
        cursor.execute("SELECT ativo FROM usuarios WHERE id = %s LIMIT 1", (usuario_id,))
        registro = cursor.fetchone()
    return bool(registro and registro["ativo"])


def listar_usuarios():
    conexao = get_db()
    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, login, funcao_referencia, ativo
            FROM usuarios
            ORDER BY nome ASC
        """)
        return cursor.fetchall()


def login_existe(login, ignorar_usuario_id=None):
    conexao = get_db()
    with conexao.cursor() as cursor:
        if ignorar_usuario_id is None:
            cursor.execute("SELECT 1 FROM usuarios WHERE login = %s LIMIT 1", (login,))
        else:
            cursor.execute(
                "SELECT 1 FROM usuarios WHERE login = %s AND id <> %s LIMIT 1",
                (login, ignorar_usuario_id)
            )
        return cursor.fetchone() is not None


def criar_usuario(nome, login, senha_hash, funcao_referencia, criado_por):
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO usuarios
                    (nome, login, senha_hash, funcao_referencia, ativo, criado_em, atualizado_em)
                VALUES (%s, %s, %s, %s, 1, NOW(), NOW())
                RETURNING id
            """, (nome, login, senha_hash, funcao_referencia))
            usuario_id = cursor.fetchone()["id"]
            registrar_auditoria(cursor, criado_por, "criar_usuario", usuario_id,
                                f"Conta {login} criada.")
        conexao.commit()
        return usuario_id
    except Exception:
        conexao.rollback()
        raise


def atualizar_usuario(usuario_id, nome, login, funcao_referencia, senha_hash, alterado_por):
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            if senha_hash:
                cursor.execute("""
                    UPDATE usuarios
                    SET nome = %s, login = %s, funcao_referencia = %s,
                        senha_hash = %s, atualizado_em = NOW()
                    WHERE id = %s
                """, (nome, login, funcao_referencia, senha_hash, usuario_id))
            else:
                cursor.execute("""
                    UPDATE usuarios
                    SET nome = %s, login = %s, funcao_referencia = %s,
                        atualizado_em = NOW()
                    WHERE id = %s
                """, (nome, login, funcao_referencia, usuario_id))
            if cursor.rowcount == 0:
                conexao.rollback()
                return False
            registrar_auditoria(cursor, alterado_por, "editar_usuario", usuario_id,
                                f"Dados da conta {login} atualizados.")
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise


def atualizar_status_usuario(usuario_id, ativo, alterado_por):
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                UPDATE usuarios
                SET ativo = %s, atualizado_em = NOW()
                WHERE id = %s
                RETURNING login
            """, (1 if ativo else 0, usuario_id))
            registro = cursor.fetchone()
            if not registro:
                conexao.rollback()
                return False
            acao = "desbloquear_usuario" if ativo else "bloquear_usuario"
            registrar_auditoria(cursor, alterado_por, acao, usuario_id,
                                f"Conta {registro['login']} {'ativada' if ativo else 'bloqueada'}.")
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise


def registrar_auditoria(cursor, autor_id, acao, registro_id, detalhes):
    cursor.execute("""
        INSERT INTO logs_auditoria
            (usuario_id, data_hora, modulo, acao, entidade, registro_id, resultado, detalhes_resumidos)
        VALUES (%s, NOW(), 'usuarios', %s, 'usuarios', %s, 'sucesso', %s)
    """, (autor_id, acao, registro_id, detalhes))
