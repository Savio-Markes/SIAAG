
# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


class ActivityRepositoryError(Exception):
    """Erro relacionado ao acesso aos dados das atividades."""
    pass


# ============================================================
# CONSULTAS AUXILIARES
# ============================================================

def listar_responsaveis():
    """Lista usuários ativos disponíveis para assumir atividades."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                nome
            FROM usuarios
            WHERE ativo = 1
            ORDER BY nome ASC
            """
        )

        return cursor.fetchall()


def listar_animais_disponiveis():
    """Lista animais ativos para associação às atividades."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                identificacao,
                nome,
                especie
            FROM animais
            WHERE ativo = 1
            ORDER BY identificacao ASC
            """
        )

        return cursor.fetchall()


# ============================================================
# LISTAGEM DE ATIVIDADES
# ============================================================

def listar_atividades(
    filtros=None,
    limite=100,
    deslocamento=0
):
    """
    Lista atividades com responsável e animal relacionados.

    Filtros disponíveis:
        busca
        situacao
    """

    filtros = filtros or {}

    condicoes = ["1 = 1"]
    parametros = []

    busca = filtros.get("busca")

    if busca:
        condicoes.append(
            """
            (
                a.titulo LIKE %s
                OR a.tipo LIKE %s
                OR a.area_cultura_local LIKE %s
                OR a.local LIKE %s
            )
            """
        )

        termo = f"%{busca}%"

        parametros.extend([
            termo,
            termo,
            termo,
            termo
        ])

    situacao = filtros.get("situacao")

    if situacao:
        condicoes.append("a.situacao = %s")
        parametros.append(situacao)

    consulta = f"""
        SELECT
            a.id,
            a.titulo,
            a.tipo,
            a.descricao,
            a.inicio_em,
            a.responsavel_id,
            u.nome AS responsavel_nome,
            a.area_cultura_local,
            a.animal_id,
            an.identificacao AS animal_identificacao,
            an.nome AS animal_nome,
            a.lote_animal,
            a.local,
            a.situacao,
            a.observacoes,
            a.criado_em,
            a.atualizado_em

        FROM atividades a

        LEFT JOIN usuarios u
            ON u.id = a.responsavel_id

        LEFT JOIN animais an
            ON an.id = a.animal_id

        WHERE {" AND ".join(condicoes)}

        ORDER BY
            a.inicio_em DESC,
            a.id DESC

        LIMIT %s OFFSET %s
    """

    parametros.extend([
        max(1, min(int(limite), 500)),
        max(0, int(deslocamento))
    ])

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, parametros)
        return cursor.fetchall()


def contar_atividades(filtros=None):
    """Conta atividades considerando os filtros informados."""

    filtros = filtros or {}

    condicoes = ["1 = 1"]
    parametros = []

    busca = filtros.get("busca")

    if busca:
        condicoes.append(
            """
            (
                titulo LIKE %s
                OR tipo LIKE %s
                OR area_cultura_local LIKE %s
                OR local LIKE %s
            )
            """
        )

        termo = f"%{busca}%"

        parametros.extend([
            termo,
            termo,
            termo,
            termo
        ])

    situacao = filtros.get("situacao")

    if situacao:
        condicoes.append("situacao = %s")
        parametros.append(situacao)

    consulta = f"""
        SELECT COUNT(*) AS total
        FROM atividades
        WHERE {" AND ".join(condicoes)}
    """

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, parametros)
        resultado = cursor.fetchone()

        return resultado["total"]


# ============================================================
# CONSULTA INDIVIDUAL
# ============================================================

def buscar_atividade_por_id(atividade_id):
    """Busca uma atividade com os dados relacionados."""

    consulta = """
        SELECT
            a.id,
            a.titulo,
            a.tipo,
            a.descricao,
            a.inicio_em,
            a.responsavel_id,
            u.nome AS responsavel_nome,
            a.area_cultura_local,
            a.animal_id,
            an.identificacao AS animal_identificacao,
            an.nome AS animal_nome,
            a.lote_animal,
            a.local,
            a.situacao,
            a.observacoes,
            a.criado_em,
            a.atualizado_em

        FROM atividades a

        LEFT JOIN usuarios u
            ON u.id = a.responsavel_id

        LEFT JOIN animais an
            ON an.id = a.animal_id

        WHERE a.id = %s

        LIMIT 1
    """

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, (atividade_id,))
        return cursor.fetchone()


# ============================================================
# CADASTRO DE ATIVIDADE
# ============================================================

