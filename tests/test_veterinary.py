from unittest.mock import Mock

import pytest

from app.veterinary import service
from app import create_app
from flask import render_template


def _valid_form():
    return {
        "animal_id": "12",
        "responsavel_id": "4",
        "data_hora": "2026-12-04T10:15",
        "motivo": "Exame de rotina",
        "avaliacao": "Sem alterações",
        "procedimento": "Exame clínico",
        "tratamento_informado": "",
        "recomendacao": "Acompanhar",
        "data_retorno": "2027-01-04",
        "observacoes": "",
    }


def test_veterinary_create_validates_associations_and_persists(monkeypatch):
    monkeypatch.setattr(service.repository, "animal_ativo", Mock(return_value=True))
    monkeypatch.setattr(service.repository, "usuario_ativo", Mock(return_value=True))
    create = Mock(return_value=31)
    monkeypatch.setattr(service.repository, "criar_atendimento", create)

    assert service.salvar_atendimento(_valid_form(), 2) == 31
    payload = create.call_args.args[0]
    assert payload["animal_id"] == 12
    assert payload["data_hora"] == "2026-12-04 10:15:00"
    assert payload["procedimento"] == "Exame clínico"


def test_veterinary_rejects_inactive_animal(monkeypatch):
    monkeypatch.setattr(service.repository, "animal_ativo", Mock(return_value=False))
    monkeypatch.setattr(service.repository, "usuario_ativo", Mock(return_value=True))
    with pytest.raises(service.VeterinaryServiceError, match="animal"):
        service.salvar_atendimento(_valid_form(), 2)


def test_veterinary_requires_valid_timestamp():
    form = _valid_form()
    form["data_hora"] = "not-a-date"
    with pytest.raises(service.VeterinaryServiceError, match="data e hora"):
        service.salvar_atendimento(form, 2)


def test_module_routes_and_templates_are_registered_and_render():
    app = create_app()
    paths = {rule.rule for rule in app.url_map.iter_rules()}
    assert "/veterinaria/" in paths
    assert "/veterinaria/ocorrencias/nova" in paths
    assert "/atividades/<int:id>/excluir" in paths
    with app.test_request_context("/veterinaria/"):
        assert "Novo atendimento" in render_template("veterinary/form.html", atendimento=None, animais=[], responsaveis=[])
        assert "Ocorrência" in render_template("veterinary/occurrence_form.html", ocorrencia=None, animais=[], responsaveis=[])
        assert "Atividades" in render_template("activities/list.html", atividades=[])
