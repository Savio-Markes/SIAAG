
# Desenvolvido por: Fábio Barbosa

from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.repositories import activity_repository


class ActivityServiceError(Exception):
    """Erro relacionado às regras de negócio das atividades."""
    pass


# ============================================================
# TRATAMENTO DE ERROS
# ============================================================

def _tratar_erro_repositorio(erro):
    if isinstance(erro, ActivityServiceError):
        raise erro

    if isinstance(
        erro,
        activity_repository.ActivityRepositoryError
    ):
        raise ActivityServiceError(str(erro))

    raise ActivityServiceError(
        "Não foi possível concluir a operação de atividades."
    )


# ============================================================
# CONFIGURAÇÕES
# ============================================================

SITUACOES_PERMITIDAS = (
    "Pendente",
    "Em andamento",
    "Concluída"
)


# ============================================================
# VALIDAÇÕES BÁSICAS
# ============================================================

def _validar_texto(valor, campo, obrigatorio=False, limite=None):
    if valor is None:
        if obrigatorio:
            raise ActivityServiceError(
                f"O campo {campo} é obrigatório."
            )

        return None

    texto = str(valor).strip()

    if obrigatorio and not texto:
        raise ActivityServiceError(
            f"O campo {campo} é obrigatório."
        )

    if limite and len(texto) > limite:
        raise ActivityServiceError(
            f"O campo {campo} ultrapassa o limite de {limite} caracteres."
        )

    return texto or None


def _validar_id_opcional(valor, campo):
    if valor in (None, ""):
        return None

    try:
        identificador = int(valor)
    except (TypeError, ValueError):
        raise ActivityServiceError(
            f"O campo {campo} possui um identificador inválido."
        )

    if identificador <= 0:
        raise ActivityServiceError(
            f"O campo {campo} possui um identificador inválido."
        )

    return identificador


def _validar_data_hora(valor):
    if valor in (None, ""):
        return None

    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S")

    texto = str(valor).strip()

    formatos = (
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M"
    )

    for formato in formatos:
        try:
            data = datetime.strptime(texto, formato)
            return data.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

    raise ActivityServiceError(
        "Informe uma data e hora de início válidas."
    )


def _validar_situacao(valor):
    if valor in (None, ""):
        return None

    situacao = str(valor).strip()

    if situacao not in SITUACOES_PERMITIDAS:
        raise ActivityServiceError(
            "A situação informada não é válida."
        )

    return situacao


# ============================================================
# VALIDAÇÃO DE RESPONSÁVEL E ANIMAL
# ============================================================

def _validar_responsavel(responsavel_id):
    if responsavel_id is None:
        return

    responsaveis = activity_repository.listar_responsaveis()

    ids_validos = {
        int(item["id"])
        for item in responsaveis
    }

    if responsavel_id not in ids_validos:
        raise ActivityServiceError(
            "O responsável informado não existe ou está inativo."
        )


def _validar_animal(animal_id):
    if animal_id is None:
        return

    animais = activity_repository.listar_animais_disponiveis()

    ids_validos = {
        int(item["id"])
        for item in animais
    }

    if animal_id not in ids_validos:
        raise ActivityServiceError(
            "O animal informado não existe ou está inativo."
        )


# ============================================================
# VALIDAÇÃO DE INSUMOS
# ============================================================

