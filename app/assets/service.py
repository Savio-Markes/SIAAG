
from app.repositories import asset_repository


class AssetServiceError(Exception):
    pass


def listar_patrimonios():
    try:
        return asset_repository.listar_patrimonios()
    except Exception as erro:
        raise AssetServiceError(
            "Não foi possível listar os patrimônios."
        ) from erro


def buscar_patrimonio(patrimonio_id):
    try:
        patrimonio = asset_repository.buscar_patrimonio(
            patrimonio_id
        )

        if not patrimonio:
            raise AssetServiceError("Patrimônio não encontrado.")

        return patrimonio

    except AssetServiceError:
        raise
    except Exception as erro:
        raise AssetServiceError(
            "Não foi possível consultar o patrimônio."
        ) from erro


def cadastrar_patrimonio(dados):
    if not dados.get("nome") or not dados["nome"].strip():
        raise AssetServiceError("Informe o nome do patrimônio.")

    try:
        return asset_repository.cadastrar_patrimonio(dados)
    except Exception as erro:
        raise AssetServiceError(
            "Não foi possível cadastrar o patrimônio."
        ) from erro


def atualizar_patrimonio(patrimonio_id, dados):
    if not dados.get("nome") or not dados["nome"].strip():
        raise AssetServiceError("Informe o nome do patrimônio.")

    try:
        atualizado = asset_repository.atualizar_patrimonio(
            patrimonio_id,
            dados
        )

        if not atualizado:
            raise AssetServiceError("Patrimônio não encontrado.")

        return True

    except AssetServiceError:
        raise
    except Exception as erro:
        raise AssetServiceError(
            "Não foi possível atualizar o patrimônio."
        ) from erro
