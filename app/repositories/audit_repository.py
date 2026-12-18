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

def registrar_evento(usuario_id, modulo, acao, entidade=None,
                     registro_id=None, resultado="sucesso", detalhes=None):
    """Registra um evento de auditoria sem armazenar credenciais ou dados sensíveis."""
    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO logs_auditoria
                    (usuario_id, data_hora, modulo, acao, entidade,
                     registro_id, resultado, detalhes_resumidos)
                VALUES (%s, NOW(), %s, %s, %s, %s, %s, %s)
            """, (usuario_id, modulo, acao, entidade, registro_id,
                  resultado, str(detalhes or "")[:500] or None))
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
