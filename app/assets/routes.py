
# Desenvolvido por: Fábio Barbosa

from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.permissions import permission_required
from app.assets import service
from app.users.service import listar_usuarios


assets_bp = Blueprint("assets", __name__, url_prefix="/patrimonio")


def _dados_formulario():
    return {
        "codigo_tombamento": request.form.get("codigo_tombamento", "").strip(),
        "nome": request.form.get("nome", "").strip(),
        "categoria": request.form.get("categoria", "").strip(),
        "modelo_descricao": request.form.get("modelo_descricao", "").strip(),
        "data_aquisicao": request.form.get("data_aquisicao") or None,
        "localizacao": request.form.get("localizacao", "").strip(),
        "responsavel_id": request.form.get("responsavel_id") or None,
        "estado_conservacao": request.form.get("estado_conservacao", "").strip(),
        "situacao": request.form.get("situacao", "").strip(),
        "observacoes": request.form.get("observacoes", "").strip(),
    }


def _usuarios_ativos():
    return [usuario for usuario in listar_usuarios() if usuario["ativo"]]


@assets_bp.route("/", methods=["GET"])
@permission_required("patrimonio.visualizar")
def index():
    patrimonios = service.listar_patrimonios()
    return render_template("assets/list.html", patrimonios=patrimonios)


@assets_bp.route("/novo", methods=["GET", "POST"])
@permission_required("patrimonio.registrar_manutencao")
def novo():
    usuarios = _usuarios_ativos()

    if request.method == "POST":
        try:
            service.cadastrar_patrimonio(_dados_formulario())
            flash("Patrimônio cadastrado com sucesso.", "success")
            return redirect(url_for("assets.index"))

        except service.AssetServiceError as erro:
            flash(str(erro), "danger")

    return render_template("assets/form.html", usuarios=usuarios)


@assets_bp.route("/<int:patrimonio_id>", methods=["GET"])
@permission_required("patrimonio.visualizar")
def detalhe(patrimonio_id):
    patrimonio = service.buscar_patrimonio(patrimonio_id)

    return render_template(
        "assets/detail.html",
        patrimonio=patrimonio
    )


@assets_bp.route("/<int:patrimonio_id>/editar", methods=["GET", "POST"])
@permission_required("patrimonio.registrar_manutencao")
def editar(patrimonio_id):
    patrimonio = service.buscar_patrimonio(patrimonio_id)
    usuarios = _usuarios_ativos()

    if request.method == "POST":
        try:
            service.atualizar_patrimonio(
                patrimonio_id,
                _dados_formulario()
            )
            flash("Patrimônio atualizado com sucesso.", "success")
            return redirect(
                url_for("assets.detalhe", patrimonio_id=patrimonio_id)
            )

        except service.AssetServiceError as erro:
            flash(str(erro), "danger")

    return render_template(
        "assets/form.html",
        patrimonio=patrimonio,
        usuarios=usuarios
    )
