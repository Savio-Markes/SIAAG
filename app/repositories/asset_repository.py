
from app.extensions import get_db


# =========================================================
# CONSULTA DE PATRIMÔNIOS
# =========================================================

def listar_patrimonios():
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT
                p.id,
                p.codigo_tombamento,
                p.nome,
                p.categoria,
                p.modelo_descricao,
                p.localizacao,
                p.data_aquisicao,
                p.estado_conservacao,
                p.responsavel_id,
                u.nome AS responsavel,
                p.situacao,
                p.observacoes
            FROM patrimonios p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            ORDER BY p.nome ASC
        """)

        return cursor.fetchall()


def buscar_patrimonio(patrimonio_id):
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT
                p.*,
                u.nome AS responsavel
            FROM patrimonios p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            WHERE p.id = %s
        """, (patrimonio_id,))

        return cursor.fetchone()


def codigo_tombamento_existe(codigo_tombamento, ignorar_id=None):
    """Verifica se o código de tombamento já está cadastrado."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        if ignorar_id is not None:
            cursor.execute("""
                SELECT 1
                FROM patrimonios
                WHERE codigo_tombamento = %s
                  AND id <> %s
                LIMIT 1
            """, (codigo_tombamento, ignorar_id))

        else:
            cursor.execute("""
                SELECT 1
                FROM patrimonios
                WHERE codigo_tombamento = %s
                LIMIT 1
            """, (codigo_tombamento,))

        return cursor.fetchone() is not None


# =========================================================
# EXCLUSÃO DE PATRIMÔNIO
# =========================================================

def excluir_patrimonio(patrimonio_id, excluido_por):
    """
    Exclui um patrimônio somente quando não possui manutenções.
    Retorna: excluido, possui_manutencoes ou nao_encontrado.
    """

    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                DELETE FROM patrimonios AS p
                WHERE p.id = %s
                  AND NOT EXISTS (
                      SELECT 1
                      FROM manutencoes_patrimonio AS m
                      WHERE m.patrimonio_id = p.id
                  )
                RETURNING p.id, p.nome
            """, (patrimonio_id,))

            excluido = cursor.fetchone()

            if excluido:
                cursor.execute("""
                    INSERT INTO logs_auditoria (
                        usuario_id, data_hora, modulo, acao, entidade,
                        registro_id, resultado, detalhes_resumidos
                    ) VALUES (%s, NOW(), 'patrimonio', 'excluir',
                              'patrimonios', %s, 'sucesso', %s)
                """, (excluido_por, excluido["id"],
                      f"Patrimônio '{excluido['nome']}' excluído."))
                conexao.commit()
                return "excluido"

            cursor.execute("""
                SELECT 1
                FROM patrimonios
                WHERE id = %s
                LIMIT 1
            """, (patrimonio_id,))

            existe = cursor.fetchone()

            if not existe:
                conexao.rollback()
                return "nao_encontrado"

            cursor.execute("""
                SELECT 1
                FROM manutencoes_patrimonio
                WHERE patrimonio_id = %s
                LIMIT 1
            """, (patrimonio_id,))

            possui_manutencoes = cursor.fetchone() is not None

            conexao.rollback()

            if possui_manutencoes:
                return "possui_manutencoes"

            raise RuntimeError(
                "Não foi possível confirmar a exclusão do patrimônio."
            )

    except Exception:
        conexao.rollback()
        raise


# =========================================================
# CADASTRO DE PATRIMÔNIO
# =========================================================

