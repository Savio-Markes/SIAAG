
from datetime import datetime, date
from collections.abc import Mapping

from app.repositories import veterinary_repository as repository


class VeterinaryServiceError(Exception):
    """Erro controlado nas operações do módulo veterinário."""


def _id(value, field):
    try:
        identificador = int(value)
    except (TypeError, ValueError):
        raise VeterinaryServiceError(f"{field} inválido.")

    if identificador <= 0:
        raise VeterinaryServiceError(f"{field} inválido.")

    return identificador


def _text(value, field, required=False, limit=None):
    texto = str(value or "").strip()

    if required and not texto:
        raise VeterinaryServiceError(f"O campo {field} é obrigatório.")

    if limit and len(texto) > limit:
        raise VeterinaryServiceError(
            f"O campo {field} deve ter no máximo {limit} caracteres."
        )

    return texto or None


def _datetime(value, field="data e hora"):
    if not value:
        raise VeterinaryServiceError(f"Informe {field}.")

    texto = str(value).strip()

    for formato in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            continue

    raise VeterinaryServiceError(f"Informe {field} válido.")


def _date(value, field="data"):
    if not value:
        return None

    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except (TypeError, ValueError):
        raise VeterinaryServiceError(f"Informe {field} válida.")


def _executar(funcao, *args, **kwargs):
    """Padroniza erros provenientes do repositório."""
    try:
        return funcao(*args, **kwargs)
    except repository.VeterinaryRepositoryError as error:
        raise VeterinaryServiceError(str(error)) from error
    except VeterinaryServiceError:
        raise
    except Exception as error:
        raise VeterinaryServiceError(
            "Não foi possível concluir a operação veterinária."
        ) from error


def listar_atendimentos(filtros=None):
    filtros = filtros or {}

    if not isinstance(filtros, Mapping):
        raise VeterinaryServiceError("Filtros de consulta inválidos.")

    filtros_validados = {
        "animal": _text(filtros.get("animal"), "animal", limit=150),
        "data": _date(filtros.get("data"), "data de consulta"),
    }

    return _executar(repository.listar_atendimentos, filtros_validados)


def obter_indicadores():
    return _executar(repository.obter_indicadores)


def buscar_atendimento(atendimento_id):
    atendimento_id = _id(atendimento_id, "Atendimento")
    registro = _executar(repository.buscar_atendimento, atendimento_id)

    if not registro:
        raise VeterinaryServiceError("Atendimento não encontrado.")

    return registro


def listar_animais():
    return _executar(repository.listar_animais)


def listar_responsaveis():
    return _executar(repository.listar_responsaveis)


def _validar_associacoes(animal_id, responsavel_id):
    animal_existe = _executar(repository.animal_ativo, animal_id)
    if not animal_existe:
        raise VeterinaryServiceError(
            "O animal informado não existe ou está inativo."
        )

    responsavel_existe = _executar(repository.usuario_ativo, responsavel_id)
    if not responsavel_existe:
        raise VeterinaryServiceError(
            "O responsável informado não existe ou está inativo."
        )


def salvar_atendimento(data, user_id, atendimento_id=None):
    if not isinstance(data, Mapping):
        raise VeterinaryServiceError("Dados do atendimento inválidos.")

    user_id = _id(user_id, "Usuário")
    animal_id = _id(data.get("animal_id"), "Animal")
    responsavel_id = _id(data.get("responsavel_id"), "Responsável")

    payload = {
        "animal_id": animal_id,
        "responsavel_id": responsavel_id,
        "data_hora": _datetime(data.get("data_hora")),
        "motivo": _text(data.get("motivo"), "motivo", required=True, limit=5000),
        "avaliacao": _text(data.get("avaliacao"), "avaliação", limit=5000),
        "procedimento": _text(data.get("procedimento"), "procedimento", limit=5000),
        "tratamento_informado": _text(
            data.get("tratamento_informado"), "tratamento informado", limit=5000
        ),
        "recomendacao": _text(
            data.get("recomendacao"), "recomendação", limit=5000
        ),
        "data_retorno": _date(data.get("data_retorno"), "data de retorno"),
        "observacoes": _text(data.get("observacoes"), "observações", limit=5000),
    }

    _validar_associacoes(animal_id, responsavel_id)

    if atendimento_id is None:
        return _executar(repository.criar_atendimento, payload, user_id)

    atendimento_id = _id(atendimento_id, "Atendimento")
    return _executar(
        repository.editar_atendimento,
        atendimento_id,
        payload,
        user_id,
    )


def excluir_atendimento(atendimento_id, user_id):
    atendimento_id = _id(atendimento_id, "Atendimento")
    user_id = _id(user_id, "Usuário")

    return _executar(
        repository.excluir_atendimento,
        atendimento_id,
        user_id,
    )


def historico_animal(animal_id):
    animal_id = _id(animal_id, "Animal")
    animal = _executar(repository.buscar_animal, animal_id)

    if not animal:
        raise VeterinaryServiceError("Animal não encontrado.")

    atendimentos = _executar(repository.historico_atendimentos, animal_id)
    ocorrencias = _executar(repository.historico_ocorrencias, animal_id)
    pesagens = _executar(repository.pesagens_animal, animal_id)

    return animal, atendimentos, ocorrencias, pesagens


def listar_ocorrencias(animal_id=None):
    if animal_id in (None, ""):
        return _executar(repository.listar_ocorrencias)

    animal_id = _id(animal_id, "Animal")
    return _executar(repository.listar_ocorrencias, animal_id)


def salvar_ocorrencia(data, user_id, ocorrencia_id=None):
    if not isinstance(data, Mapping):
        raise VeterinaryServiceError("Dados da ocorrência inválidos.")

    user_id = _id(user_id, "Usuário")
    animal_id = _id(data.get("animal_id"), "Animal")
    responsavel_id = _id(data.get("responsavel_id"), "Responsável")

    payload = {
        "animal_id": animal_id,
        "responsavel_id": responsavel_id,
        "data_hora": _datetime(data.get("data_hora")),
        "tipo": _text(data.get("tipo"), "tipo", required=True, limit=100),
        "descricao": _text(
            data.get("descricao"), "descrição", required=True, limit=5000
        ),
        "proximo_acompanhamento": _date(
            data.get("proximo_acompanhamento"),
            "data do próximo acompanhamento",
        ),
        "situacao": _text(data.get("situacao"), "situação", limit=50),
        "observacoes": _text(data.get("observacoes"), "observações", limit=5000),
    }

    _validar_associacoes(animal_id, responsavel_id)

    if ocorrencia_id is None:
        return _executar(repository.criar_ocorrencia, payload, user_id)

    ocorrencia_id = _id(ocorrencia_id, "Ocorrência")
    return _executar(
        repository.editar_ocorrencia,
        ocorrencia_id,
        payload,
        user_id,
    )


def excluir_ocorrencia(ocorrencia_id, user_id):
    ocorrencia_id = _id(ocorrencia_id, "Ocorrência")
    user_id = _id(user_id, "Usuário")

    return _executar(
        repository.excluir_ocorrencia,
        ocorrencia_id,
        user_id,
    )
def buscar_ocorrencia(ocorrencia_id):
    ocorrencia_id = _id(ocorrencia_id, "Ocorrência")
    registro = _executar(repository.buscar_ocorrencia, ocorrencia_id)

    if not registro:
        raise VeterinaryServiceError("Ocorrência não encontrada.")

    return registro