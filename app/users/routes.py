from flask import Blueprint, jsonify, request, session, render_template, redirect, url_for, flash, abort
from psycopg.errors import UniqueViolation

from app.permissions import permission_required, possui_permissao, PERMISSOES
from app.users.service import (
    listar_usuarios, obter_usuario, validar_dados,
    cadastrar_usuario, editar_usuario, alterar_status
)
from app.auth.permission_service import (
    listar_permissoes_usuario, conceder_permissao_usuario,
    revogar_permissao_usuario
)


users_bp = Blueprint("users", __name__, url_prefix="/usuarios")


@users_bp.route("/painel", methods=["GET"])
@permission_required("usuarios.visualizar")
def painel():
    return render_template(
        "users/index.html",
        pode_administrar=possui_permissao("usuarios.administrar")
    )


@users_bp.route("/", methods=["GET"])
@permission_required("usuarios.visualizar")
def listar():
    return jsonify({"usuarios": listar_usuarios()}), 200


@users_bp.route("/novo", methods=["GET", "POST"])
@permission_required("usuarios.administrar")
def novo():
    if request.method == "POST":
        dados, erro = validar_dados(
            request.form.get("nome"), request.form.get("login"),
            request.form.get("funcao_referencia"), request.form.get("senha"),
            exigir_senha=True
        )
        if erro:
            flash(erro, "erro")
            return render_template("users/form.html", usuario=None, valores=request.form), 400
        try:
            _, erro = cadastrar_usuario(dados, session["usuario_id"])
        except UniqueViolation:
            flash("Este login já está em uso.", "erro")
            return render_template("users/form.html", usuario=None, valores=request.form), 409
        if erro:
            flash(erro, "erro")
            return render_template("users/form.html", usuario=None, valores=request.form), 400
        flash("Usuário cadastrado com sucesso.", "sucesso")
        return redirect(url_for("users.painel"))
    return render_template("users/form.html", usuario=None, valores={})


@users_bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
@permission_required("usuarios.administrar")
def editar(usuario_id):
    usuario = obter_usuario(usuario_id)
    if not usuario:
        abort(404)
    if request.method == "POST":
        dados, erro = validar_dados(
            request.form.get("nome"), request.form.get("login"),
            request.form.get("funcao_referencia"), request.form.get("senha")
        )
        if erro:
            flash(erro, "erro")
            return render_template("users/form.html", usuario=usuario, valores=request.form), 400
        try:
            sucesso, erro = editar_usuario(usuario_id, dados, session["usuario_id"])
        except UniqueViolation:
            sucesso, erro = False, "Este login já está em uso."
        if not sucesso:
            flash(erro or "Não foi possível atualizar o usuário.", "erro")
            return render_template("users/form.html", usuario=usuario, valores=request.form), 409
        flash("Usuário atualizado com sucesso.", "sucesso")
        return redirect(url_for("users.painel"))
    return render_template("users/form.html", usuario=usuario, valores={})


@users_bp.route("/<int:usuario_id>/status", methods=["POST"])
@permission_required("usuarios.administrar")
def alterar_situacao(usuario_id):
    if usuario_id == session["usuario_id"]:
        return jsonify({"erro": "Não é permitido bloquear a própria conta."}), 400
    dados = request.get_json(silent=True) or {}
    ativo = dados.get("ativo")
    if not isinstance(ativo, bool):
        return jsonify({"erro": "Informe a situação desejada."}), 400
    if not alterar_status(usuario_id, ativo, session["usuario_id"]):
        abort(404)
    return jsonify({"mensagem": "Situação atualizada com sucesso."}), 200


@users_bp.route("/<int:usuario_id>/permissoes/gerenciar", methods=["GET"])
@permission_required("usuarios.administrar")
def painel_permissoes(usuario_id):
    usuario = obter_usuario(usuario_id)
    if not usuario:
        abort(404)
    return render_template(
        "users/permissions.html",
        usuario=usuario,
        usuario_id=usuario_id,
        permissoes_disponiveis=sorted(PERMISSOES),
        pode_editar=(usuario_id != session["usuario_id"])
    )


@users_bp.route("/<int:usuario_id>/permissoes", methods=["GET"])
@permission_required("usuarios.administrar")
def listar_permissoes(usuario_id):
    if not obter_usuario(usuario_id):
        abort(404)
    return jsonify({
        "usuario_id": usuario_id,
        "permissoes": listar_permissoes_usuario(usuario_id)
    }), 200


@users_bp.route("/<int:usuario_id>/permissoes", methods=["POST"])
@permission_required("usuarios.administrar")
def conceder_permissao(usuario_id):
    if usuario_id == session["usuario_id"]:
        return jsonify({"erro": "Não é permitido conceder permissões à própria conta."}), 403
    if not obter_usuario(usuario_id):
        abort(404)
    dados = request.get_json(silent=True) or {}
    codigo = str(dados.get("codigo", "")).strip()
    if codigo not in PERMISSOES:
        return jsonify({"erro": "Permissão inválida."}), 400
    resultado = conceder_permissao_usuario(usuario_id, codigo, session["usuario_id"])
    if not resultado:
        return jsonify({"erro": "Permissão já concedida ou indisponível no banco."}), 409
    return jsonify({"mensagem": "Permissão concedida com sucesso."}), 201


@users_bp.route("/<int:usuario_id>/permissoes/<string:codigo>", methods=["DELETE"])
@permission_required("usuarios.administrar")
def revogar_permissao(usuario_id, codigo):
    if usuario_id == session["usuario_id"]:
        return jsonify({"erro": "Não é permitido alterar as próprias permissões."}), 403
    if not obter_usuario(usuario_id):
        abort(404)
    if codigo not in PERMISSOES:
        return jsonify({"erro": "Permissão inválida."}), 400
    resultado = revogar_permissao_usuario(usuario_id, codigo, session["usuario_id"])
    if not resultado:
        return jsonify({"erro": "Permissão não encontrada."}), 404
    return jsonify({"mensagem": "Permissão revogada com sucesso."}), 200