def _validar_insumos(insumos):
    """
    Valida os insumos enviados pelo formulário.

    Cada item deve conter:
        produto_id
        quantidade
        lote_id (quando o produto controlar lotes)
    """

    if insumos in (None, ""):
        return []

    if not isinstance(insumos, list):
        raise ActivityServiceError(
            "A lista de insumos informada é inválida."
        )

    insumos_validados = []
    produtos_processados = set()

    for indice, item in enumerate(insumos, start=1):

        if not isinstance(item, dict):
            raise ActivityServiceError(
                f"O insumo da linha {indice} é inválido."
            )

        produto_id = _validar_id_opcional(
            item.get("produto_id"),
            f"produto da linha {indice}"
        )

        if produto_id is None:
            raise ActivityServiceError(
                f"Selecione um produto na linha {indice}."
            )

        if produto_id in produtos_processados:
            raise ActivityServiceError(
                "O mesmo produto não pode aparecer mais de uma vez. "
                "Informe a quantidade total em uma única linha."
            )

        produtos_processados.add(produto_id)

        try:
            quantidade = Decimal(
                str(item.get("quantidade", "")).replace(",", ".")
            )
        except (InvalidOperation, TypeError, ValueError):
            raise ActivityServiceError(
                f"Informe uma quantidade válida para o insumo da linha {indice}."
            )

        if not quantidade.is_finite() or quantidade <= 0:
            raise ActivityServiceError(
                f"A quantidade do insumo da linha {indice} "
                "deve ser maior que zero."
            )

        lote_id = _validar_id_opcional(
            item.get("lote_id"),
            f"lote da linha {indice}"
        )

        insumos_validados.append({
            "produto_id": produto_id,
            "quantidade": quantidade,
            "lote_id": lote_id
        })

    return insumos_validados


# ============================================================
# VALIDAÇÃO GERAL DA ATIVIDADE
# ============================================================

def _validar_dados(dados):
    if not isinstance(dados, dict):
        raise ActivityServiceError(
            "Os dados da atividade são inválidos."
        )

    titulo = _validar_texto(
        dados.get("titulo"),
        "título",
        obrigatorio=True,
        limite=150
    )

    tipo = _validar_texto(
        dados.get("tipo"),
        "tipo",
        limite=80
    )

    descricao = _validar_texto(
        dados.get("descricao"),
        "descrição"
    )

    inicio_em = _validar_data_hora(
        dados.get("inicio_em")
    )

    responsavel_id = _validar_id_opcional(
        dados.get("responsavel_id"),
        "responsável"
    )

    area_cultura_local = _validar_texto(
        dados.get("area_cultura_local"),
        "área ou cultura",
        limite=150
    )

    animal_id = _validar_id_opcional(
        dados.get("animal_id"),
        "animal"
    )

    lote_animal = _validar_texto(
        dados.get("lote_animal"),
        "lote do animal",
        limite=100
    )

    local = _validar_texto(
        dados.get("local"),
        "local",
        limite=150
    )

    situacao = _validar_situacao(
        dados.get("situacao")
    )

    observacoes = _validar_texto(
        dados.get("observacoes"),
        "observações"
    )

    insumos = _validar_insumos(
        dados.get("insumos", [])
    )

    _validar_responsavel(responsavel_id)
    _validar_animal(animal_id)

    return {
        "titulo": titulo,
        "tipo": tipo,
        "descricao": descricao,
        "inicio_em": inicio_em,
        "responsavel_id": responsavel_id,
        "area_cultura_local": area_cultura_local,
        "animal_id": animal_id,
        "lote_animal": lote_animal,
        "local": local,
        "situacao": situacao,
        "observacoes": observacoes,
        "insumos": insumos
    }


def _validar_identificador(atividade_id):
    try:
        atividade_id = int(atividade_id)
    except (TypeError, ValueError):
        raise ActivityServiceError(
            "Identificador da atividade inválido."
        )

    if atividade_id <= 0:
        raise ActivityServiceError(
            "Identificador da atividade inválido."
        )

    return atividade_id


# ============================================================
# RESPONSÁVEIS, ANIMAIS E ESTOQUE
# ============================================================

def listar_responsaveis():
    try:
        return activity_repository.listar_responsaveis()
    except Exception as erro:
        _tratar_erro_repositorio(erro)


def listar_animais_disponiveis():
    try:
        return activity_repository.listar_animais_disponiveis()
    except Exception as erro:
        _tratar_erro_repositorio(erro)


