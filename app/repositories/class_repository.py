
# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


class ClassRepositoryError(Exception):
    """Erro relacionado ao acesso aos dados das aulas práticas."""
    pass


# ============================================================
# TRATAMENTO DE ERROS
# ============================================================

def _tratar_erro(erro):
    """Converte erros do banco em erros do repositório."""

    if isinstance(erro, ClassRepositoryError):
        raise erro

    raise ClassRepositoryError(
        "Não foi possível acessar os dados das aulas práticas."
    ) from erro


def _reverter_transacao(conexao):
    """Tenta reverter a transação sem ocultar o erro original."""

    if conexao is not None:
        try:
            conexao.rollback()
        except Exception:
            pass


# ============================================================
# PROFESSORES
# ============================================================

def listar_professores():
    """Lista usuários ativos disponíveis como professores."""

    try:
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

    except Exception as erro:
        _tratar_erro(erro)


# ============================================================
# LISTAGEM DE AULAS
# ============================================================

def listar_aulas(filtros=None, professor_id=None):
    """
    Lista aulas práticas.

    Quando professor_id é informado, a consulta fica
    restrita às aulas sob responsabilidade desse professor.
    """

    filtros = filtros or {}

    condicoes = ["1 = 1"]
    parametros = []

    busca = filtros.get("busca")

    if busca:
        termo = f"%{busca}%"

        condicoes.append(
            """
            (
                a.titulo LIKE %s
                OR a.disciplina LIKE %s
                OR a.turma LIKE %s
                OR u.nome LIKE %s
            )
            """
        )

        parametros.extend([termo, termo, termo, termo])

    data_inicio = filtros.get("data_inicio")

    if data_inicio:
        condicoes.append("a.data_aula >= %s")
        parametros.append(data_inicio)

    data_fim = filtros.get("data_fim")

    if data_fim:
        condicoes.append("a.data_aula <= %s")
        parametros.append(data_fim)

    turma = filtros.get("turma")

    if turma:
        condicoes.append("a.turma = %s")
        parametros.append(turma)

    filtro_professor = filtros.get("professor_id")

    if filtro_professor:
        condicoes.append("a.professor_id = %s")
        parametros.append(filtro_professor)

    if professor_id is not None:
        condicoes.append("a.professor_id = %s")
        parametros.append(professor_id)

    situacao = filtros.get("situacao")

    if situacao:
        condicoes.append("a.situacao = %s")
        parametros.append(situacao)

    consulta = f"""
        SELECT
            a.id,
            a.titulo,
            a.professor_id,
            u.nome AS professor_nome,
            a.disciplina,
            a.turma,
            a.data_aula,
            a.hora_inicio,
            a.hora_fim,
            a.conteudo_objetivo,
            a.local,
            a.situacao,
            a.observacoes,
            a.criado_em,
            a.atualizado_em
        FROM aulas_praticas a
        LEFT JOIN usuarios u
            ON u.id = a.professor_id
        WHERE {" AND ".join(condicoes)}
        ORDER BY
            a.data_aula DESC,
            a.hora_inicio DESC,
            a.id DESC
    """

    try:
        conexao = get_db()

        with conexao.cursor() as cursor:
            cursor.execute(consulta, parametros)
            return cursor.fetchall()

    except Exception as erro:
        _tratar_erro(erro)


# ============================================================
# CONSULTA INDIVIDUAL
# ============================================================

def buscar_aula_por_id(aula_id, professor_id=None):
    """
    Busca uma aula pelo identificador.

    Quando professor_id é informado, restringe a consulta
    às aulas daquele professor.
    """

    consulta = """
        SELECT
            a.id,
            a.titulo,
            a.professor_id,
            u.nome AS professor_nome,
            a.disciplina,
            a.turma,
            a.data_aula,
            a.hora_inicio,
            a.hora_fim,
            a.conteudo_objetivo,
            a.local,
            a.situacao,
            a.observacoes,
            a.criado_em,
            a.atualizado_em
        FROM aulas_praticas a
        LEFT JOIN usuarios u
            ON u.id = a.professor_id
        WHERE a.id = %s
    """

    parametros = [aula_id]

    if professor_id is not None:
        consulta += " AND a.professor_id = %s"
        parametros.append(professor_id)

    consulta += " LIMIT 1"

    try:
        conexao = get_db()

        with conexao.cursor() as cursor:
            cursor.execute(consulta, parametros)
            return cursor.fetchone()

    except Exception as erro:
        _tratar_erro(erro)


# ============================================================
# CADASTRO
# ============================================================

def criar_aula(dados, criado_por):
    """
    Cadastra uma aula prática e registra a operação na auditoria.
    """

    conexao = None

    try:
        conexao = get_db()

        with conexao.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO aulas_praticas (
                    titulo,
                    professor_id,
                    disciplina,
                    turma,
                    data_aula,
                    hora_inicio,
                    hora_fim,
                    conteudo_objetivo,
                    local,
                    situacao,
                    observacoes,
                    criado_em,
                    atualizado_em
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    NOW(), NOW()
                )
                RETURNING id
                """,
                (
                    dados["titulo"],
                    dados["professor_id"],
                    dados["disciplina"],
                    dados["turma"],
                    dados["data_aula"],
                    dados["hora_inicio"],
                    dados["hora_fim"],
                    dados.get("conteudo_objetivo"),
                    dados.get("local"),
                    dados.get("situacao"),
                    dados.get("observacoes")
                )
            )

            aula_id = cursor.fetchone()["id"]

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
                    'aulas_praticas',
                    'cadastrar_aula',
                    'aulas_praticas',
                    %s,
                    'sucesso',
                    %s
                )
                """,
                (
                    criado_por,
                    aula_id,
                    f"Aula prática cadastrada: {dados['titulo']}."
                )
            )

        conexao.commit()
        return aula_id

    except Exception as erro:
        _reverter_transacao(conexao)
        _tratar_erro(erro)


