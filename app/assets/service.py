
# Desenvolvido por: SIAAG

import logging
from datetime import date

from app.repositories import asset_repository


logger = logging.getLogger(__name__)


class AssetServiceError(Exception):
    pass


# =========================================================
# CONVERSÃO E VALIDAÇÃO DE DADOS
# =========================================================

def _converter_data(valor, campo):
    if valor in (None, ""):
        return None

    if isinstance(valor, date):
        return valor

    try:
        return date.fromisoformat(str(valor))

    except (ValueError, TypeError):
        raise AssetServiceError(
            f"Informe uma data válida para {campo}."
        )


def _normalizar_dados_patrimonio(dados):
    nome = (dados.get("nome") or "").strip()

    if not nome:
        raise AssetServiceError(
            "Informe o nome do patrimônio."
        )

    codigo_tombamento = (
        dados.get("codigo_tombamento") or ""
    ).strip()

    responsavel_id = dados.get("responsavel_id")

    if responsavel_id in ("", None):
        responsavel_id = None
    else:
        try:
            responsavel_id = int(responsavel_id)

            if responsavel_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            raise AssetServiceError(
                "Selecione um responsável válido."
            )

    data_aquisicao = _converter_data(
        dados.get("data_aquisicao"),
        "data de aquisição"
    )

    return {
        "codigo_tombamento": codigo_tombamento or None,
        "nome": nome,
        "categoria": (dados.get("categoria") or "").strip() or None,
        "modelo_descricao": (
            dados.get("modelo_descricao") or ""
        ).strip() or None,
        "data_aquisicao": data_aquisicao,
        "localizacao": (
            dados.get("localizacao") or ""
        ).strip() or None,
        "responsavel_id": responsavel_id,
        "estado_conservacao": (
            dados.get("estado_conservacao") or ""
        ).strip() or None,
        "situacao": (
            dados.get("situacao") or "Ativo"
        ).strip() or "Ativo",
        "observacoes": (
            dados.get("observacoes") or ""
        ).strip() or None,
    }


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


def cadastrar_patrimonio(dados, criado_por):
    dados_validos = _normalizar_dados_patrimonio(dados)

    try:
        codigo = dados_validos["codigo_tombamento"]

        if (
            codigo
            and asset_repository.codigo_tombamento_existe(codigo)
        ):
            raise AssetServiceError(
                "Já existe um patrimônio com esse código de tombamento."
            )

        patrimonio_id = asset_repository.cadastrar_patrimonio(
            dados_validos, criado_por
        )

        if not patrimonio_id:
            raise AssetServiceError(
                "O patrimônio não foi confirmado pelo banco de dados."
            )

        return patrimonio_id

    except AssetServiceError:
        raise

    except Exception as erro:
        logger.exception(
            "Erro ao cadastrar patrimônio."
        )

        raise AssetServiceError(
            "Não foi possível cadastrar o patrimônio. "
            "Verifique os dados e os registros do servidor."
        ) from erro


