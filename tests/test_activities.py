from unittest.mock import Mock

import pytest

from app.activities import service


def test_activity_datetime_accepts_html_date_and_time():
    assert service._validar_data_hora("2026-12-04T09:30") == "2026-12-04 09:30:00"


def test_activity_datetime_rejects_partial_or_invalid_value():
    with pytest.raises(service.ActivityServiceError):
        service._validar_data_hora("2026-12-04T")


def test_activity_delete_passes_consumption_decision(monkeypatch):
    delete = Mock(return_value=True)
    monkeypatch.setattr(service.activity_repository, "excluir_atividade", delete)
    assert service.excluir_atividade(17, False, "Insumos não utilizados; devolver ao estoque.", 3) is True
    delete.assert_called_once_with(17, False, "Insumos não utilizados; devolver ao estoque.", 3)


def test_activity_delete_requires_explicit_boolean():
    with pytest.raises(service.ActivityServiceError):
        service.excluir_atividade(17, "nao", "Teste de justificativa", 3)
