from datetime import datetime, date
from collections.abc import Mapping

from app.repositories import veterinary_repository as repository


class VeterinaryServiceError(Exception):
    pass


def _id(value, field):
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise VeterinaryServiceError(f"{field} inválido.")
    if value <= 0:
        raise VeterinaryServiceError(f"{field} inválido.")
    return value


def _text(value, field, required=False):
    value = str(value or "").strip()
    if required and not value:
        raise VeterinaryServiceError(f"O campo {field} é obrigatório.")
    return value or None


def _datetime(value, field="data e hora"):
    if not value:
        raise VeterinaryServiceError(f"Informe {field}.")
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%dT%H:%M").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise VeterinaryServiceError(f"Informe {field} válido.")


def _date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        raise VeterinaryServiceError("Data de retorno inválida.")


def listar_atendimentos(filtros=None):
    return repository.listar_atendimentos(filtros or {})


def obter_indicadores():
    return repository.obter_indicadores()


def buscar_atendimento(atendimento_id):
    row = repository.buscar_atendimento(_id(atendimento_id, "Atendimento"))
    if not row:
        raise VeterinaryServiceError("Atendimento não encontrado.")
    return row


def listar_animais():
    return repository.listar_animais()


def listar_responsaveis():
    return repository.listar_responsaveis()


def salvar_atendimento(data, user_id, atendimento_id=None):
    if not isinstance(data, Mapping):
        raise VeterinaryServiceError("Dados do atendimento inválidos.")
    user_id = _id(user_id, "Usuário")
    animal_id = _id(data.get("animal_id"), "Animal")
    responsavel_id = _id(data.get("responsavel_id"), "Responsável")
    momento = _datetime(data.get("data_hora"))
    payload = {
        "animal_id": animal_id,
        "responsavel_id": responsavel_id,
        "data_hora": momento,
        "motivo": _text(data.get("motivo"), "motivo", True),
        "avaliacao": _text(data.get("avaliacao"), "avaliação"),
        "procedimento": _text(data.get("procedimento"), "procedimento"),
        "tratamento_informado": _text(data.get("tratamento_informado"), "tratamento"),
        "recomendacao": _text(data.get("recomendacao"), "recomendação"),
        "data_retorno": _date(data.get("data_retorno")),
        "observacoes": _text(data.get("observacoes"), "observações"),
    }
    if not repository.animal_ativo(animal_id):
        raise VeterinaryServiceError("O animal informado não existe ou está inativo.")
    if not repository.usuario_ativo(responsavel_id):
        raise VeterinaryServiceError("O responsável informado não existe ou está inativo.")
    try:
        if atendimento_id is None:
            return repository.criar_atendimento(payload, user_id)
        return repository.editar_atendimento(_id(atendimento_id, "Atendimento"), payload, user_id)
    except repository.VeterinaryRepositoryError as error:
        raise VeterinaryServiceError(str(error)) from error


def excluir_atendimento(atendimento_id, user_id):
    try:
        return repository.excluir_atendimento(_id(atendimento_id, "Atendimento"), _id(user_id, "Usuário"))
    except repository.VeterinaryRepositoryError as error:
        raise VeterinaryServiceError(str(error)) from error


def historico_animal(animal_id):
    animal_id = _id(animal_id, "Animal")
    animal = repository.buscar_animal(animal_id)
    if not animal:
        raise VeterinaryServiceError("Animal não encontrado.")
    return animal, repository.historico_atendimentos(animal_id), repository.historico_ocorrencias(animal_id), repository.pesagens_animal(animal_id)


def listar_ocorrencias(animal_id=None):
    return repository.listar_ocorrencias(_id(animal_id, "Animal") if animal_id else None)


def salvar_ocorrencia(data, user_id, ocorrencia_id=None):
    try:
        animal_id = _id(data.get("animal_id"), "Animal")
        responsavel_id = _id(data.get("responsavel_id"), "Responsável")
        if not repository.animal_ativo(animal_id):
            raise VeterinaryServiceError("O animal informado não existe ou está inativo.")
        if not repository.usuario_ativo(responsavel_id):
            raise VeterinaryServiceError("O responsável informado não existe ou está inativo.")
        payload = {
            "animal_id": animal_id,
            "responsavel_id": responsavel_id,
            "data_hora": _datetime(data.get("data_hora")),
            "tipo": _text(data.get("tipo"), "tipo", True),
            "descricao": _text(data.get("descricao"), "descrição", True),
            "proximo_acompanhamento": _date(data.get("proximo_acompanhamento")),
            "situacao": _text(data.get("situacao"), "situação"),
            "observacoes": _text(data.get("observacoes"), "observações"),
        }
        if ocorrencia_id:
            return repository.editar_ocorrencia(_id(ocorrencia_id, "Ocorrência"), payload, _id(user_id, "Usuário"))
        return repository.criar_ocorrencia(payload, _id(user_id, "Usuário"))
    except repository.VeterinaryRepositoryError as error:
        raise VeterinaryServiceError(str(error)) from error


def excluir_ocorrencia(ocorrencia_id, user_id):
    try:
        return repository.excluir_ocorrencia(_id(ocorrencia_id, "Ocorrência"), _id(user_id, "Usuário"))
    except repository.VeterinaryRepositoryError as error:
        raise VeterinaryServiceError(str(error)) from error