def listar_produtos_disponiveis():
    try:
        return activity_repository.listar_produtos_disponiveis()
    except Exception as erro:
        _tratar_erro_repositorio(erro)


def listar_lotes_disponiveis(produto_id):
    produto_id = _validar_id_opcional(
        produto_id,
        "produto"
    )

    if produto_id is None:
        return []

    try:
        return activity_repository.listar_lotes_disponiveis(
            produto_id
        )
    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# LISTAGEM E CONSULTA
# ============================================================

def listar_atividades(
    filtros=None,
    limite=100,
    deslocamento=0
):
    try:
        return activity_repository.listar_atividades(
            filtros=filtros,
            limite=limite,
            deslocamento=deslocamento
        )
    except Exception as erro:
        _tratar_erro_repositorio(erro)


def contar_atividades(filtros=None):
    try:
        return activity_repository.contar_atividades(
            filtros=filtros
        )
    except Exception as erro:
        _tratar_erro_repositorio(erro)


def buscar_atividade(atividade_id):
    atividade_id = _validar_identificador(atividade_id)

    try:
        atividade = activity_repository.buscar_atividade_por_id(
            atividade_id
        )

        if not atividade:
            raise ActivityServiceError(
                "Atividade não encontrada."
            )

        return atividade

    except Exception as erro:
        _tratar_erro_repositorio(erro)


def listar_insumos_atividade(atividade_id):
    atividade_id = _validar_identificador(atividade_id)

    try:
        atividade = activity_repository.buscar_atividade_por_id(
            atividade_id
        )

        if not atividade:
            raise ActivityServiceError(
                "Atividade não encontrada."
            )

        return activity_repository.listar_insumos_atividade(
            atividade_id
        )

    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# CADASTRO
# ============================================================

def cadastrar_atividade(dados, criado_por):
    try:
        dados_validados = _validar_dados(dados)

        criado_por = _validar_id_opcional(
            criado_por,
            "usuário responsável pelo cadastro"
        )

        if criado_por is None:
            raise ActivityServiceError(
                "Não foi possível identificar o usuário logado."
            )

        atividade_id = activity_repository.criar_atividade(
            dados=dados_validados,
            criado_por=criado_por
        )

        return atividade_id

    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# EDIÇÃO
# ============================================================

def editar_atividade(
    atividade_id,
    dados,
    atualizado_por
):
    atividade_id = _validar_identificador(atividade_id)

    try:
        atividade = activity_repository.buscar_atividade_por_id(
            atividade_id
        )

        if not atividade:
            raise ActivityServiceError(
                "Atividade não encontrada."
            )

        dados_validados = _validar_dados(dados)

        atualizado_por = _validar_id_opcional(
            atualizado_por,
            "usuário responsável pela atualização"
        )

        if atualizado_por is None:
            raise ActivityServiceError(
                "Não foi possível identificar o usuário logado."
            )

        return activity_repository.atualizar_atividade(
            atividade_id=atividade_id,
            dados=dados_validados,
            atualizado_por=atualizado_por
        )

    except Exception as erro:
        _tratar_erro_repositorio(erro)


def excluir_atividade(atividade_id, insumos_consumidos, justificativa, excluido_por):
    atividade_id = _validar_identificador(atividade_id)
    if not isinstance(insumos_consumidos, bool):
        raise ActivityServiceError("Informe se os insumos foram consumidos.")
    justificativa = _validar_texto(justificativa, "justificativa da exclusão", obrigatorio=True, limite=500)
    excluido_por = _validar_id_opcional(excluido_por, "usuário responsável pela exclusão")
    if excluido_por is None:
        raise ActivityServiceError("Não foi possível identificar o usuário logado.")
    try:
        return activity_repository.excluir_atividade(
            atividade_id, insumos_consumidos, justificativa, excluido_por
        )
    except Exception as erro:
        _tratar_erro_repositorio(erro)
