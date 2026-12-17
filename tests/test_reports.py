from app import create_app, permissions
from app.reports import routes as reports_routes


def cliente_autorizado(monkeypatch):
    app = create_app()
    app.config["TESTING"] = True
    monkeypatch.setattr(
        permissions,
        "verificar_permissao_usuario",
        lambda usuario_id, codigo: True
    )
    cliente = app.test_client()
    with cliente.session_transaction() as sessao:
        sessao["usuario_id"] = 1
        sessao["usuario_nome"] = "Coordenador"
        sessao["funcao_referencia"] = "Coordenador Principal"
    return cliente


def test_relatorio_animais_exibe_pesagem_mais_recente(monkeypatch):
    monkeypatch.setattr(
        reports_routes.service,
        "listar_animais",
        lambda: [{
            "identificacao": "BOV-01", "nome": "Animal de teste",
            "especie": "Bovino", "raca": "Nelore", "situacao": "Ativo",
            "localizacao": "Pasto 1", "nascimento": None,
            "ultimo_peso_kg": 245, "data_ultima_pesagem": None,
            "ativo": True,
        }]
    )
    resposta = cliente_autorizado(monkeypatch).get("/relatorios/animais")
    assert resposta.status_code == 200
    assert b"Animal de teste" in resposta.data
    assert b"245" in resposta.data


def test_relatorio_veterinario_exibe_ocorrencias(monkeypatch):
    monkeypatch.setattr(
        reports_routes.service,
        "listar_atendimentos_veterinarios",
        lambda: [{
            "data_hora": None, "tipo_registro": "Ocorrência animal",
            "identificacao": "BOV-02", "animal_nome": "Animal acompanhado",
            "motivo": "Observação", "procedimento": "Acompanhamento",
            "responsavel_nome": "Responsável", "data_retorno": None,
        }]
    )
    resposta = cliente_autorizado(monkeypatch).get("/relatorios/veterinaria")
    assert resposta.status_code == 200
    assert b"Ocorr" in resposta.data
    assert b"Animal acompanhado" in resposta.data


def test_relatorio_de_pesquisa_preserva_escopo_do_usuario(monkeypatch):
    chamadas = {}
    def listar(usuario_id, filtros):
        chamadas["usuario_id"] = usuario_id
        chamadas["filtros"] = filtros
        return []
    monkeypatch.setattr(reports_routes.service, "listar_pesquisas", listar)
    resposta = cliente_autorizado(monkeypatch).get("/relatorios/pesquisa")
    assert resposta.status_code == 200
    assert chamadas["usuario_id"] == 1
