from decimal import Decimal, InvalidOperation

from app.research import service as research_service

from app.repositories import (
    activity_repository,
    inventory_repository,
    report_repository
)


class ReportServiceError(Exception):
    pass


def listar_atividades():
    try:
        return activity_repository.listar_atividades(
            limite=500
        )

    except Exception as erro:
        raise ReportServiceError(
            "Não foi possível consultar as atividades."
        ) from erro


def obter_relatorio_estoque():

    try:
        produtos = inventory_repository.listar_produtos(
            limite=500,
            deslocamento=0
        )

        ativos = [
            produto for produto in produtos
            if produto["ativo"]
        ]

        produtos_baixo = 0
        produtos_zerados = 0

        for produto in ativos:

            saldo = Decimal(
                str(produto["quantidade_atual"] or 0)
            )

            minimo = Decimal(
                str(produto["estoque_minimo"] or 0)
            )

            if saldo <= minimo:
                produtos_baixo += 1

            if saldo <= 0:
                produtos_zerados += 1

        return {
            "produtos": produtos,
            "produtos_baixo": produtos_baixo,
            "produtos_zerados": produtos_zerados
        }

    except (InvalidOperation, TypeError, ValueError) as erro:
        raise ReportServiceError(
            "Erro ao calcular os indicadores do estoque."
        ) from erro

    except Exception as erro:
        raise ReportServiceError(
            "Não foi possível consultar o estoque."
        ) from erro


def listar_historico_acessos():

    try:
        return report_repository.listar_historico_acessos()

    except Exception as erro:
        raise ReportServiceError(
            "Não foi possível consultar o histórico de acessos."
        ) from erro

def _listar_relatorio(nome, consulta):
    try:
        return consulta(limite=500)
    except Exception as erro:
        raise ReportServiceError(
            f"Não foi possível consultar o relatório de {nome}."
        ) from erro


def listar_animais():
    return _listar_relatorio("animais", report_repository.listar_animais)


def listar_atendimentos_veterinarios():
    return _listar_relatorio(
        "saúde animal",
        report_repository.listar_atendimentos_veterinarios
    )


def listar_aulas_praticas(professor_id=None):
    try:
        return report_repository.listar_aulas_praticas(
            limite=500,
            professor_id=professor_id
        )
    except Exception as erro:
        raise ReportServiceError(
            "Não foi possível consultar o relatório de aulas práticas."
        ) from erro


def listar_pesquisas(usuario_id, filtros=None):
    try:
        return research_service.listar_pesquisas(
            usuario_id,
            filtros or {}
        )
    except research_service.ResearchServiceError as erro:
        raise ReportServiceError(
            "Não foi possível consultar os projetos de pesquisa autorizados."
        ) from erro


def listar_patrimonios():
    return _listar_relatorio(
        "patrimônio",
        report_repository.listar_patrimonios
    )
