
# Desenvolvido por: Fábio Barbosa

from app.extensions import get_db


RELATORIOS = {
    "animais": {
        "titulo": "Relatório de animais",
        "data": "a.criado_em",
        "consulta": """
            SELECT
                a.id,
                a.identificacao,
                a.nome,
                a.especie,
                a.raca,
                a.sexo,
                a.situacao,
                a.localizacao,
                a.ativo,
                a.criado_em
            FROM animais a
            WHERE (%s IS NULL OR a.criado_em::date >= %s)
              AND (%s IS NULL OR a.criado_em::date <= %s)
            ORDER BY a.criado_em DESC, a.id DESC
        """
    },

    "estoque": {
        "titulo": "Relatório de movimentações do estoque",
        "data": "m.data_hora",
        "consulta": """
            SELECT
                m.id,
                m.produto_id,
                COALESCE(m.produto_nome, p.nome) AS produto,
                m.tipo,
                m.sentido_ajuste,
                m.quantidade,
                m.unidade,
                m.data_hora,
                m.motivo,
                u.nome AS responsavel
            FROM movimentacoes_estoque m
            LEFT JOIN produtos p ON p.id = m.produto_id
            LEFT JOIN usuarios u ON u.id = m.responsavel_id
            WHERE (%s IS NULL OR m.data_hora::date >= %s)
              AND (%s IS NULL OR m.data_hora::date <= %s)
            ORDER BY m.data_hora DESC, m.id DESC
        """
    },

    "atividades": {
        "titulo": "Relatório de atividades",
        "data": "a.inicio_em",
        "consulta": """
            SELECT
                a.id,
                a.titulo,
                a.tipo,
                a.descricao,
                a.inicio_em,
                a.area_cultura_local,
                a.local,
                a.situacao,
                u.nome AS responsavel,
                an.identificacao AS animal_identificacao
            FROM atividades a
            LEFT JOIN usuarios u ON u.id = a.responsavel_id
            LEFT JOIN animais an ON an.id = a.animal_id
            WHERE (%s IS NULL OR a.inicio_em::date >= %s)
              AND (%s IS NULL OR a.inicio_em::date <= %s)
            ORDER BY a.inicio_em DESC, a.id DESC
        """
    },

    "patrimonio": {
        "titulo": "Relatório de patrimônio",
        "data": "p.criado_em",
        "consulta": """
            SELECT
                p.id,
                p.codigo_tombamento,
                p.nome,
                p.categoria,
                p.localizacao,
                p.data_aquisicao,
                p.estado_conservacao,
                p.situacao,
                u.nome AS responsavel,
                p.criado_em
            FROM patrimonios p
            LEFT JOIN usuarios u ON u.id = p.responsavel_id
            WHERE (%s IS NULL OR p.criado_em::date >= %s)
              AND (%s IS NULL OR p.criado_em::date <= %s)
            ORDER BY p.nome ASC
        """
    },

    "veterinaria": {
        "titulo": "Relatório de atendimentos veterinários",
        "data": "v.data_hora",
        "consulta": """
            SELECT
                v.id,
                v.animal_id,
                a.identificacao AS animal_identificacao,
                a.nome AS animal,
                v.data_hora,
                v.motivo,
                v.avaliacao,
                v.procedimento,
                v.tratamento_informado,
                v.data_retorno,
                u.nome AS responsavel
            FROM atendimentos_veterinarios v
            INNER JOIN animais a ON a.id = v.animal_id
            LEFT JOIN usuarios u ON u.id = v.responsavel_id
            WHERE (%s IS NULL OR v.data_hora::date >= %s)
              AND (%s IS NULL OR v.data_hora::date <= %s)
            ORDER BY v.data_hora DESC, v.id DESC
        """
    }
}


def listar_tipos_relatorios():
    """Retorna os tipos de relatórios disponíveis."""

    return [
        {
            "codigo": codigo,
            "titulo": configuracao["titulo"]
        }
        for codigo, configuracao in RELATORIOS.items()
    ]


def gerar_relatorio(tipo, data_inicio=None, data_fim=None):
    """Executa a consulta do relatório selecionado."""

    configuracao = RELATORIOS.get(tipo)

    if not configuracao:
        raise ValueError("Tipo de relatório inválido.")

    consulta = configuracao["consulta"]

    parametros = (
        data_inicio,
        data_inicio,
        data_fim,
        data_fim
    )

    conexao = get_db()

    with conexao.cursor() as cursor:
        cursor.execute(consulta, parametros)
        registros = cursor.fetchall()

    return {
        "tipo": tipo,
        "titulo": configuracao["titulo"],
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "total": len(registros),
        "registros": registros
    }
