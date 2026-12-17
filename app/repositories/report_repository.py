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

def listar_animais(limite=500):
    limite = max(1, min(int(limite), 500))
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT a.id, a.identificacao, a.nome, a.especie, a.raca, a.sexo,
                   a.situacao, a.ativo, a.localizacao, a.nascimento, a.data_entrada,
                   (SELECT pa.peso_kg FROM pesagens_animal pa
                    WHERE pa.animal_id = a.id
                    ORDER BY pa.data_pesagem DESC NULLS LAST, pa.id DESC
                    LIMIT 1) AS ultimo_peso_kg,
                   (SELECT pa.data_pesagem FROM pesagens_animal pa
                    WHERE pa.animal_id = a.id
                    ORDER BY pa.data_pesagem DESC NULLS LAST, pa.id DESC
                    LIMIT 1) AS data_ultima_pesagem
            FROM animais a
            ORDER BY identificacao ASC, id ASC
            LIMIT %s
        """, (limite,))
        return cursor.fetchall()


def listar_atendimentos_veterinarios(limite=500):
    limite = max(1, min(int(limite), 500))
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT h.id, h.data_hora, h.identificacao, h.animal_nome,
                   h.motivo, h.procedimento, h.responsavel_nome,
                   h.data_retorno, h.tipo_registro
            FROM (
                SELECT v.id, v.data_hora, a.identificacao,
                       a.nome AS animal_nome, v.motivo, v.procedimento,
                       u.nome AS responsavel_nome, v.data_retorno,
                       'Atendimento veterinário' AS tipo_registro
                FROM atendimentos_veterinarios v
                INNER JOIN animais a ON a.id = v.animal_id
                LEFT JOIN usuarios u ON u.id = v.responsavel_id
                UNION ALL
                SELECT o.id, o.data_hora, a.identificacao,
                       a.nome AS animal_nome, o.tipo AS motivo,
                       o.descricao AS procedimento, u.nome AS responsavel_nome,
                       o.proximo_acompanhamento AS data_retorno,
                       'Ocorrência animal' AS tipo_registro
                FROM ocorrencias_animais o
                INNER JOIN animais a ON a.id = o.animal_id
                LEFT JOIN usuarios u ON u.id = o.responsavel_id
            ) h
            ORDER BY h.data_hora DESC NULLS LAST, h.id DESC
            LIMIT %s
        """, (limite,))
        return cursor.fetchall()


def listar_aulas_praticas(limite=500, professor_id=None):
    limite = max(1, min(int(limite), 500))
    condicao = "WHERE a.professor_id = %s" if professor_id is not None else ""
    parametros = (professor_id, limite) if professor_id is not None else (limite,)
    with get_db().cursor() as cursor:
        cursor.execute(f"""
            SELECT a.id, a.titulo, a.disciplina, a.turma,
                   a.data_aula, a.hora_inicio, a.hora_fim,
                   u.nome AS professor_nome, a.local, a.situacao
            FROM aulas_praticas a
            LEFT JOIN usuarios u ON u.id = a.professor_id
            {condicao}
            ORDER BY a.data_aula DESC NULLS LAST, a.id DESC
            LIMIT %s
        """, parametros)
        return cursor.fetchall()


def listar_patrimonios(limite=500):
    limite = max(1, min(int(limite), 500))
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT p.id, p.codigo_tombamento, p.nome, p.categoria,
                   p.localizacao, p.estado_conservacao, p.situacao,
                   u.nome AS responsavel_nome,
                   (SELECT COUNT(*)
                    FROM manutencoes_patrimonio m
                    WHERE m.patrimonio_id = p.id) AS total_manutencoes
            FROM patrimonios p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            ORDER BY p.nome ASC, p.id ASC
            LIMIT %s
        """, (limite,))
        return cursor.fetchall()
