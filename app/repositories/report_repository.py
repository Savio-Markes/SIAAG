from app.extensions import get_db


def listar_historico_acessos(limite=500):
    """Consulta os registros de auditoria."""

    limite = max(1, min(int(limite), 500))

    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT
                l.id,
                l.usuario_id,
                COALESCE(u.nome, 'Usuário indisponível')
                    AS nome_usuario,
                l.data_hora,
                l.modulo,
                l.acao,
                l.entidade,
                l.registro_id,
                l.resultado,
                l.detalhes_resumidos
            FROM logs_auditoria l
            LEFT JOIN usuarios u
                ON u.id = l.usuario_id
            ORDER BY
                l.data_hora DESC,
                l.id DESC
            LIMIT %s
        """, (limite,))

        return cursor.fetchall()