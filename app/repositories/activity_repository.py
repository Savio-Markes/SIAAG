
# Desenvolvido por: Fábio Barbosa

from decimal import Decimal, InvalidOperation
import logging

from app.extensions import get_db

logger = logging.getLogger(__name__)


class ActivityRepositoryError(Exception):
    """Erro relacionado ao acesso aos dados das atividades."""
    pass


# ============================================================
# CONSULTAS AUXILIARES
# ============================================================

def listar_responsaveis():
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, nome
            FROM usuarios
            WHERE ativo IS TRUE
            ORDER BY nome ASC
        """)
        return cursor.fetchall()


def listar_animais_disponiveis():
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, identificacao, nome, especie
            FROM animais
            WHERE ativo IS TRUE
            ORDER BY identificacao ASC
        """)
        return cursor.fetchall()


def listar_produtos_disponiveis():
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT
                p.id,
                p.nome,
                p.unidade,
                p.controla_lote_validade,
                p.ativo,
                CASE
                    WHEN p.controla_lote_validade IS TRUE THEN
                        COALESCE((
                            SELECT SUM(lp.saldo_atual)
                            FROM lotes_produto lp
                            WHERE lp.produto_id = p.id
                        ), 0)
                    ELSE
                        COALESCE((
                            SELECT SUM(
                                CASE
                                    WHEN me.tipo = 'entrada' THEN me.quantidade
                                    WHEN me.tipo = 'saida' THEN -me.quantidade
                                    WHEN me.tipo = 'ajuste'
                                         AND me.sentido_ajuste = 'acrescimo'
                                        THEN me.quantidade
                                    WHEN me.tipo = 'ajuste'
                                         AND me.sentido_ajuste = 'reducao'
                                        THEN -me.quantidade
                                    ELSE 0
                                END
                            )
                            FROM movimentacoes_estoque me
                            WHERE me.produto_id = p.id
                        ), 0)
                END AS saldo_atual
            FROM produtos p
            WHERE p.ativo IS TRUE
            ORDER BY p.nome ASC
        """)
        return cursor.fetchall()


def listar_lotes_disponiveis(produto_id):
    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT id, produto_id, codigo_lote, validade, saldo_atual
            FROM lotes_produto
            WHERE produto_id = %s
              AND saldo_atual > 0
            ORDER BY validade ASC, id ASC
        """, (produto_id,))
        return cursor.fetchall()


# ============================================================
# LISTAGEM DE ATIVIDADES
# ============================================================

def listar_atividades(filtros=None, limite=100, deslocamento=0):
    filtros = filtros or {}
    condicoes = ["1 = 1"]
    parametros = []

    busca = filtros.get("busca")

    if busca:
        condicoes.append("""
            (
                a.titulo ILIKE %s
                OR a.tipo ILIKE %s
                OR a.area_cultura_local ILIKE %s
                OR a.local ILIKE %s
            )
        """)
        termo = f"%{busca}%"
        parametros.extend([termo] * 4)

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
        LEFT JOIN usuarios u ON u.id = a.responsavel_id
        LEFT JOIN animais an ON an.id = a.animal_id
        WHERE {" AND ".join(condicoes)}
        ORDER BY a.inicio_em DESC, a.id DESC
        LIMIT %s OFFSET %s
    """

    parametros.extend([
        max(1, min(int(limite), 500)),
        max(0, int(deslocamento))
    ])

    with get_db().cursor() as cursor:
        cursor.execute(consulta, parametros)
        return cursor.fetchall()


def contar_atividades(filtros=None):
    filtros = filtros or {}
    condicoes = ["1 = 1"]
    parametros = []

    busca = filtros.get("busca")

    if busca:
        condicoes.append("""
            (
                titulo ILIKE %s
                OR tipo ILIKE %s
                OR area_cultura_local ILIKE %s
                OR local ILIKE %s
            )
        """)
        termo = f"%{busca}%"
        parametros.extend([termo] * 4)

    situacao = filtros.get("situacao")

    if situacao:
        condicoes.append("situacao = %s")
        parametros.append(situacao)

    consulta = f"""
        SELECT COUNT(*) AS total
        FROM atividades
        WHERE {" AND ".join(condicoes)}
    """

    with get_db().cursor() as cursor:
        cursor.execute(consulta, parametros)
        return cursor.fetchone()["total"]


# ============================================================
# CONSULTA INDIVIDUAL
# ============================================================

def buscar_atividade_por_id(atividade_id):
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
        LEFT JOIN usuarios u ON u.id = a.responsavel_id
        LEFT JOIN animais an ON an.id = a.animal_id
        WHERE a.id = %s
        LIMIT 1
    """

    with get_db().cursor() as cursor:
        cursor.execute(consulta, (atividade_id,))
        return cursor.fetchone()


