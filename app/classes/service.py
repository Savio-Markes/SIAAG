
# Desenvolvido por: Fábio Barbosa

from datetime import date, datetime

from app.repositories import class_repository


class ClassServiceError(Exception):
    """Erro relacionado às regras de negócio das aulas práticas."""
    pass


# ============================================================
# CONFIGURAÇÕES
# ============================================================

SITUACOES_PERMITIDAS = (
    "Planejada",
    "Em andamento",
    "Realizada",
    "Cancelada"
)


# ============================================================
# TRATAMENTO DE ERROS
# ============================================================

def _tratar_erro_repositorio(erro):
    if isinstance(erro, ClassServiceError):
        raise erro

    if isinstance(erro, class_repository.ClassRepositoryError):
        raise ClassServiceError(str(erro)) from erro

    raise ClassServiceError(
        "Não foi possível concluir a operação de aulas práticas."
    ) from erro


# ============================================================
# VALIDAÇÕES BÁSICAS
# ============================================================

def _validar_texto(valor, campo, obrigatorio=False, limite=None):
    if valor is None:
        if obrigatorio:
            raise ClassServiceError(
                f"O campo {campo} é obrigatório."
            )
        return None

    texto = str(valor).strip()

    if obrigatorio and not texto:
        raise ClassServiceError(
            f"O campo {campo} é obrigatório."
        )

    if limite is not None and len(texto) > limite:
        raise ClassServiceError(
            f"O campo {campo} ultrapassa o limite de {limite} caracteres."
        )

    return texto or None


def _validar_id(valor, campo):
    try:
        identificador = int(valor)
    except (TypeError, ValueError):
        raise ClassServiceError(
            f"Selecione um {campo} válido."
        )

    if identificador <= 0:
        raise ClassServiceError(
            f"Selecione um {campo} válido."
        )

    return identificador


def _validar_identificador(valor, campo):
    try:
        identificador = int(valor)
    except (TypeError, ValueError):
        raise ClassServiceError(
            f"Identificador de {campo} inválido."
        )

    if identificador <= 0:
        raise ClassServiceError(
            f"Identificador de {campo} inválido."
        )

    return identificador


def _validar_data(valor):
    if isinstance(valor, date):
        return valor.strftime("%Y-%m-%d")

    texto = str(valor or "").strip()

    try:
        data = datetime.strptime(texto, "%Y-%m-%d")
        return data.strftime("%Y-%m-%d")
    except ValueError:
        raise ClassServiceError(
            "Informe uma data de aula válida."
        )


def _validar_horario(valor, campo):
    texto = str(valor or "").strip()

    formatos = ("%H:%M", "%H:%M:%S")

    for formato in formatos:
        try:
            horario = datetime.strptime(texto, formato)
            return horario.strftime("%H:%M:%S")
        except ValueError:
            continue

    raise ClassServiceError(
        f"Informe um horário válido para {campo}."
    )


# ============================================================
# VALIDAÇÕES DE REGRAS DE NEGÓCIO
# ============================================================

def _validar_situacao(valor):
    situacao = _validar_texto(
        valor,
        "situação",
        obrigatorio=True,
        limite=50
    )

    if situacao not in SITUACOES_PERMITIDAS:
        raise ClassServiceError(
            "A situação informada não é válida."
        )

    return situacao


def _validar_professor(professor_id):
    professores = class_repository.listar_professores()

    ids_validos = {
        int(professor["id"])
        for professor in professores
    }

    if professor_id not in ids_validos:
        raise ClassServiceError(
            "O professor informado não existe ou está inativo."
        )


def _validar_dados(dados):
    if not isinstance(dados, dict):
        raise ClassServiceError(
            "Os dados da aula prática são inválidos."
        )

    titulo = _validar_texto(
        dados.get("titulo"),
        "título",
        obrigatorio=True,
        limite=150
    )

    professor_id = _validar_id(
        dados.get("professor_id"),
        "professor"
    )

    disciplina = _validar_texto(
        dados.get("disciplina"),
        "disciplina",
        obrigatorio=True,
        limite=120
    )

    turma = _validar_texto(
        dados.get("turma"),
        "turma",
        obrigatorio=True,
        limite=80
    )

    data_aula = _validar_data(
        dados.get("data_aula")
    )

    hora_inicio = _validar_horario(
        dados.get("hora_inicio"),
        "início"
    )

    hora_fim = _validar_horario(
        dados.get("hora_fim"),
        "término"
    )

    if hora_fim <= hora_inicio:
        raise ClassServiceError(
            "O horário final deve ser posterior ao horário inicial."
        )

    conteudo_objetivo = _validar_texto(
        dados.get("conteudo_objetivo"),
        "conteúdo ou objetivo"
    )

    local = _validar_texto(
        dados.get("local"),
        "local",
        limite=150
    )

    situacao = _validar_situacao(
        dados.get("situacao") or "Planejada"
    )

    observacoes = _validar_texto(
        dados.get("observacoes"),
        "observações"
    )

    _validar_professor(professor_id)

    return {
        "titulo": titulo,
        "professor_id": professor_id,
        "disciplina": disciplina,
        "turma": turma,
        "data_aula": data_aula,
        "hora_inicio": hora_inicio,
        "hora_fim": hora_fim,
        "conteudo_objetivo": conteudo_objetivo,
        "local": local,
        "situacao": situacao,
        "observacoes": observacoes
    }