def cadastrar_patrimonio(dados, criado_por):
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO patrimonios (
                    codigo_tombamento,
                    nome,
                    categoria,
                    modelo_descricao,
                    localizacao,
                    data_aquisicao,
                    estado_conservacao,
                    responsavel_id,
                    situacao,
                    observacoes,
                    criado_em
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, NOW()
                )
                RETURNING id
            """, (
                dados.get("codigo_tombamento"),
                dados.get("nome"),
                dados.get("categoria"),
                dados.get("modelo_descricao"),
                dados.get("localizacao"),
                dados.get("data_aquisicao"),
                dados.get("estado_conservacao"),
                dados.get("responsavel_id"),
                dados.get("situacao") or "Ativo",
                dados.get("observacoes")
            ))

            patrimonio = cursor.fetchone()

            if not patrimonio:
                raise RuntimeError(
                    "O banco não retornou o ID do patrimônio cadastrado."
                )

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'patrimonio', 'cadastrar',
                          'patrimonios', %s, 'sucesso', %s)
            """, (criado_por, patrimonio["id"],
                  f"Patrimônio '{dados.get('nome')}' cadastrado."))
            conexao.commit()

            return patrimonio["id"]

    except Exception:
        conexao.rollback()
        raise


# =========================================================
# EDIÇÃO DE PATRIMÔNIO
# =========================================================

def atualizar_patrimonio(patrimonio_id, dados, atualizado_por):
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                UPDATE patrimonios
                SET
                    codigo_tombamento = %s,
                    nome = %s,
                    categoria = %s,
                    modelo_descricao = %s,
                    localizacao = %s,
                    data_aquisicao = %s,
                    estado_conservacao = %s,
                    responsavel_id = %s,
                    situacao = %s,
                    observacoes = %s,
                    atualizado_em = NOW()
                WHERE id = %s
            """, (
                dados.get("codigo_tombamento"),
                dados.get("nome"),
                dados.get("categoria"),
                dados.get("modelo_descricao"),
                dados.get("localizacao"),
                dados.get("data_aquisicao"),
                dados.get("estado_conservacao"),
                dados.get("responsavel_id"),
                dados.get("situacao") or "Ativo",
                dados.get("observacoes"),
                patrimonio_id
            ))

            atualizado = cursor.rowcount > 0
            if atualizado:
                cursor.execute("""
                    INSERT INTO logs_auditoria (
                        usuario_id, data_hora, modulo, acao, entidade,
                        registro_id, resultado, detalhes_resumidos
                    ) VALUES (%s, NOW(), 'patrimonio', 'editar',
                              'patrimonios', %s, 'sucesso', %s)
                """, (atualizado_por, patrimonio_id,
                      f"Patrimônio '{dados.get('nome')}' atualizado."))

            conexao.commit()

            return atualizado

    except Exception:
        conexao.rollback()
        raise


# =========================================================
# MANUTENÇÕES
# =========================================================

def listar_manutencoes(patrimonio_id):
    """Lista o histórico de manutenções de um patrimônio."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT
                m.id,
                m.patrimonio_id,
                m.data_abertura,
                m.tipo,
                m.descricao,
                m.responsavel_fornecedor,
                m.custo_centavos,
                m.situacao,
                m.data_conclusao,
                m.proxima_revisao,
                m.criado_em,
                u.nome AS criado_por_nome
            FROM manutencoes_patrimonio m
            LEFT JOIN usuarios u ON u.id = m.criado_por
            WHERE m.patrimonio_id = %s
            ORDER BY m.data_abertura DESC, m.id DESC
        """, (patrimonio_id,))

        return cursor.fetchall()


def cadastrar_manutencao(patrimonio_id, dados, usuario_id):
    """Registra uma manutenção vinculada ao patrimônio."""

    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO manutencoes_patrimonio (
                    patrimonio_id,
                    data_abertura,
                    tipo,
                    descricao,
                    responsavel_fornecedor,
                    custo_centavos,
                    situacao,
                    data_conclusao,
                    proxima_revisao,
                    criado_por,
                    criado_em,
                    atualizado_em
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, NOW(), NOW()
                )
                RETURNING id
            """, (
                patrimonio_id,
                dados["data_abertura"],
                dados["tipo"],
                dados["descricao"],
                dados.get("responsavel_fornecedor"),
                dados.get("custo_centavos"),
                dados["situacao"],
                dados.get("data_conclusao"),
                dados.get("proxima_revisao"),
                usuario_id
            ))

            manutencao = cursor.fetchone()
            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'patrimonio', 'cadastrar_manutencao',
                          'manutencoes_patrimonio', %s, 'sucesso', %s)
            """, (
                usuario_id, manutencao["id"],
                f"Manutenção cadastrada para o patrimônio {patrimonio_id}."
            ))

            conexao.commit()

            return manutencao["id"]

    except Exception:
        conexao.rollback()
        raise


def buscar_manutencao(manutencao_id):
    conexao = get_db()
    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT m.*, p.nome AS patrimonio_nome,
                   p.codigo_tombamento, p.localizacao AS patrimonio_localizacao
            FROM manutencoes_patrimonio m
            JOIN patrimonios p ON p.id = m.patrimonio_id
            WHERE m.id = %s
        """, (manutencao_id,))
        return cursor.fetchone()


