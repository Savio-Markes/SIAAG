# Desenvolvido por: Fábio Barbosa

import hmac
import secrets

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, abort
)

from app.permissions import permission_required, possui_permissao
from app.research import service


pesquisas_bp = Blueprint("pesquisas", __name__, url_prefix="/pesquisas")


def _csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def _validar_csrf():
    enviado = request.form.get("csrf_token", "")
    salvo = session.get("csrf_token", "")
    if not enviado or not salvo or not hmac.compare_digest(enviado, salvo):
        abort(400, description="Token de segurança ausente ou inválido.")


def _dados_formulario():
    dados = {
        "titulo": request.form.get("titulo"),
        "area_tema": request.form.get("area_tema"),
        "responsavel_id": request.form.get("responsavel_id") or session.get("usuario_id"),
        "inicio_em": request.form.get("inicio_em"),
        "fim_em": request.form.get("fim_em"),
        "situacao": request.form.get("situacao"),
        "objetivo": request.form.get("objetivo"),
        "andamento": request.form.get("andamento"),
        "referencias": request.form.get("referencias"),
        "participantes_ids": request.form.getlist("participantes_ids")
    }

    # Quem cadastra o projeto também deve conseguir consultá-lo,
    # mesmo quando indicar outra pessoa como responsável.
    usuario_atual = session.get("usuario_id")
    responsavel = request.form.get("responsavel_id") or usuario_atual
    participantes = request.form.getlist("participantes_ids")
    if usuario_atual and str(usuario_atual) != str(responsavel):
        participantes.append(str(usuario_atual))
    dados["participantes_ids"] = participantes
    return dados


def _contexto_formulario(pesquisa=None, participantes_ids=None):
    return {
        "pesquisa": pesquisa,
        "responsaveis": service.listar_usuarios(),
        "participantes_ids": participantes_ids or [],
        "csrf_token": _csrf_token()
    }


@pesquisas_bp.route("/", methods=["GET"])
@permission_required("pesquisa.visualizar")
def index():
    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "situacao": request.args.get("situacao", "").strip()
    }
    try:
        pesquisas = service.listar_pesquisas(session.get("usuario_id"), filtros)
    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")
        pesquisas = []
    return render_template(
        "research/list.html",
        pesquisas=pesquisas,
        filtros=filtros,
        pode_registrar=possui_permissao("pesquisa.registrar")
    )


@pesquisas_bp.route("/nova", methods=["GET", "POST"])
@permission_required("pesquisa.registrar")
def nova():
    if request.method == "GET":
        try:
            return render_template("research/form.html", **_contexto_formulario())
        except service.ResearchServiceError as erro:
            flash(str(erro), "erro")
            return redirect(url_for("pesquisas.index"))

    _validar_csrf()
    dados = _dados_formulario()
    try:
        projeto_id = service.cadastrar_pesquisa(dados, session.get('usuario_id'))
        flash("Projeto de pesquisa cadastrado com sucesso.", "sucesso")
        return redirect(url_for("pesquisas.detalhe", id=projeto_id))
    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")
        try:
            return render_template(
                "research/form.html",
                **_contexto_formulario(participantes_ids=dados["participantes_ids"]),
                dados=dados
            )
        except service.ResearchServiceError:
            return redirect(url_for("pesquisas.index"))


@pesquisas_bp.route("/<int:id>", methods=["GET"])
@permission_required("pesquisa.visualizar")
def detalhe(id):
    try:
        pesquisa = service.buscar_pesquisa(id, session.get("usuario_id"))
        participantes = service.listar_participantes(id)
        return render_template(
            "research/detail.html",
            pesquisa=pesquisa,
            participantes=participantes,
            pode_editar=possui_permissao("pesquisa.registrar"),
            motivos_exclusao=service.MOTIVOS_EXCLUSAO,
            csrf_token=_csrf_token()
        )
    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")
        return redirect(url_for("pesquisas.index"))


@pesquisas_bp.route("/<int:id>/editar", methods=["GET", "POST"])
@permission_required("pesquisa.registrar")
def editar(id):
    usuario_id = session.get("usuario_id")
    try:
        pesquisa = service.buscar_pesquisa(id, usuario_id)
        if request.method == "GET":
            participantes = service.listar_participantes(id)
            selecionados = [str(p["usuario_id"]) for p in participantes if p.get("usuario_id")]
            return render_template(
                "research/form.html",
                **_contexto_formulario(pesquisa, selecionados)
            )

        _validar_csrf()
        dados = _dados_formulario()
        service.editar_pesquisa(id, dados, usuario_id)
        flash("Projeto de pesquisa atualizado com sucesso.", "sucesso")
        return redirect(url_for("pesquisas.detalhe", id=id))
    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")
        # Se o projeto não foi localizado ou o usuário não tem vínculo,
        # não renderiza um formulário vazio nem revela dados do registro.
        if "pesquisa" not in locals():
            return redirect(url_for("pesquisas.index"))
        try:
            participantes_ids = dados.get("participantes_ids", []) if "dados" in locals() else []
            return render_template(
                "research/form.html",
                **_contexto_formulario(pesquisa, participantes_ids),
                dados=dados if "dados" in locals() else {}
            )
        except service.ResearchServiceError:
            return redirect(url_for("pesquisas.index"))



@pesquisas_bp.route("/<int:id>/excluir", methods=["POST"])
@permission_required("pesquisa.registrar")
def excluir(id):
    _validar_csrf()
    usuario_id = session.get("usuario_id")

    try:
        # Confirma que o usuário possui vínculo com este projeto.
        service.buscar_pesquisa(id, usuario_id)
        service.excluir_pesquisa(
            id,
            request.form.get("motivo"),
            request.form.get("justificativa"),
            usuario_id
        )
        flash("Projeto de pesquisa excluído com sucesso.", "sucesso")
        return redirect(url_for("pesquisas.index"))
    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")
        return redirect(url_for("pesquisas.detalhe", id=id))
