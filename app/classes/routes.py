
# Desenvolvido por: Fábio Barbosa

import secrets
import hmac

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    abort
)

from app.permissions import permission_required, possui_permissao
from app.classes import service


class_bp = Blueprint(
    "classes",
    __name__,
    url_prefix="/aulas-praticas"
)


# ============================================================
# PROTEÇÃO CSRF
# ============================================================

def _obter_token_csrf():
    """Gera e mantém um token CSRF associado à sessão."""

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    return session["csrf_token"]


def _validar_token_csrf():
    """Valida o token enviado pelo formulário."""

    token_formulario = request.form.get("csrf_token", "")
    token_sessao = session.get("csrf_token", "")

    if not token_formulario or not token_sessao:
        abort(400, description="Token de segurança ausente ou inválido.")

    if not hmac.compare_digest(token_formulario, token_sessao):
        abort(400, description="Falha na validação de segurança.")


# ============================================================
# CONTROLE DE ESCOPO
# ============================================================

def _obter_professor_id():
    """
    Retorna o identificador do professor quando o usuário
    autenticado possui a função de referência Professor.

    Outros usuários continuam sujeitos às permissões individuais.
    """

    if session.get("funcao_referencia") == "Professor":
        return session.get("usuario_id")

    return None


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _obter_dados_formulario():
    """Obtém e organiza os dados enviados pelo formulário."""

    return {
        "titulo": request.form.get("titulo"),
        "professor_id": request.form.get("professor_id"),
        "disciplina": request.form.get("disciplina"),
        "turma": request.form.get("turma"),
        "data_aula": request.form.get("data_aula"),
        "hora_inicio": request.form.get("hora_inicio"),
        "hora_fim": request.form.get("hora_fim"),
        "conteudo_objetivo": request.form.get("conteudo_objetivo"),
        "local": request.form.get("local"),
        "situacao": request.form.get("situacao") or "Planejada",
        "observacoes": request.form.get("observacoes")
    }


def _carregar_formulario(aula=None, dados=None):
    """Carrega os dados necessários para o formulário."""

    professores = service.listar_professores()

    return {
        "aula": dados if dados is not None else aula,
        "professores": professores,
        "csrf_token": _obter_token_csrf()
    }


# ============================================================
# LISTAGEM
# ============================================================

@class_bp.route("/", methods=["GET"])
@permission_required("aulas.visualizar")
def index():

    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "data_inicio": request.args.get("data_inicio", "").strip(),
        "data_fim": request.args.get("data_fim", "").strip(),
        "turma": request.args.get("turma", "").strip(),
        "professor_id": request.args.get("professor_id", "").strip(),
        "situacao": request.args.get("situacao", "").strip()
    }

    professor_id = _obter_professor_id()

    try:
        aulas = service.listar_aulas(
            filtros=filtros,
            professor_id=professor_id
        )

        professores = service.listar_professores()

    except service.ClassServiceError as erro:
        flash(str(erro), "erro")
        aulas = []
        professores = []

    return render_template(
        "classes/list.html",
        aulas=aulas,
        professores=professores,
        pode_registrar=possui_permissao("aulas.registrar"),
        csrf_token=_obter_token_csrf()
    )


# ============================================================
# CADASTRO
# ============================================================

@class_bp.route("/nova", methods=["GET", "POST"])
@permission_required("aulas.registrar")
def nova():

    if request.method == "POST":

        _validar_token_csrf()
        dados = _obter_dados_formulario()

        try:
            aula_id = service.cadastrar_aula(
                dados=dados,
                criado_por=session.get("usuario_id")
            )

            flash(
                "Aula prática cadastrada com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for("classes.detalhe", id=aula_id)
            )

        except service.ClassServiceError as erro:
            flash(str(erro), "erro")

            try:
                return render_template(
                    "classes/form.html",
                    **_carregar_formulario(dados=dados)
                )

            except service.ClassServiceError as erro_formulario:
                flash(str(erro_formulario), "erro")
                return redirect(url_for("classes.index"))

    try:
        return render_template(
            "classes/form.html",
            **_carregar_formulario()
        )

    except service.ClassServiceError as erro:
        flash(str(erro), "erro")
        return redirect(url_for("classes.index"))


# ============================================================
# DETALHES
# ============================================================

@class_bp.route("/<int:id>", methods=["GET"])
@permission_required("aulas.visualizar")
def detalhe(id):

    try:
        aula = service.buscar_aula(
            id,
            professor_id=_obter_professor_id()
        )

        return render_template(
            "classes/detail.html",
            aula=aula,
            professor_nome=aula.get("professor_nome"),
            pode_editar=possui_permissao("aulas.registrar"),
            csrf_token=_obter_token_csrf()
        )

    except service.ClassServiceError as erro:
        flash(str(erro), "erro")
        return redirect(url_for("classes.index"))


# ============================================================
# EDIÇÃO
# ============================================================

@class_bp.route("/<int:id>/editar", methods=["GET", "POST"])
@permission_required("aulas.registrar")
def editar(id):

    professor_id = _obter_professor_id()

    try:
        aula = service.buscar_aula(
            id,
            professor_id=professor_id
        )

        if request.method == "POST":

            _validar_token_csrf()
            dados = _obter_dados_formulario()

            service.editar_aula(
                aula_id=id,
                dados=dados,
                atualizado_por=session.get("usuario_id"),
                professor_id=professor_id
            )

            flash(
                "Aula prática atualizada com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for("classes.detalhe", id=id)
            )

        return render_template(
            "classes/form.html",
            **_carregar_formulario(aula)
        )

    except service.ClassServiceError as erro:
        flash(str(erro), "erro")
        if request.method == "POST" and "aula" in locals():
            try:
                return render_template(
                    "classes/form.html",
                    **_carregar_formulario(
                        aula=aula,
                        dados=dados if "dados" in locals() else None
                    )
                )
            except service.ClassServiceError as erro_formulario:
                flash(str(erro_formulario), "erro")
        return redirect(url_for("classes.index"))

# ============================================================
# EXCLUSÃO
# ============================================================

@class_bp.route("/<int:id>/excluir", methods=["POST"])
@permission_required("aulas.registrar")
def excluir(id):
    _validar_token_csrf()

    try:
        service.excluir_aula(
            aula_id=id,
            excluido_por=session.get("usuario_id"),
            professor_id=_obter_professor_id()
        )
        flash("Aula prática excluída com sucesso.", "sucesso")

    except service.ClassServiceError as erro:
        flash(str(erro), "erro")

    return redirect(url_for("classes.index"))