def atualizar_manutencao(manutencao_id, dados, usuario_id):
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                UPDATE manutencoes_patrimonio
                SET data_abertura=%s, tipo=%s, descricao=%s,
                    responsavel_fornecedor=%s, custo_centavos=%s,
                    situacao=%s, data_conclusao=%s, proxima_revisao=%s,
                    atualizado_em=NOW()
                WHERE id=%s RETURNING patrimonio_id
            """, (
                dados["data_abertura"], dados["tipo"], dados["descricao"],
                dados.get("responsavel_fornecedor"), dados.get("custo_centavos"),
                dados["situacao"], dados.get("data_conclusao"),
                dados.get("proxima_revisao"), manutencao_id
            ))
            registro = cursor.fetchone()
            if not registro:
                conexao.rollback()
                return False
            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'patrimonio', 'editar_manutencao',
                          'manutencoes_patrimonio', %s, 'sucesso', %s)
            """, (usuario_id, manutencao_id,
                  f"Manutenção do patrimônio {registro['patrimonio_id']} atualizada."))
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise


def excluir_manutencao(manutencao_id, usuario_id, justificativa):
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT patrimonio_id
                FROM manutencoes_patrimonio
                WHERE id=%s FOR UPDATE
            """, (manutencao_id,))
            registro = cursor.fetchone()
            if not registro:
                conexao.rollback()
                return False
            cursor.execute("DELETE FROM manutencoes_patrimonio WHERE id=%s", (manutencao_id,))
            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao, entidade,
                    registro_id, resultado, detalhes_resumidos
                ) VALUES (%s, NOW(), 'patrimonio', 'excluir_manutencao',
                          'manutencoes_patrimonio', %s, 'sucesso', %s)
            """, (
                usuario_id, manutencao_id,
                f"Manutenção do patrimônio {registro['patrimonio_id']} excluída. "
                f"Justificativa: {justificativa}"[:500]
            ))
        conexao.commit()
        return True
    except Exception:
        conexao.rollback()
        raise

def listar_todas_manutencoes():
    """Lista manutenções de todos os patrimônios."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT
                m.id,
                m.patrimonio_id,
                p.codigo_tombamento,
                p.nome AS patrimonio_nome,
                p.localizacao AS patrimonio_localizacao,
                m.data_abertura,
                m.tipo,
                m.descricao,
                m.responsavel_fornecedor,
                m.custo_centavos,
                m.situacao,
                m.data_conclusao,
                m.proxima_revisao,
                m.criado_em,
                u.nome AS criado_por_nome
            FROM manutencoes_patrimonio m
            INNER JOIN patrimonios p
                ON p.id = m.patrimonio_id
            LEFT JOIN usuarios u
                ON u.id = m.criado_por
            ORDER BY
                CASE
                    WHEN m.situacao ILIKE '%aberta%' THEN 0
                    WHEN m.situacao ILIKE '%andamento%' THEN 1
                    ELSE 2
                END,
                m.data_abertura DESC,
                m.id DESC
        """)

        return cursor.fetchall()
