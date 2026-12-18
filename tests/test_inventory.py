# Desenvolvido por: Fábio Barbosa

from app import create_app, permissions
from app.inventory import service as inventory_service


def preparar_cliente(monkeypatch, autorizado=True):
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

    return cliente


def test_arquivar_produto_com_sucesso(monkeypatch):
    chamadas = {}

    def arquivar(produto_id, excluido_por, justificativa):
        chamadas.update(
            produto_id=produto_id,
            excluido_por=excluido_por,
            justificativa=justificativa
        )
        return True

    monkeypatch.setattr(
        inventory_service.inventory_repository,
        "excluir_produto",
        arquivar
    )

    resultado = inventory_service.excluir_produto(
        produto_id=12,
        excluido_por=1,
        justificativa="Produto fora de uso"
    )

    assert resultado is True
    assert chamadas == {
        "produto_id": 12,
        "excluido_por": 1,
        "justificativa": "Produto fora de uso"
    }


def test_arquivar_produto_exige_justificativa():
    try:
        inventory_service.excluir_produto(
            produto_id=12,
            excluido_por=1,
            justificativa=" "
        )
        assert False, "A justificativa deveria ser obrigatória."
    except inventory_service.InventoryServiceError as erro:
        assert "justificativa" in str(erro).lower()


def test_rota_arquivar_produto_com_sucesso(monkeypatch):
    monkeypatch.setattr(
        inventory_service,
        "excluir_produto",
        lambda produto_id, excluido_por, justificativa: True
    )

    cliente = preparar_cliente(monkeypatch)

    resposta = cliente.post(
        "/estoque/produtos/12/excluir",
        json={"justificativa": "Produto fora de uso"}
    )

    assert resposta.status_code == 200
    assert resposta.json["sucesso"] is True
    assert "arquivado" in resposta.json["mensagem"].lower()


def test_rota_arquivar_produto_sem_permissao(monkeypatch):
    cliente = preparar_cliente(monkeypatch, autorizado=False)

    resposta = cliente.post(
        "/estoque/produtos/12/excluir",
        json={"justificativa": "Produto fora de uso"}
    )

    assert resposta.status_code == 403
