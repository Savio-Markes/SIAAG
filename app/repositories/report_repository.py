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
            SELECT id, identificacao, nome, especie, raca, sexo,
                   situacao, ativo, localizacao, nascimento, data_entrada
            FROM animais
            ORDER BY identificacao ASC, id ASC
            LIMIT %s
        """, (limite,))
        return cursor.fetchall()


def listar_atendimentos_veterinarios(limite=500):
    limite = max(1, min(int(limite), 500))
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT v.id, v.data_hora, a.identificacao,
                   a.nome AS animal_nome, v.motivo, v.procedimento,
                   u.nome AS responsavel_nome, v.data_retorno
            FROM atendimentos_veterinarios v
            INNER JOIN animais a ON a.id = v.animal_id
            LEFT JOIN usuarios u ON u.id = v.responsavel_id
            ORDER BY v.data_hora DESC NULLS LAST, v.id DESC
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


def listar_projetos_pesquisa(limite=500):
    limite = max(1, min(int(limite), 500))
    with get_db().cursor() as cursor:
        cursor.execute("""
            SELECT p.id, p.titulo, p.area_tema,
                   u.nome AS responsavel_nome, p.inicio_em,
                   p.fim_em, p.situacao, p.andamento,
                   (SELECT COUNT(*)
                    FROM participantes_projeto pp
                    WHERE pp.projeto_id = p.id) AS total_participantes
            FROM projetos_pesquisa p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            ORDER BY p.inicio_em DESC NULLS LAST, p.id DESC
            LIMIT %s
        """, (limite,))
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