def atualizar_patrimonio(patrimonio_id, dados, atualizado_por):
    dados_validos = _normalizar_dados_patrimonio(dados)

    try:
        codigo = dados_validos["codigo_tombamento"]

        if (
            codigo
            and asset_repository.codigo_tombamento_existe(
                codigo,
                ignorar_id=patrimonio_id
            )
        ):
            raise AssetServiceError(
                "Já existe outro patrimônio com esse código de tombamento."
            )

        atualizado = asset_repository.atualizar_patrimonio(
            patrimonio_id,
            dados_validos,
            atualizado_por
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


def excluir_patrimonio(patrimonio_id, excluido_por):
    """Exclui patrimônio somente se não houver histórico de manutenção."""

    try:
        resultado = asset_repository.excluir_patrimonio(
            patrimonio_id, excluido_por
        )

        if resultado == "excluido":
            return True

        if resultado == "possui_manutencoes":
            raise AssetServiceError(
                "Este patrimônio possui histórico de manutenções "
                "e não pode ser excluído."
            )

        if resultado == "nao_encontrado":
            raise AssetServiceError(
                "Patrimônio não encontrado."
            )

        raise AssetServiceError(
            "Não foi possível confirmar a exclusão."
        )

    except AssetServiceError:
        raise

    except Exception as erro:
        logger.exception(
            "Erro ao excluir patrimônio ID %s.",
            patrimonio_id
        )

        raise AssetServiceError(
            "Ocorreu um erro ao excluir o patrimônio."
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


def listar_todas_manutencoes():
    """Lista as manutenções vinculadas a todos os patrimônios."""

    try:
        return asset_repository.listar_todas_manutencoes()

    except Exception as erro:
        logger.exception(
            "Erro ao listar todas as manutenções."
        )

        raise AssetServiceError(
            "Não foi possível listar as manutenções."
        ) from erro


def _validar_dados_manutencao(patrimonio_id, dados):
    buscar_patrimonio(patrimonio_id)
    for campo in ("data_abertura", "tipo", "descricao", "situacao"):
        if not dados.get(campo):
            raise AssetServiceError(f"O campo {campo.replace('_', ' ')} é obrigatório.")
    try:
        abertura = date.fromisoformat(str(dados["data_abertura"]))
        conclusao = date.fromisoformat(str(dados["data_conclusao"])) if dados.get("data_conclusao") else None
        revisao = date.fromisoformat(str(dados["proxima_revisao"])) if dados.get("proxima_revisao") else None
    except (ValueError, TypeError):
        raise AssetServiceError("Informe datas válidas.")
    if conclusao and conclusao < abertura:
        raise AssetServiceError("A data de conclusão não pode ser anterior à abertura.")
    if revisao and revisao < abertura:
        raise AssetServiceError("A próxima revisão não pode ser anterior à abertura.")
    try:
        custo = int(dados["custo_centavos"]) if dados.get("custo_centavos") not in (None, "") else None
        if custo is not None and custo < 0:
            raise ValueError
    except (ValueError, TypeError):
        raise AssetServiceError("Informe um custo válido.")
    tipo = (dados.get("tipo") or "").strip()
    descricao = (dados.get("descricao") or "").strip()
    situacao = (dados.get("situacao") or "").strip()
    if not tipo or not descricao or not situacao:
        raise AssetServiceError("Tipo, descrição e situação são obrigatórios.")
    return {
        "data_abertura": abertura, "tipo": tipo, "descricao": descricao,
        "responsavel_fornecedor": (dados.get("responsavel_fornecedor") or "").strip() or None,
        "custo_centavos": custo, "situacao": situacao,
        "data_conclusao": conclusao, "proxima_revisao": revisao
    }


def buscar_manutencao(manutencao_id):
    try:
        return asset_repository.buscar_manutencao(manutencao_id)
    except Exception as erro:
        logger.exception("Erro ao consultar manutenção ID %s.", manutencao_id)
        raise AssetServiceError("Não foi possível consultar a manutenção.") from erro


def cadastrar_manutencao(patrimonio_id, dados, usuario_id):
    dados_validos = _validar_dados_manutencao(patrimonio_id, dados)
    try:
        return asset_repository.cadastrar_manutencao(patrimonio_id, dados_validos, usuario_id)
    except Exception as erro:
        logger.exception("Erro ao cadastrar manutenção do patrimônio ID %s.", patrimonio_id)
        raise AssetServiceError("Não foi possível registrar a manutenção.") from erro


def atualizar_manutencao(manutencao_id, patrimonio_id, dados, usuario_id):
    dados_validos = _validar_dados_manutencao(patrimonio_id, dados)
    try:
        if not asset_repository.atualizar_manutencao(manutencao_id, dados_validos, usuario_id):
            raise AssetServiceError("Manutenção não encontrada.")
        return True
    except AssetServiceError:
        raise
    except Exception as erro:
        logger.exception("Erro ao atualizar manutenção ID %s.", manutencao_id)
        raise AssetServiceError("Não foi possível atualizar a manutenção.") from erro


def excluir_manutencao(manutencao_id, justificativa, usuario_id):
    justificativa = (justificativa or "").strip()
    if not justificativa or len(justificativa) > 500:
        raise AssetServiceError("Informe uma justificativa com até 500 caracteres.")
    try:
        if not asset_repository.excluir_manutencao(manutencao_id, usuario_id, justificativa):
            raise AssetServiceError("Manutenção não encontrada.")
        return True
    except AssetServiceError:
        raise
    except Exception as erro:
        logger.exception("Erro ao excluir manutenção ID %s.", manutencao_id)
        raise AssetServiceError("Não foi possível excluir a manutenção.") from erro
