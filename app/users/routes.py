# Desenvolvido por: Fábio Barbosa

from flask import Blueprint, jsonify, request, session, render_template, redirect, url_for, flash

from app.permissions import permission_required, possui_permissao, PERMISSOES
from app.users import service
from app.repositories import user_repository
from app.auth.permission_service import (
    listar_permissoes_usuario,
    conceder_permissao_usuario,
    revogar_permissao_usuario,
)

users_bp = Blueprint("users", __name__, url_prefix="/usuarios")


@users_bp.route("/painel")
@permission_required("usuarios.visualizar")
def painel():
    return render_template("users/index.html", usuarios=service.listar_usuarios(), pode_administrar=possui_permissao("usuarios.administrar"))


@users_bp.route("/")
@permission_required("usuarios.visualizar")
def listar():
    return jsonify({"usuarios": service.listar_usuarios()}), 200


@users_bp.route("/novo", methods=["GET", "POST"])
@permission_required("usuarios.administrar")
def novo():
    if request.method == "POST":
        try:
            service.criar_usuario(request.form, session["usuario_id"])
            flash("Usuário cadastrado com sucesso.", "sucesso")
            return redirect(url_for("users.painel"))
        except service.UserServiceError as erro:
            flash(str(erro), "erro")
    return render_template("users/form.html", usuario=None,
                           funcoes=service.FUNCOES_REFERENCIA)


@users_bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
@permission_required("usuarios.administrar")
def editar(usuario_id):
    usuario = user_repository.buscar_por_id(usuario_id)
    if not usuario:
        return "Usuário não encontrado.", 404
    if request.method == "POST":
        try:
            service.editar_usuario(usuario_id, request.form, session["usuario_id"])
            flash("Dados do usuário atualizados.", "sucesso")
            return redirect(url_for("users.painel"))
        except service.UserServiceError as erro:
            flash(str(erro), "erro")
            usuario = dict(usuario)
            usuario.update({
                "nome": request.form.get("nome", usuario["nome"]),
                "login": request.form.get("login", usuario["login"]),
                "funcao_referencia": request.form.get("funcao_referencia", usuario["funcao_referencia"]),
            })
    return render_template("users/form.html", usuario=usuario,
                           funcoes=service.FUNCOES_REFERENCIA)


@users_bp.route("/<int:usuario_id>/status", methods=["POST"])
@permission_required("usuarios.administrar")
def alterar_status(usuario_id):
    if usuario_id == session.get("usuario_id"):
        flash("Não é permitido bloquear ou desativar a própria conta.", "erro")
        return redirect(url_for("users.painel"))
    ativo_raw = request.form.get("ativo")
    if ativo_raw not in ("true", "false"):
        flash("Situação de conta inválida.", "erro")
        return redirect(url_for("users.painel"))
    ativo = ativo_raw == "true"
    try:
        service.alterar_status(usuario_id, ativo, session["usuario_id"])
        flash("Conta ativada." if ativo else "Conta bloqueada.", "sucesso")
    except service.UserServiceError as erro:
        flash(str(erro), "erro")
    return redirect(url_for("users.painel"))


@users_bp.route("/<int:usuario_id>/permissoes/gerenciar", methods=["GET"])
@permission_required("usuarios.administrar")
def pagina_permissoes(usuario_id):
    usuario = user_repository.buscar_por_id(usuario_id)
    if not usuario:
        return "Usuário não encontrado.", 404
    return render_template("users/permissions.html", usuario=usuario,
                           permissoes_disponiveis=user_repository.listar_permissoes_disponiveis())


@users_bp.route("/<int:usuario_id>/permissoes", methods=["GET"])
@permission_required("usuarios.administrar")
def listar_permissoes(usuario_id):
    if not user_repository.buscar_por_id(usuario_id):
        return jsonify({"erro": "Usuário não encontrado."}), 404
    return jsonify({"usuario_id": usuario_id,
                    "permissoes": listar_permissoes_usuario(usuario_id)}), 200


@users_bp.route("/<int:usuario_id>/permissoes", methods=["POST"])
@permission_required("usuarios.administrar")
def conceder_permissao(usuario_id):
    dados = request.get_json(silent=True) or request.form
    codigo = str(dados.get("codigo", "")).strip()
    if not codigo or codigo not in PERMISSOES:
        return jsonify({"erro": "Código de permissão inválido."}), 400
    if not user_repository.buscar_por_id(usuario_id):
        return jsonify({"erro": "Usuário não encontrado."}), 404
    resultado = conceder_permissao_usuario(usuario_id, codigo, session["usuario_id"])
    if not resultado:
        return jsonify({"erro": "Permissão já concedida ou inexistente no catálogo."}), 409
    return jsonify({"mensagem": "Permissão concedida."}), 201


@users_bp.route("/<int:usuario_id>/permissoes/<string:codigo>", methods=["DELETE"])
@permission_required("usuarios.administrar")
def revogar_permissao(usuario_id, codigo):
    if not user_repository.buscar_por_id(usuario_id):
        return jsonify({"erro": "Usuário não encontrado."}), 404
    if codigo not in PERMISSOES:
        return jsonify({"erro": "Código de permissão inválido."}), 400
    resultado = revogar_permissao_usuario(usuario_id, codigo, session["usuario_id"])
    if not resultado:
        return jsonify({"erro": "Permissão não encontrada ou não concedida."}), 404
    return jsonify({"mensagem": "Permissão revogada."}), 200
