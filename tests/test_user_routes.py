
# Desenvolvido por: Fábio Barbosa

from app import create_app
from app import permissions
from app.users import routes as users_routes


def preparar_cliente(monkeypatch, autorizado=True):
    """Prepara o cliente com usuário autenticado."""

    app = create_app()
    app.config["TESTING"] = True

    monkeypatch.setattr(
        permissions,
        "verificar_permissao_usuario",
        lambda usuario_id, codigo: autorizado
    )

    cliente = app.test_client()

    with cliente.session_transaction() as sessao:
        sessao["usuario_id"] = 1
        sessao["usuario_nome"] = "Coordenador"

    return cliente


def test_consultar_permissoes_usuario(monkeypatch):
    monkeypatch.setattr(
        users_routes,
        "listar_permissoes_usuario",
        lambda usuario_id: ["animais.visualizar"]
    )
    monkeypatch.setattr(
        users_routes.user_repository,
        "buscar_por_id",
        lambda usuario_id: {"id": usuario_id}
    )

    cliente = preparar_cliente(monkeypatch)
    resposta = cliente.get("/usuarios/2/permissoes")

    assert resposta.status_code == 200
    assert resposta.json["permissoes"] == ["animais.visualizar"]


def test_conceder_permissao(monkeypatch):
    monkeypatch.setattr(
        users_routes,
        "conceder_permissao_usuario",
        lambda usuario_id, codigo, concedido_por: True
    )
    monkeypatch.setattr(
        users_routes.user_repository,
        "buscar_por_id",
        lambda usuario_id: {"id": usuario_id}
    )

    cliente = preparar_cliente(monkeypatch)

    resposta = cliente.post(
        "/usuarios/2/permissoes",
        json={"codigo": "animais.visualizar"}
    )

    assert resposta.status_code == 201


def test_revogar_permissao(monkeypatch):
    monkeypatch.setattr(
        users_routes,
        "revogar_permissao_usuario",
        lambda usuario_id, codigo, revogado_por: True
    )
    monkeypatch.setattr(
        users_routes.user_repository,
        "buscar_por_id",
        lambda usuario_id: {"id": usuario_id}
    )

    cliente = preparar_cliente(monkeypatch)

    resposta = cliente.delete(
        "/usuarios/2/permissoes/animais.visualizar"
    )

    assert resposta.status_code == 200


def test_bloquear_usuario_sem_permissao(monkeypatch):
    cliente = preparar_cliente(monkeypatch, autorizado=False)

    resposta = cliente.get("/usuarios/2/permissoes")

    assert resposta.status_code == 403


def test_concessao_sem_codigo(monkeypatch):
    cliente = preparar_cliente(monkeypatch)

    resposta = cliente.post(
        "/usuarios/2/permissoes",
        json={}
    )

    assert resposta.status_code == 400


def test_painel_exibe_usuarios_e_acoes_administrativas(monkeypatch):
    monkeypatch.setattr(
        users_routes.service,
        "listar_usuarios",
        lambda: [{
            "id": 2, "nome": "Professor Teste", "login": "prof.teste",
            "funcao_referencia": "Professor", "ativo": True
        }]
    )
    cliente = preparar_cliente(monkeypatch)
    resposta = cliente.get("/usuarios/painel")
    assert resposta.status_code == 200
    assert b"Professor Teste" in resposta.data
    assert b"Permiss" in resposta.data


def test_cadastrar_usuario(monkeypatch):
    monkeypatch.setattr(
        users_routes.service,
        "criar_usuario",
        lambda dados, criado_por: 9
    )
    cliente = preparar_cliente(monkeypatch)
    resposta = cliente.post("/usuarios/novo", data={
        "nome": "Novo Professor",
        "login": "novo.prof",
        "funcao_referencia": "Professor",
        "senha": "senha-segura-123"
    })
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/usuarios/painel")


def test_editar_usuario(monkeypatch):
    monkeypatch.setattr(
        users_routes.user_repository,
        "buscar_por_id",
        lambda usuario_id: {
            "id": usuario_id, "nome": "Professor",
            "login": "prof", "funcao_referencia": "Professor",
            "ativo": True
        }
    )
    monkeypatch.setattr(
        users_routes.service,
        "editar_usuario",
        lambda usuario_id, dados, atualizado_por: True
    )
    cliente = preparar_cliente(monkeypatch)
    resposta = cliente.post("/usuarios/2/editar", data={
        "nome": "Professor Atualizado",
        "login": "prof.atualizado",
        "funcao_referencia": "Professor",
        "senha": ""
    })
    assert resposta.status_code == 302


def test_impede_bloqueio_da_propria_conta(monkeypatch):
    cliente = preparar_cliente(monkeypatch)
    resposta = cliente.post("/usuarios/1/status", data={"ativo": "false"})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/usuarios/painel")