def _validar_filtros(filtros):
    if filtros is None:
        filtros = {}

    if not isinstance(filtros, dict):
        raise ClassServiceError(
            "Os filtros informados são inválidos."
        )

    filtros_validados = {}

    busca = _validar_texto(
        filtros.get("busca"),
        "busca",
        limite=150
    )

    if busca:
        filtros_validados["busca"] = busca

    turma = _validar_texto(
        filtros.get("turma"),
        "turma",
        limite=80
    )

    if turma:
        filtros_validados["turma"] = turma

    data_inicio = filtros.get("data_inicio")
    data_fim = filtros.get("data_fim")

    if data_inicio:
        data_inicio = _validar_data(data_inicio)
        filtros_validados["data_inicio"] = data_inicio

    if data_fim:
        data_fim = _validar_data(data_fim)
        filtros_validados["data_fim"] = data_fim

    if data_inicio and data_fim and data_inicio > data_fim:
        raise ClassServiceError(
            "A data inicial não pode ser posterior à data final."
        )

    professor_id = filtros.get("professor_id")

    if professor_id:
        filtros_validados["professor_id"] = _validar_id(
            professor_id,
            "professor"
        )

    situacao = filtros.get("situacao")

    if situacao:
        filtros_validados["situacao"] = _validar_situacao(
            situacao
        )

    return filtros_validados


def _validar_usuario(usuario_id):
    return _validar_id(
        usuario_id,
        "usuário responsável pela operação"
    )


# ============================================================
# PROFESSORES
# ============================================================

def listar_professores():
    try:
        return class_repository.listar_professores()

    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# LISTAGEM E CONSULTA
# ============================================================

def listar_aulas(filtros=None, professor_id=None):
    try:
        if professor_id is not None:
            professor_id = _validar_identificador(
                professor_id,
                "professor"
            )

            if isinstance(filtros, dict):
                filtros = dict(filtros)
                filtros.pop("professor_id", None)

        filtros_validados = _validar_filtros(filtros)

        return class_repository.listar_aulas(
            filtros=filtros_validados,
            professor_id=professor_id
        )

    except Exception as erro:
        _tratar_erro_repositorio(erro)


def buscar_aula(aula_id, professor_id=None):
    aula_id = _validar_identificador(
        aula_id,
        "aula"
    )

    if professor_id is not None:
        professor_id = _validar_identificador(
            professor_id,
            "professor"
        )

    try:
        aula = class_repository.buscar_aula_por_id(
            aula_id,
            professor_id=professor_id
        )

        if not aula:
            raise ClassServiceError(
                "Aula prática não encontrada."
            )

        return aula

    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# CADASTRO
# ============================================================

def cadastrar_aula(dados, criado_por):
    try:
        dados_validados = _validar_dados(dados)

        criado_por = _validar_usuario(criado_por)

        return class_repository.criar_aula(
            dados=dados_validados,
            criado_por=criado_por
        )

    except Exception as erro:
        _tratar_erro_repositorio(erro)


# ============================================================
# EDIÇÃO
# ============================================================

def editar_aula(
    aula_id,
    dados,
    atualizado_por,
    professor_id=None
):
    aula_id = _validar_identificador(
        aula_id,
        "aula"
    )

    if professor_id is not None:
        professor_id = _validar_identificador(
            professor_id,
            "professor"
        )

    try:
        aula = class_repository.buscar_aula_por_id(
            aula_id,
            professor_id=professor_id
        )

        if not aula:
            raise ClassServiceError(
                "Aula prática não encontrada."
            )

        dados_validados = _validar_dados(dados)

        if (
            professor_id is not None
            and dados_validados["professor_id"] != professor_id
        ):
            raise ClassServiceError(
                "Você não pode alterar o professor responsável por esta aula."
            )

        atualizado_por = _validar_usuario(atualizado_por)

        return class_repository.atualizar_aula(
            aula_id=aula_id,
            dados=dados_validados,
            atualizado_por=atualizado_por,
            professor_id=professor_id
        )

    except Exception as erro:
        _tratar_erro_repositorio(erro)

# ============================================================
# EXCLUSÃO
# ============================================================

def excluir_aula(aula_id, excluido_por, professor_id=None):
    aula_id = _validar_identificador(aula_id, "aula")
    excluido_por = _validar_usuario(excluido_por)

    if professor_id is not None:
        professor_id = _validar_identificador(professor_id, "professor")

    try:
        return class_repository.excluir_aula(
            aula_id=aula_id,
            excluido_por=excluido_por,
            professor_id=professor_id
        )
    except Exception as erro:
        _tratar_erro_repositorio(erro)
