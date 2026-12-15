# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


def listar_logs(
    data_inicio=None,
    data_fim=None,
    usuario=None,
    modulo=None,
    acao=None,
    limite=200
):
    """Lista os registros de auditoria com filtros."""

    consulta = """
        SELECT
            l.id,
            l.data_hora,
            l.usuario_id,
            COALESCE(u.nome, 'Usuário não identificado') AS usuario_nome,
            l.modulo,
            l.acao,
            l.entidade,
            l.registro_id,
            l.resultado,
            l.detalhes_resumidos
        FROM logs_auditoria l
        LEFT JOIN usuarios u ON u.id = l.usuario_id
        WHERE (%s IS NULL OR l.data_hora::date >= %s)
          AND (%s IS NULL OR l.data_hora::date <= %s)
          AND (%s IS NULL OR l.usuario_id = %s)
          AND (%s IS NULL OR l.modulo = %s)
          AND (%s IS NULL OR l.acao = %s)
        ORDER BY l.data_hora DESC, l.id DESC
        LIMIT %s
    """

    parametros = (
        data_inicio, data_inicio,
        data_fim, data_fim,
        usuario, usuario,
        modulo, modulo,
        acao, acao,
        limite
    )

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, parametros)
        return cursor.fetchall()

def listar_opcoes_filtros():
    """Retorna módulos e ações já registrados na auditoria."""

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute("""
            SELECT DISTINCT modulo
            FROM logs_auditoria
            WHERE modulo IS NOT NULL
              AND modulo <> ''
            ORDER BY modulo
        """)
        modulos = [registro["modulo"] for registro in cursor.fetchall()]

        cursor.execute("""
            SELECT DISTINCT acao
            FROM logs_auditoria
            WHERE acao IS NOT NULL
              AND acao <> ''
            ORDER BY acao
        """)
        acoes = [registro["acao"] for registro in cursor.fetchall()]

    return {
        "modulos": modulos,
        "acoes": acoes
    }