def criar_atividade(dados, criado_por):
    """
    Cadastra uma atividade e registra auditoria
    na mesma transação.
    """

    conexao = get_db()

    try:
        with conexao.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO atividades (
                    titulo,
                    tipo,
                    descricao,
                    inicio_em,
                    responsavel_id,
                    area_cultura_local,
                    animal_id,
                    lote_animal,
                    local,
                    situacao,
                    observacoes,
                    criado_em,
                    atualizado_em
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, NOW(), NOW()
                )
                """,
                (
                    dados["titulo"],
                    dados.get("tipo"),
                    dados.get("descricao"),
                    dados.get("inicio_em"),
                    dados.get("responsavel_id"),
                    dados.get("area_cultura_local"),
                    dados.get("animal_id"),
                    dados.get("lote_animal"),
                    dados.get("local"),
                    dados.get("situacao"),
                    dados.get("observacoes")
                )
            )

            atividade_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO logs_auditoria (
                    usuario_id,
                    data_hora,
                    modulo,
                    acao,
                    entidade,
                    registro_id,
                    resultado,
                    detalhes_resumidos
                ) VALUES (
                    %s,
                    NOW(),
                    'atividades',
                    'cadastrar_atividade',
                    'atividades',
                    %s,
                    'sucesso',
                    %s
                )
                """,
                (
                    criado_por,
                    atividade_id,
                    f"Atividade cadastrada: {dados['titulo']}."
                )
            )

        conexao.commit()

        return atividade_id

    except Exception as erro:
        conexao.rollback()

        raise ActivityRepositoryError(
            "Não foi possível cadastrar a atividade."
        ) from erro


# ============================================================
# EDIÇÃO DE ATIVIDADE
# ============================================================

def atualizar_atividade(
    atividade_id,
    dados,
    atualizado_por
):
    """
    Atualiza os dados de uma atividade existente
    e registra auditoria na mesma transação.
    """

    campos_permitidos = (
        "titulo",
        "tipo",
        "descricao",
        "inicio_em",
        "responsavel_id",
        "area_cultura_local",
        "animal_id",
        "lote_animal",
        "local",
        "situacao",
        "observacoes"
    )

    campos = []
    parametros = []

    for campo in campos_permitidos:
        if campo in dados:
            campos.append(f"{campo} = %s")
            parametros.append(dados[campo])

    if not campos:
        raise ActivityRepositoryError(
            "Nenhum dado foi informado para atualização."
        )

    campos.append("atualizado_em = NOW()")

    consulta = f"""
        UPDATE atividades
        SET {", ".join(campos)}
        WHERE id = %s
    """

    parametros.append(atividade_id)

    conexao = get_db()

    try:
        with conexao.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, titulo
                FROM atividades
                WHERE id = %s
                FOR UPDATE
                """,
                (atividade_id,)
            )

            atividade = cursor.fetchone()

            if not atividade:
                raise ActivityRepositoryError(
                    "Atividade não encontrada."
                )

            cursor.execute(consulta, parametros)

            cursor.execute(
                """
                INSERT INTO logs_auditoria (
                    usuario_id,
                    data_hora,
                    modulo,
                    acao,
                    entidade,
                    registro_id,
                    resultado,
                    detalhes_resumidos
                ) VALUES (
                    %s,
                    NOW(),
                    'atividades',
                    'editar_atividade',
                    'atividades',
                    %s,
                    'sucesso',
                    %s
                )
                """,
                (
                    atualizado_por,
                    atividade_id,
                    (
                        "Atividade atualizada: "
                        f"{atividade['titulo']}."
                    )
                )
            )

        conexao.commit()

        return True

    except Exception as erro:
        conexao.rollback()

        if isinstance(erro, ActivityRepositoryError):
            raise

        raise ActivityRepositoryError(
            "Não foi possível atualizar a atividade."
        ) from erro


# ============================================================
# INSUMOS VINCULADOS À ATIVIDADE
# ============================================================

def listar_insumos_atividade(atividade_id):
    """
    Consulta os insumos vinculados à atividade,
    preservando os dados históricos.
    """

    consulta = """
        SELECT
            ai.id,
            ai.atividade_id,
            ai.produto_id,
            COALESCE(
                ai.produto_nome,
                p.nome
            ) AS produto_nome,
            ai.lote_id,
            COALESCE(
                ai.unidade,
                p.unidade
            ) AS unidade,
            ai.quantidade,
            ai.movimentacao_id,
            me.data_hora AS movimentacao_data,
            me.motivo AS movimentacao_motivo,
            COALESCE(
                me.lote_codigo,
                lp.codigo_lote
            ) AS lote_codigo

        FROM atividade_insumos ai

        LEFT JOIN produtos p
            ON p.id = ai.produto_id

        LEFT JOIN lotes_produto lp
            ON lp.id = ai.lote_id

        LEFT JOIN movimentacoes_estoque me
            ON me.id = ai.movimentacao_id

        WHERE ai.atividade_id = %s

        ORDER BY ai.id ASC
    """

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, (atividade_id,))
        return cursor.fetchall()