# ============================================================
# APOIO AO CONSUMO DE INSUMOS
# ============================================================

def _converter_quantidade_insumo(valor):
    try:
        quantidade = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ActivityRepositoryError(
            "A quantidade de um dos insumos é inválida."
        )

    if not quantidade.is_finite() or quantidade <= 0:
        raise ActivityRepositoryError(
            "A quantidade dos insumos deve ser maior que zero."
        )

    return quantidade


def _obter_saldo_produto_sem_lote(cursor, produto_id):
    cursor.execute("""
        SELECT COALESCE(
            SUM(
                CASE
                    WHEN tipo = 'entrada' THEN quantidade
                    WHEN tipo = 'saida' THEN -quantidade
                    WHEN tipo = 'ajuste'
                         AND sentido_ajuste = 'acrescimo'
                        THEN quantidade
                    WHEN tipo = 'ajuste'
                         AND sentido_ajuste = 'reducao'
                        THEN -quantidade
                    ELSE 0
                END
            ), 0
        ) AS saldo
        FROM movimentacoes_estoque
        WHERE produto_id = %s
    """, (produto_id,))

    resultado = cursor.fetchone()
    return Decimal(str(resultado["saldo"] or 0))


def _registrar_insumos_atividade(
    cursor,
    atividade_id,
    titulo_atividade,
    responsavel_id,
    insumos
):
    if not insumos:
        return

    if not isinstance(insumos, list):
        raise ActivityRepositoryError(
            "A lista de insumos da atividade é inválida."
        )

    produtos_processados = set()

    for item in insumos:
        if not isinstance(item, dict):
            raise ActivityRepositoryError(
                "Um dos insumos informados é inválido."
            )

        try:
            produto_id = int(item.get("produto_id"))
        except (TypeError, ValueError):
            raise ActivityRepositoryError(
                "Selecione um produto válido para cada insumo."
            )

        if produto_id <= 0:
            raise ActivityRepositoryError(
                "Selecione um produto válido para cada insumo."
            )

        if produto_id in produtos_processados:
            raise ActivityRepositoryError(
                "O mesmo produto não pode ser repetido na lista de insumos."
            )

        produtos_processados.add(produto_id)
        quantidade = _converter_quantidade_insumo(
            item.get("quantidade")
        )

        cursor.execute("""
            SELECT id, nome, unidade, ativo, controla_lote_validade
            FROM produtos
            WHERE id = %s
            FOR UPDATE
        """, (produto_id,))

        produto = cursor.fetchone()

        if not produto:
            raise ActivityRepositoryError(
                "Um dos produtos selecionados não existe."
            )

        if not produto["ativo"]:
            raise ActivityRepositoryError(
                f"O produto {produto['nome']} está inativo."
            )

        controla_lote = bool(produto["controla_lote_validade"])
        lote_id = item.get("lote_id")

        if lote_id in ("", None):
            lote_id = None
        else:
            try:
                lote_id = int(lote_id)
            except (TypeError, ValueError):
                raise ActivityRepositoryError(
                    f"Selecione um lote válido para {produto['nome']}."
                )

            if lote_id <= 0:
                raise ActivityRepositoryError(
                    f"Selecione um lote válido para {produto['nome']}."
                )

        if controla_lote and lote_id is None:
            raise ActivityRepositoryError(
                f"Selecione o lote do produto {produto['nome']}."
            )

        if not controla_lote and lote_id is not None:
            raise ActivityRepositoryError(
                f"O produto {produto['nome']} não utiliza controle de lote."
            )

        lote_codigo = None

        if controla_lote:
            cursor.execute("""
                SELECT id, produto_id, codigo_lote, saldo_atual
                FROM lotes_produto
                WHERE id = %s
                FOR UPDATE
            """, (lote_id,))

            lote = cursor.fetchone()

            if not lote or int(lote["produto_id"]) != produto_id:
                raise ActivityRepositoryError(
                    f"O lote selecionado não pertence ao produto {produto['nome']}."
                )

            saldo_atual = Decimal(str(lote["saldo_atual"] or 0))
            lote_codigo = lote["codigo_lote"]
        else:
            saldo_atual = _obter_saldo_produto_sem_lote(
                cursor, produto_id
            )

        if quantidade > saldo_atual:
            raise ActivityRepositoryError(
                f"Saldo insuficiente para {produto['nome']}. "
                f"Disponível: {saldo_atual} {produto['unidade'] or ''}."
            )

        novo_saldo = saldo_atual - quantidade
        motivo = (
            f"Consumo na atividade #{atividade_id}: {titulo_atividade}"
        )

        cursor.execute("""
            INSERT INTO movimentacoes_estoque (
                produto_id, lote_id, tipo, sentido_ajuste,
                quantidade, data_hora, responsavel_id, motivo,
                produto_nome, unidade, lote_codigo
            ) VALUES (
                %s, %s, 'saida', NULL, %s, NOW(), %s, %s, %s, %s, %s
            )
            RETURNING id
        """, (
            produto_id,
            lote_id,
            quantidade,
            responsavel_id,
            motivo,
            produto["nome"],
            produto["unidade"],
            lote_codigo
        ))

        movimentacao_id = cursor.fetchone()["id"]

        if controla_lote:
            cursor.execute("""
                UPDATE lotes_produto
                SET saldo_atual = %s
                WHERE id = %s
            """, (novo_saldo, lote_id))

        cursor.execute("""
            INSERT INTO atividade_insumos (
                atividade_id, produto_id, produto_nome,
                lote_id, movimentacao_id, quantidade, unidade
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            atividade_id,
            produto_id,
            produto["nome"],
            lote_id,
            movimentacao_id,
            quantidade,
            produto["unidade"]
        ))

        cursor.execute("""
            INSERT INTO logs_auditoria (
                usuario_id, data_hora, modulo, acao,
                entidade, registro_id, resultado, detalhes_resumidos
            ) VALUES (
                %s, NOW(), 'estoque', 'saida_por_atividade',
                'movimentacoes_estoque', %s, 'sucesso', %s
            )
        """, (
            responsavel_id,
            movimentacao_id,
            (
                f"Saída de {quantidade} {produto['unidade'] or ''} "
                f"de {produto['nome']} para a atividade #{atividade_id}."
            )
        ))


# ============================================================
# CADASTRO DE ATIVIDADE
# ============================================================

def criar_atividade(dados, criado_por):
    conexao = get_db()

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO atividades (
                    titulo, tipo, descricao, inicio_em,
                    responsavel_id, area_cultura_local, animal_id,
                    lote_animal, local, situacao, observacoes,
                    criado_em, atualizado_em
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, NOW(), NOW()
                )
                RETURNING id
            """, (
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
            ))

            atividade_id = cursor.fetchone()["id"]

            _registrar_insumos_atividade(
                cursor,
                atividade_id,
                dados["titulo"],
                criado_por,
                dados.get("insumos", [])
            )

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao,
                    entidade, registro_id, resultado, detalhes_resumidos
                ) VALUES (
                    %s, NOW(), 'atividades', 'cadastrar_atividade',
                    'atividades', %s, 'sucesso', %s
                )
            """, (
                criado_por,
                atividade_id,
                f"Atividade cadastrada: {dados['titulo']}."
            ))

        conexao.commit()
        return atividade_id

    except Exception as erro:
        conexao.rollback()

        if isinstance(erro, ActivityRepositoryError):
            raise

        raise ActivityRepositoryError(
            "Não foi possível cadastrar a atividade e seus insumos."
        ) from erro


# ============================================================
# EDIÇÃO DE ATIVIDADE
# ============================================================

def atualizar_atividade(atividade_id, dados, atualizado_por):
    campos_permitidos = (
        "titulo", "tipo", "descricao", "inicio_em",
        "responsavel_id", "area_cultura_local", "animal_id",
        "lote_animal", "local", "situacao", "observacoes"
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
            cursor.execute("""
                SELECT id, titulo
                FROM atividades
                WHERE id = %s
                FOR UPDATE
            """, (atividade_id,))

            atividade = cursor.fetchone()

            if not atividade:
                raise ActivityRepositoryError(
                    "Atividade não encontrada."
                )

            cursor.execute(consulta, parametros)

            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao,
                    entidade, registro_id, resultado, detalhes_resumidos
                ) VALUES (
                    %s, NOW(), 'atividades', 'editar_atividade',
                    'atividades', %s, 'sucesso', %s
                )
            """, (
                atualizado_por,
                atividade_id,
                f"Atividade atualizada: {atividade['titulo']}."
            ))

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
    consulta = """
        SELECT
            ai.id,
            ai.atividade_id,
            ai.produto_id,
            COALESCE(ai.produto_nome, p.nome) AS produto_nome,
            ai.lote_id,
            COALESCE(ai.unidade, p.unidade) AS unidade,
            ai.quantidade,
            ai.movimentacao_id,
            me.data_hora AS movimentacao_data,
            me.motivo AS movimentacao_motivo,
            COALESCE(me.lote_codigo, lp.codigo_lote) AS lote_codigo
        FROM atividade_insumos ai
        LEFT JOIN produtos p ON p.id = ai.produto_id
        LEFT JOIN lotes_produto lp ON lp.id = ai.lote_id
        LEFT JOIN movimentacoes_estoque me
            ON me.id = ai.movimentacao_id
        WHERE ai.atividade_id = %s
        ORDER BY ai.id ASC
    """

    with get_db().cursor() as cursor:
        cursor.execute(consulta, (atividade_id,))
        return cursor.fetchall()


