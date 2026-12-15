
# Desenvolvido por: Fábio Barbosa

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from app.permissions import permission_required
from app.research import service


pesquisas_bp = Blueprint(
    "pesquisas",
    __name__,
    url_prefix="/pesquisas"
)


# ============================================================
# LISTAGEM
# ============================================================

@pesquisas_bp.route("/", methods=["GET"])
@permission_required("pesquisa.visualizar")
def index():

    usuario_id = session.get("usuario_id")

    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "situacao": request.args.get("situacao", "").strip()
    }

    try:
        pesquisas = service.listar_pesquisas(
            usuario_id,
            filtros
        )

        return render_template(
            "research/list.html",
            pesquisas=pesquisas
        )

    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")

        return render_template(
            "research/list.html",
            pesquisas=[]
        )


# ============================================================
# CADASTRO
# ============================================================

@pesquisas_bp.route("/nova", methods=["GET", "POST"])
@permission_required("pesquisa.registrar")
def nova():

    if request.method == "POST":

        dados = {
            "titulo": request.form.get("titulo"),
            "area_tema": request.form.get("area_tema"),
            "responsavel_id": (
                request.form.get("responsavel_id")
                or session.get("usuario_id")
            ),
            "inicio_em": request.form.get("inicio_em"),
            "fim_em": request.form.get("fim_em"),
            "situacao": request.form.get("situacao"),
            "objetivo": request.form.get("objetivo"),
            "andamento": request.form.get("andamento"),
            "referencias": request.form.get("referencias")
        }

        try:
            service.cadastrar_pesquisa(dados)

            flash(
                "Projeto de pesquisa cadastrado com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for("pesquisas.index")
            )

        except service.ResearchServiceError as erro:
            flash(str(erro), "erro")

    try:
        responsaveis = service.listar_usuarios()

        return render_template(
            "research/detail.html",
            pesquisa=None,
            responsaveis=responsaveis
        )

    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")

        return redirect(
            url_for("pesquisas.index")
        )


# ============================================================
# EDIÇÃO
# ============================================================

@pesquisas_bp.route("/<int:id>/editar", methods=["GET", "POST"])
@permission_required("pesquisa.registrar")
def editar(id):

    usuario_id = session.get("usuario_id")

    try:
        pesquisa = service.buscar_pesquisa(
            id,
            usuario_id
        )

        if request.method == "POST":

            dados = {
                "titulo": request.form.get("titulo"),
                "area_tema": request.form.get("area_tema"),
                "responsavel_id": (
                    request.form.get("responsavel_id")
                    or usuario_id
                ),
                "inicio_em": request.form.get("inicio_em"),
                "fim_em": request.form.get("fim_em"),
                "situacao": request.form.get("situacao"),
                "objetivo": request.form.get("objetivo"),
                "andamento": request.form.get("andamento"),
                "referencias": request.form.get("referencias")
            }

            service.editar_pesquisa(
                id,
                dados
            )

            flash(
                "Projeto de pesquisa atualizado com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for("pesquisas.index")
            )

        responsaveis = service.listar_usuarios()

        return render_template(
            "research/detail.html",
            pesquisa=pesquisa,
            responsaveis=responsaveis
        )

    except service.ResearchServiceError as erro:
        flash(str(erro), "erro")

        return redirect(
            url_for("pesquisas.index")
        )