# ============================================================
# EDIÇÃO
# ============================================================

def atualizar_aula(
    aula_id,
    dados,
    atualizado_por,
    professor_id=None
):
    """
    Atualiza uma aula e registra a alteração na auditoria.

    Quando professor_id é informado, somente permite atualizar
    uma aula sob responsabilidade desse professor.
    """

    conexao = None

    try:
        conexao = get_db()

        with conexao.cursor() as cursor:

            # Bloqueia o registro e verifica sua responsabilidade.
            consulta = """
                SELECT id
                FROM aulas_praticas
                WHERE id = %s
            """

            parametros = [aula_id]

            if professor_id is not None:
                consulta += " AND professor_id = %s"
                parametros.append(professor_id)

            consulta += " FOR UPDATE"

            cursor.execute(consulta, parametros)

            aula = cursor.fetchone()

            if not aula:
                raise ClassRepositoryError(
                    "Aula prática não encontrada ou sem autorização para edição."
                )

            # Atualização com restrição adicional no próprio SQL.
            consulta_update = """
                UPDATE aulas_praticas
                SET
                    titulo = %s,
                    professor_id = %s,
                    disciplina = %s,
                    turma = %s,
                    data_aula = %s,
                    hora_inicio = %s,
                    hora_fim = %s,
                    conteudo_objetivo = %s,
                    local = %s,
                    situacao = %s,
                    observacoes = %s,
                    atualizado_em = NOW()
                WHERE id = %s
            """

            parametros_update = [
                dados["titulo"],
                dados["professor_id"],
                dados["disciplina"],
                dados["turma"],
                dados["data_aula"],
                dados["hora_inicio"],
                dados["hora_fim"],
                dados.get("conteudo_objetivo"),
                dados.get("local"),
                dados.get("situacao"),
                dados.get("observacoes"),
                aula_id
            ]

            if professor_id is not None:
                consulta_update += " AND professor_id = %s"
                parametros_update.append(professor_id)

            cursor.execute(
                consulta_update,
                parametros_update
            )

            if cursor.rowcount != 1:
                raise ClassRepositoryError(
                    "A aula não foi atualizada. Verifique a responsabilidade pelo registro."
                )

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
                    'aulas_praticas',
                    'editar_aula',
                    'aulas_praticas',
                    %s,
                    'sucesso',
                    %s
                )
                """,
                (
                    atualizado_por,
                    aula_id,
                    f"Aula prática atualizada: {dados['titulo']}."
                )
            )

        conexao.commit()
        return True

    except Exception as erro:
        _reverter_transacao(conexao)
        _tratar_erro(erro)

# ============================================================
# EXCLUSÃO
# ============================================================

def excluir_aula(aula_id, excluido_por, professor_id=None):
    """
    Exclui uma aula somente quando não houver recursos ou
    participantes vinculados. Registra a operação na auditoria.
    """

    conexao = None

    try:
        conexao = get_db()

        with conexao.cursor() as cursor:
            consulta = """
                SELECT id, titulo
                FROM aulas_praticas
                WHERE id = %s
            """
            parametros = [aula_id]

            if professor_id is not None:
                consulta += " AND professor_id = %s"
                parametros.append(professor_id)

            consulta += " FOR UPDATE"
            cursor.execute(consulta, parametros)
            aula = cursor.fetchone()

            if not aula:
                raise ClassRepositoryError(
                    "Aula prática não encontrada ou sem autorização para exclusão."
                )

            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM recursos_aula WHERE aula_id = %s) AS recursos,
                    (SELECT COUNT(*) FROM participantes_aula WHERE aula_id = %s) AS participantes
                """,
                (aula_id, aula_id)
            )
            vinculacoes = cursor.fetchone()

            if vinculacoes["recursos"] or vinculacoes["participantes"]:
                raise ClassRepositoryError(
                    "Esta aula possui recursos ou participantes vinculados. "
                    "Remova ou transfira esses vínculos antes de excluí-la."
                )

            cursor.execute(
                "DELETE FROM aulas_praticas WHERE id = %s",
                (aula_id,)
            )

            if cursor.rowcount != 1:
                raise ClassRepositoryError(
                    "A aula prática não foi excluída."
                )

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
                    %s, NOW(), 'aulas_praticas', 'excluir_aula',
                    'aulas_praticas', %s, 'sucesso', %s
                )
                """,
                (
                    excluido_por,
                    aula_id,
                    f"Aula prática excluída: {aula['titulo']}."
                )
            )

        conexao.commit()
        return True

    except Exception as erro:
        _reverter_transacao(conexao)
        _tratar_erro(erro)
