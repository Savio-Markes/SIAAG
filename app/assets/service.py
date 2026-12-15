
# Desenvolvido por: SIAAG

import logging
from datetime import date

from app.repositories import asset_repository


logger = logging.getLogger(__name__)


class AssetServiceError(Exception):
    pass


# =========================================================
# PATRIMÔNIOS
# =========================================================

def listar_patrimonios():
    try:
        return asset_repository.listar_patrimonios()

    except Exception as erro:
        logger.exception("Erro ao listar patrimônios.")

        raise AssetServiceError(
            "Não foi possível listar os patrimônios."
        ) from erro


def buscar_patrimonio(patrimonio_id):
    try:
        patrimonio = asset_repository.buscar_patrimonio(
            patrimonio_id
        )

        if not patrimonio:
            raise AssetServiceError(
                "Patrimônio não encontrado."
            )

        return patrimonio

    except AssetServiceError:
        raise

    except Exception as erro:
        logger.exception(
            "Erro ao consultar patrimônio ID %s.",
            patrimonio_id
        )

        raise AssetServiceError(
            "Não foi possível consultar o patrimônio."
        ) from erro


def cadastrar_patrimonio(dados):
    if not dados.get("nome") or not dados["nome"].strip():
        raise AssetServiceError(
            "Informe o nome do patrimônio."
        )

    try:
        return asset_repository.cadastrar_patrimonio(dados)

    except Exception as erro:
        logger.exception(
            "Erro ao cadastrar patrimônio. Dados recebidos: %s",
            dados
        )

        raise AssetServiceError(
            "Não foi possível cadastrar o patrimônio. "
            "Verifique os dados e os registros do servidor."
        ) from erro


def atualizar_patrimonio(patrimonio_id, dados):
    if not dados.get("nome") or not dados["nome"].strip():
        raise AssetServiceError(
            "Informe o nome do patrimônio."
        )

    try:
        atualizado = asset_repository.atualizar_patrimonio(
            patrimonio_id,
            dados
        )

        if not atualizado:
            raise AssetServiceError(
                "Patrimônio não encontrado."
            )

        return True

    except AssetServiceError:
        raise

    except Exception as erro:
        logger.exception(
            "Erro ao atualizar patrimônio ID %s.",
            patrimonio_id
        )

        raise AssetServiceError(
            "Não foi possível atualizar o patrimônio."
        ) from erro


# =========================================================
# MANUTENÇÕES
# =========================================================

def listar_manutencoes(patrimonio_id):
    """Consulta o histórico de manutenções de um patrimônio."""

    buscar_patrimonio(patrimonio_id)

    try:
        return asset_repository.listar_manutencoes(
            patrimonio_id
        )

    except Exception as erro:
        logger.exception(
            "Erro ao listar manutenções do patrimônio ID %s.",
            patrimonio_id
        )

        raise AssetServiceError(
            "Não foi possível consultar o histórico de manutenções."
        ) from erro


def cadastrar_manutencao(patrimonio_id, dados, usuario_id):
    """Valida e registra uma manutenção."""

    buscar_patrimonio(patrimonio_id)

    obrigatorios = [
        "data_abertura",
        "tipo",
        "descricao",
        "situacao"
    ]

    for campo in obrigatorios:
        if not dados.get(campo):
            raise AssetServiceError(
                f"O campo {campo.replace('_', ' ')} é obrigatório."
            )

    try:
        data_abertura = date.fromisoformat(
            dados["data_abertura"]
        )

        data_conclusao = (
            date.fromisoformat(dados["data_conclusao"])
            if dados.get("data_conclusao")
            else None
        )

        proxima_revisao = (
            date.fromisoformat(dados["proxima_revisao"])
            if dados.get("proxima_revisao")
            else None
        )

    except (ValueError, TypeError):
        raise AssetServiceError(
            "Informe datas válidas."
        )

    if data_conclusao and data_conclusao < data_abertura:
        raise AssetServiceError(
            "A data de conclusão não pode ser anterior à abertura."
        )

    if proxima_revisao and proxima_revisao < data_abertura:
        raise AssetServiceError(
            "A próxima revisão não pode ser anterior à abertura."
        )

    custo = dados.get("custo_centavos")

    if custo not in (None, ""):
        try:
            custo = int(custo)

            if custo < 0:
                raise ValueError

        except (ValueError, TypeError):
            raise AssetServiceError(
                "Informe um custo válido."
            )

    else:
        custo = None

    dados_validos = {
        "data_abertura": data_abertura,
        "tipo": dados["tipo"].strip(),
        "descricao": dados["descricao"].strip(),
        "responsavel_fornecedor": (
            dados.get("responsavel_fornecedor") or None
        ),
        "custo_centavos": custo,
        "situacao": dados["situacao"].strip(),
        "data_conclusao": data_conclusao,
        "proxima_revisao": proxima_revisao,
    }

    if (
        not dados_validos["tipo"]
        or not dados_validos["descricao"]
    ):
        raise AssetServiceError(
            "Tipo e descrição não podem ficar vazios."
        )

    try:
        return asset_repository.cadastrar_manutencao(
            patrimonio_id,
            dados_validos,
            usuario_id
        )

    except Exception as erro:
        logger.exception(
            "Erro ao cadastrar manutenção do patrimônio ID %s.",
            patrimonio_id
        )

        raise AssetServiceError(
            "Não foi possível registrar a manutenção."
        ) from erro
