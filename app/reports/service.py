
# Desenvolvido por: Fábio Barbosa

from datetime import date

from app.repositories import report_repository


class ReportServiceError(Exception):
    """Erros relacionados à geração de relatórios."""
    pass


def listar_tipos_relatorios():
    return report_repository.listar_tipos_relatorios()


def gerar_relatorio(tipo, data_inicio=None, data_fim=None):
    """Valida filtros e gera o relatório solicitado."""

    tipos_validos = {
        item["codigo"]
        for item in listar_tipos_relatorios()
    }

    if tipo not in tipos_validos:
        raise ReportServiceError(
            "Selecione um tipo de relatório válido."
        )

    try:
        inicio = (
            date.fromisoformat(data_inicio)
            if data_inicio else None
        )

        fim = (
            date.fromisoformat(data_fim)
            if data_fim else None
        )

    except (ValueError, TypeError):
        raise ReportServiceError(
            "Informe um período válido."
        )

    if inicio and fim and inicio > fim:
        raise ReportServiceError(
            "A data inicial não pode ser posterior à data final."
        )

    try:
        return report_repository.gerar_relatorio(
            tipo,
            inicio,
            fim
        )

    except ValueError as erro:
        raise ReportServiceError(str(erro)) from erro

    except Exception as erro:
        raise ReportServiceError(
            "Não foi possível gerar o relatório. Tente novamente."
        ) from erro