# ============================================================
# EXCLUSÃO DE ATIVIDADE E DEVOLUÇÃO DE INSUMOS
# ============================================================

def excluir_atividade(atividade_id, insumos_consumidos, justificativa, excluido_por):
    conexao = get_db()
    etapa = "inicialização"

    try:
        with conexao.cursor() as cursor:
            etapa = "localização da atividade"
            cursor.execute("""
                SELECT id, titulo
                FROM atividades
                WHERE id = %s
                FOR UPDATE
            """, (atividade_id,))

            atividade = cursor.fetchone()

            if not atividade:
                raise ActivityRepositoryError(
                    "Atividade não encontrada."
                )

            etapa = "consulta e bloqueio dos insumos"
            cursor.execute("""
                SELECT
                    ai.*,
                    COALESCE(ai.produto_nome, p.nome) AS nome_produto,
                    COALESCE(ai.unidade, p.unidade) AS unidade,
                    lp.codigo_lote,
                    lp.saldo_atual,
                    p.controla_lote_validade
                FROM atividade_insumos ai
                JOIN produtos p ON p.id = ai.produto_id
                LEFT JOIN lotes_produto lp ON lp.id = ai.lote_id
                WHERE ai.atividade_id = %s
                FOR UPDATE OF ai, p
            """, (atividade_id,))

            insumos = cursor.fetchall()

            if not insumos_consumidos:
                etapa = "devolução dos insumos ao estoque"
                for item in insumos:
                    quantidade = Decimal(str(item["quantidade"]))
                    controla_lote = bool(item["controla_lote_validade"])

                    if controla_lote:
                        if item["lote_id"] is None:
                            raise ActivityRepositoryError(
                                "Não foi possível localizar o lote para devolver um insumo."
                            )

                        cursor.execute("""
                            UPDATE lotes_produto
                            SET saldo_atual = COALESCE(saldo_atual, 0) + %s
                            WHERE id = %s
                        """, (quantidade, item["lote_id"]))

                    cursor.execute("""
                        INSERT INTO movimentacoes_estoque (
                            produto_id, lote_id, tipo, sentido_ajuste,
                            quantidade, data_hora, responsavel_id,
                            motivo, produto_nome, unidade, lote_codigo
                        ) VALUES (
                            %s, %s, 'entrada', NULL, %s, NOW(),
                            %s, %s, %s, %s, %s
                        )
                        RETURNING id
                    """, (
                        item["produto_id"],
                        item["lote_id"],
                        quantidade,
                        excluido_por,
                        (
                            f"Devolução por exclusão da atividade "
                            f"#{atividade_id}: {atividade['titulo']}"
                        ),
                        item["nome_produto"],
                        item["unidade"],
                        item["codigo_lote"]
                    ))

                    movimento_id = cursor.fetchone()["id"]

                    cursor.execute("""
                        INSERT INTO logs_auditoria (
                            usuario_id, data_hora, modulo, acao,
                            entidade, registro_id, resultado,
                            detalhes_resumidos
                        ) VALUES (
                            %s, NOW(), 'estoque',
                            'devolucao_por_exclusao_atividade',
                            'movimentacoes_estoque', %s, 'sucesso', %s
                        )
                    """, (
                        excluido_por,
                        movimento_id,
                        (
                            f"Devolvidos {quantidade} "
                            f"{item['unidade'] or ''} de "
                            f"{item['nome_produto']} ao excluir "
                            f"atividade #{atividade_id}."
                        )
                    ))

            etapa = "remoção dos vínculos dos insumos"
            cursor.execute("""
                DELETE FROM atividade_insumos
                WHERE atividade_id = %s
            """, (atividade_id,))

            etapa = "exclusão da atividade"
            cursor.execute("""
                DELETE FROM atividades
                WHERE id = %s
            """, (atividade_id,))

            etapa = "registro da auditoria da exclusão"
            cursor.execute("""
                INSERT INTO logs_auditoria (
                    usuario_id, data_hora, modulo, acao,
                    entidade, registro_id, resultado, detalhes_resumidos
                ) VALUES (
                    %s, NOW(), 'atividades', 'excluir_atividade',
                    'atividades', %s, 'sucesso', %s
                )
            """, (
                excluido_por,
                atividade_id,
                (
                    f"Atividade #{atividade_id} excluída; "
                    f"insumos {'consumidos' if insumos_consumidos else 'devolvidos'}. "
                    f"Justificativa: {justificativa}"
                )
            ))

        conexao.commit()
        return True

    except Exception as erro:
        conexao.rollback()
        logger.exception(
            "Falha ao excluir atividade %s durante '%s'.",
            atividade_id,
            etapa
        )

        if isinstance(erro, ActivityRepositoryError):
            raise

        raise ActivityRepositoryError(
            "Não foi possível excluir a atividade e processar seus insumos."
        ) from erro
