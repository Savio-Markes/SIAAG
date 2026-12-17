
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
            patrimonio_id,
            usuario_id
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


def cadastrar_patrimonio(dados, usuario_id):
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
            dados_validos,
            usuario_id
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


def atualizar_patrimonio(patrimonio_id, dados, usuario_id):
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
            usuario_id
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


def excluir_patrimonio(patrimonio_id, usuario_id):
    """Exclui patrimônio somente se não houver histórico de manutenção."""

    try:
        resultado = asset_repository.excluir_patrimonio(
            patrimonio_id,
            usuario_id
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
