# Desenvolvido por: Fábio Barbosa

from datetime import date

from app.repositories import audit_repository


class AuditServiceError(Exception):
    """Erros relacionados à consulta de auditoria."""
    pass


def listar_logs(
    data_inicio=None,
    data_fim=None,
    usuario=None,
    modulo=None,
    acao=None
):
    """Valida os filtros e consulta os registros de auditoria."""

    try:
        inicio = date.fromisoformat(data_inicio) if data_inicio else None
        fim = date.fromisoformat(data_fim) if data_fim else None

    except (ValueError, TypeError):
        raise AuditServiceError("Informe um período válido.")

    if inicio and fim and inicio > fim:
        raise AuditServiceError(
            "A data inicial não pode ser posterior à data final."
        )

    try:
        return audit_repository.listar_logs(
            data_inicio=inicio,
            data_fim=fim,
            usuario=usuario or None,
            modulo=modulo or None,
            acao=acao or None,
            limite=200
        )

    except Exception as erro:
        raise AuditServiceError(
            "Não foi possível consultar os registros de auditoria."
        ) from erro