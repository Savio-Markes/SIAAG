
# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


# ============================================================
# CONSULTAS DE PROJETOS
# ============================================================

def listar_projetos(usuario_id, filtros=None):
    """Lista somente projetos aos quais o usuário possui vínculo."""

    filtros = filtros or {}

    condicoes = [
        """
        (
            p.responsavel_id = %s
            OR EXISTS (
                SELECT 1
                FROM participantes_projeto pp
                WHERE pp.projeto_id = p.id
                  AND pp.usuario_id = %s
            )
        )
        """
    ]

    parametros = [usuario_id, usuario_id]

    busca = (filtros.get("busca") or "").strip()
    situacao = (filtros.get("situacao") or "").strip()

    if busca:
        condicoes.append("""
            (
                p.titulo ILIKE %s
                OR p.area_tema ILIKE %s
                OR u.nome ILIKE %s
            )
        """)
        termo = f"%{busca}%"
        parametros.extend([termo, termo, termo])

    if situacao:
        condicoes.append("p.situacao = %s")
        parametros.append(situacao)

    sql = f"""
        SELECT
            p.id,
            p.titulo,
            p.area_tema,
            p.responsavel_id,
            u.nome AS responsavel_nome,
            p.inicio_em,
            p.fim_em,
            p.situacao,
            p.andamento
        FROM projetos_pesquisa p
        LEFT JOIN usuarios u ON u.id = p.responsavel_id
        WHERE {" AND ".join(condicoes)}
        ORDER BY p.inicio_em DESC NULLS LAST, p.titulo ASC
        LIMIT 200
    """

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(sql, parametros)
        return cursor.fetchall()


def buscar_projeto(projeto_id, usuario_id):
    """Busca um projeto respeitando o vínculo do usuário."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                p.*,
                u.nome AS responsavel_nome
            FROM projetos_pesquisa p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            WHERE p.id = %s
              AND (
                  p.responsavel_id = %s
                  OR EXISTS (
                      SELECT 1
                      FROM participantes_projeto pp
                      WHERE pp.projeto_id = p.id
                        AND pp.usuario_id = %s
                  )
              )
            """,
            (projeto_id, usuario_id, usuario_id)
        )

        return cursor.fetchone()


def listar_participantes(projeto_id):
    """Lista participantes vinculados ao projeto."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                pp.id,
                pp.usuario_id,
                pp.nome_externo,
                pp.papel,
                u.nome AS usuario_nome
            FROM participantes_projeto pp
            LEFT JOIN usuarios u ON u.id = pp.usuario_id
            WHERE pp.projeto_id = %s
            ORDER BY COALESCE(u.nome, pp.nome_externo) ASC
            """,
            (projeto_id,)
        )

        return cursor.fetchall()


def listar_usuarios_ativos():
    """Lista usuários ativos para seleção de responsáveis e participantes."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, nome
            FROM usuarios
            WHERE ativo IS TRUE
            ORDER BY nome ASC
            """
        )

        return cursor.fetchall()


# ============================================================
# CADASTRO DE PROJETOS
# ============================================================

def criar_projeto(dados, participantes=None, criado_por=None):
    """Cria o projeto e seus participantes."""

    participantes = participantes or []
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO projetos_pesquisa (
                    titulo,
                    objetivo,
                    responsavel_id,
                    area_tema,
                    inicio_em,
                    fim_em,
                    andamento,
                    situacao,
                    referencias,
                    criado_em,
                    atualizado_em
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, NOW(), NOW()
                )
                RETURNING id
                """,
                (
                    dados["titulo"],
                    dados.get("objetivo"),
                    dados.get("responsavel_id"),
                    dados.get("area_tema"),
                    dados.get("inicio_em"),
                    dados.get("fim_em"),
                    dados.get("andamento"),
                    dados.get("situacao"),
                    dados.get("referencias")
                )
            )

            projeto_id = cursor.fetchone()["id"]

            for participante in participantes:
                cursor.execute(
                    """
                    INSERT INTO participantes_projeto (
                        projeto_id,
                        usuario_id,
                        nome_externo,
                        papel
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        projeto_id,
                        participante.get("usuario_id"),
                        participante.get("nome_externo"),
                        participante.get("papel")
                    )
                )

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'pesquisa', 'cadastrar',
                          'projetos_pesquisa', %s, 'sucesso', %s)
            """, (criado_por, projeto_id,
                  f"Projeto '{dados.get('titulo')}' cadastrado."))

        conexao.commit()
        return projeto_id

    except Exception:
        conexao.rollback()
        raise


# ============================================================
# EDIÇÃO DE PROJETOS
# ============================================================

def atualizar_projeto(projeto_id, dados, participantes=None, atualizado_por=None):
    """Atualiza os dados e substitui os participantes do projeto."""

    participantes = participantes or []
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                UPDATE projetos_pesquisa
                SET
                    titulo = %s,
                    objetivo = %s,
                    responsavel_id = %s,
                    area_tema = %s,
                    inicio_em = %s,
                    fim_em = %s,
                    andamento = %s,
                    situacao = %s,
                    referencias = %s,
                    atualizado_em = NOW()
                WHERE id = %s
                """,
                (
                    dados["titulo"],
                    dados.get("objetivo"),
                    dados.get("responsavel_id"),
                    dados.get("area_tema"),
                    dados.get("inicio_em"),
                    dados.get("fim_em"),
                    dados.get("andamento"),
                    dados.get("situacao"),
                    dados.get("referencias"),
                    projeto_id
                )
            )

            if cursor.rowcount == 0:
                conexao.rollback()
                return False

            cursor.execute(
                """
                DELETE FROM participantes_projeto
                WHERE projeto_id = %s
                """,
                (projeto_id,)
            )

            for participante in participantes:
                cursor.execute(
                    """
                    INSERT INTO participantes_projeto (
                        projeto_id,
                        usuario_id,
                        nome_externo,
                        papel
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        projeto_id,
                        participante.get("usuario_id"),
                        participante.get("nome_externo"),
                        participante.get("papel")
                    )
                )

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'pesquisa', 'editar',
                          'projetos_pesquisa', %s, 'sucesso', %s)
            """, (atualizado_por, projeto_id,
                  f"Projeto '{dados.get('titulo')}' atualizado."))

        conexao.commit()
        return True

    except Exception:
        conexao.rollback()
        raise



# ============================================================
# EXCLUSÃO DE PROJETOS
# ============================================================

def excluir_projeto(projeto_id, motivo, justificativa, excluido_por):
    """Exclui projeto e vínculos em transação, registrando a justificativa."""
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT id, titulo
                FROM projetos_pesquisa
                WHERE id = %s
                FOR UPDATE
            """, (projeto_id,))
            projeto = cursor.fetchone()

            if not projeto:
                conexao.rollback()
                return False

            cursor.execute("""
                DELETE FROM participantes_projeto
                WHERE projeto_id = %s
            """, (projeto_id,))

            cursor.execute("""
                DELETE FROM projetos_pesquisa
                WHERE id = %s
            """, (projeto_id,))

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao,
                    entidade, registro_id, resultado, detalhes_resumidos
                ) VALUES (
                    %s, NOW(), 'pesquisa', 'excluir_projeto',
                    'projetos_pesquisa', %s, 'sucesso', %s
                )
            """, (
                excluido_por,
                projeto_id,
                (
                    f"Projeto '{projeto['titulo']}' excluído. "
                    f"Motivo: {motivo}. Justificativa: {justificativa}"
                )[:500]
            ))

        conexao.commit()
        return True

    except Exception:
        conexao.rollback()
        raise
