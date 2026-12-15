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
        usuario_id = int(usuario) if usuario else None

        if usuario_id is not None and usuario_id <= 0:
            raise ValueError

    except (ValueError, TypeError):
        raise AuditServiceError("Selecione um usuário válido.")

    try:
        return audit_repository.listar_logs(
            data_inicio=inicio,
            data_fim=fim,
            usuario=usuario_id,
            modulo=modulo.strip() or None if modulo else None,
            acao=acao.strip() or None if acao else None,
            limite=200
        )

    except Exception as erro:
        raise AuditServiceError(
            "Não foi possível consultar os registros de auditoria."
        ) from erro