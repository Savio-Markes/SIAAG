
# Desenvolvido por: Fábio Barbosa

from datetime import date

from app.repositories import research_repository


class ResearchServiceError(Exception):
    """Erros das regras de negócio do módulo Pesquisa."""
    pass


SITUACOES_PERMITIDAS = (
    "Planejamento",
    "Em andamento",
    "Concluída",
    "Suspensa"
)


# ============================================================
# VALIDAÇÕES
# ============================================================

def _texto(valor, campo, obrigatorio=False, limite=None):
    texto = str(valor or "").strip()

    if obrigatorio and not texto:
        raise ResearchServiceError(
            f"O campo {campo} é obrigatório."
        )

    if limite and len(texto) > limite:
        raise ResearchServiceError(
            f"O campo {campo} deve ter no máximo {limite} caracteres."
        )

    return texto or None


def _identificador(valor, campo):
    if valor in (None, ""):
        return None

    try:
        identificador = int(valor)
    except (TypeError, ValueError):
        raise ResearchServiceError(
            f"O identificador de {campo} é inválido."
        )

    if identificador <= 0:
        raise ResearchServiceError(
            f"O identificador de {campo} é inválido."
        )

    return identificador


def _data(valor, campo):
    if valor in (None, ""):
        return None

    if isinstance(valor, date):
        return valor

    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise ResearchServiceError(
            f"A data de {campo} é inválida."
        )


def _validar_dados(dados):
    if not isinstance(dados, dict):
        raise ResearchServiceError(
            "Os dados da pesquisa são inválidos."
        )

    titulo = _texto(
        dados.get("titulo"),
        "título",
        obrigatorio=True,
        limite=200
    )

    area_tema = _texto(
        dados.get("area_tema"),
        "área ou tema",
        limite=150
    )

    responsavel_id = _identificador(
        dados.get("responsavel_id"),
        "responsável"
    )

    inicio_em = _data(
        dados.get("inicio_em"),
        "início"
    )

    fim_em = _data(
        dados.get("fim_em"),
        "encerramento"
    )

    if inicio_em and fim_em and fim_em < inicio_em:
        raise ResearchServiceError(
            "A data de encerramento não pode ser anterior à data de início."
        )

    situacao = _texto(
        dados.get("situacao"),
        "situação",
        limite=50
    )

    if situacao and situacao not in SITUACOES_PERMITIDAS:
        raise ResearchServiceError(
            "A situação informada não é válida."
        )

    if responsavel_id:
        usuarios = research_repository.listar_usuarios_ativos()

        responsaveis_validos = {
            int(usuario["id"])
            for usuario in usuarios
        }

        if responsavel_id not in responsaveis_validos:
            raise ResearchServiceError(
                "O responsável selecionado não existe ou está inativo."
            )

    participantes_ids = dados.get("participantes_ids") or []
    if not isinstance(participantes_ids, (list, tuple)):
        raise ResearchServiceError("A lista de participantes é inválida.")
    participantes_validos = []
    for valor in participantes_ids:
        participante_id = _identificador(valor, "participante")
        if participante_id and participante_id not in participantes_validos:
            participantes_validos.append(participante_id)
    if participantes_validos:
        ids_ativos = {int(usuario["id"]) for usuario in research_repository.listar_usuarios_ativos()}
        if any(pid not in ids_ativos for pid in participantes_validos):
            raise ResearchServiceError("Um dos participantes não existe ou está inativo.")

    # O responsável já integra a equipe; não deve ser duplicado como participante.
    if responsavel_id:
        participantes_validos = [
            pid for pid in participantes_validos if pid != responsavel_id
        ]

    return {
        "titulo": titulo,
        "objetivo": _texto(dados.get("objetivo"), "objetivo"),
        "responsavel_id": responsavel_id,
        "area_tema": area_tema,
        "inicio_em": inicio_em,
        "fim_em": fim_em,
        "andamento": _texto(dados.get("andamento"), "andamento"),
        "situacao": situacao or "Planejamento",
        "referencias": _texto(dados.get("referencias"), "referências"),
        "participantes_ids": participantes_validos
    }


def _validar_id(projeto_id):
    try:
        projeto_id = int(projeto_id)
    except (TypeError, ValueError):
        raise ResearchServiceError(
            "Identificador do projeto inválido."
        )

    if projeto_id <= 0:
        raise ResearchServiceError(
            "Identificador do projeto inválido."
        )

    return projeto_id


# ============================================================
# CONSULTAS
# ============================================================

def listar_usuarios():
    try:
        return research_repository.listar_usuarios_ativos()
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível carregar os usuários."
        ) from erro


def listar_pesquisas(usuario_id, filtros=None):
    usuario_id = _validar_id(usuario_id)

    try:
        return research_repository.listar_projetos(
            usuario_id,
            filtros or {}
        )
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível carregar os projetos de pesquisa."
        ) from erro


def buscar_pesquisa(projeto_id, usuario_id):
    projeto_id = _validar_id(projeto_id)
    usuario_id = _validar_id(usuario_id)

    try:
        pesquisa = research_repository.buscar_projeto(
            projeto_id,
            usuario_id
        )

        if not pesquisa:
            raise ResearchServiceError(
                "Projeto não encontrado ou sem acesso autorizado."
            )

        return pesquisa

    except ResearchServiceError:
        raise
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível consultar o projeto."
        ) from erro


def listar_participantes(projeto_id):
    projeto_id = _validar_id(projeto_id)

    try:
        return research_repository.listar_participantes(
            projeto_id
        )
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível carregar os participantes."
        ) from erro


# ============================================================
# CADASTRO
# ============================================================

def cadastrar_pesquisa(dados, criado_por):
    try:
        dados_validados = _validar_dados(dados)

        participantes = [
            {"usuario_id": participante_id, "papel": "Participante"}
            for participante_id in dados_validados.pop("participantes_ids")
        ]
        return research_repository.criar_projeto(
            dados_validados,
            participantes,
            criado_por
        )

    except ResearchServiceError:
        raise
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível cadastrar o projeto de pesquisa."
        ) from erro


# ============================================================
# EDIÇÃO
# ============================================================

def editar_pesquisa(projeto_id, dados, atualizado_por):
    projeto_id = _validar_id(projeto_id)

    try:
        dados_validados = _validar_dados(dados)

        participantes = [
            {"usuario_id": participante_id, "papel": "Participante"}
            for participante_id in dados_validados.pop("participantes_ids")
        ]
        atualizado = research_repository.atualizar_projeto(
            projeto_id,
            dados_validados,
            participantes,
            atualizado_por
        )

        if not atualizado:
            raise ResearchServiceError(
                "Projeto não encontrado para atualização."
            )

        return True

    except ResearchServiceError:
        raise
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível atualizar o projeto de pesquisa."
        ) from erro



# ============================================================
# EXCLUSÃO
# ============================================================

MOTIVOS_EXCLUSAO = (
    "Cadastro duplicado",
    "Cadastro realizado por engano",
    "Informações incorretas",
    "Projeto cancelado",
    "Outro motivo"
)


def excluir_pesquisa(projeto_id, motivo, justificativa, excluido_por):
    projeto_id = _validar_id(projeto_id)
    motivo = _texto(motivo, "motivo da exclusão", obrigatorio=True, limite=80)
    justificativa = _texto(
        justificativa, "justificativa", obrigatorio=True, limite=1000
    )
    excluido_por = _validar_id(excluido_por)

    if motivo not in MOTIVOS_EXCLUSAO:
        raise ResearchServiceError("Selecione um motivo válido para a exclusão.")

    try:
        excluida = research_repository.excluir_projeto(
            projeto_id, motivo, justificativa, excluido_por
        )
        if not excluida:
            raise ResearchServiceError("Projeto de pesquisa não encontrado.")
        return True
    except ResearchServiceError:
        raise
    except Exception as erro:
        raise ResearchServiceError(
            "Não foi possível excluir o projeto de pesquisa."
        ) from erro
