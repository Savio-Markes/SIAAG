
# Desenvolvido por: Fábio Barbosa

from decimal import Decimal, InvalidOperation
import hmac
import secrets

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
from app.assets import service
from app.users.service import listar_usuarios


assets_bp = Blueprint("assets", __name__, url_prefix="/patrimonio")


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
    return {
        "codigo_tombamento": request.form.get(
            "codigo_tombamento", ""
        ).strip(),
        "nome": request.form.get("nome", "").strip(),
        "categoria": request.form.get("categoria", "").strip(),
        "modelo_descricao": request.form.get(
            "modelo_descricao", ""
        ).strip(),
        "data_aquisicao": request.form.get("data_aquisicao") or None,
        "localizacao": request.form.get("localizacao", "").strip(),
        "responsavel_id": request.form.get("responsavel_id") or None,
        "estado_conservacao": request.form.get(
            "estado_conservacao", ""
        ).strip(),
        "situacao": request.form.get("situacao", "").strip(),
        "observacoes": request.form.get("observacoes", "").strip(),
    }


def _usuarios_ativos():
    return [
        usuario
        for usuario in listar_usuarios()
        if usuario["ativo"]
    ]


def _converter_custo_para_centavos(valor):
    if not valor:
        return None

    try:
        valor = Decimal(valor.replace(",", "."))

        if valor < 0 or valor.as_tuple().exponent < -2:
            raise ValueError

        return int(valor * 100)

    except (InvalidOperation, ValueError):
        raise service.AssetServiceError(
            "Informe um custo válido, com até duas casas decimais."
        )


# =========================================================
# LISTAGEM DE PATRIMÔNIOS
# =========================================================

@assets_bp.route("/", methods=["GET"])
@permission_required("patrimonio.visualizar")
def index():
    try:
        patrimonios = service.listar_patrimonios()

        return render_template(
            "assets/list.html",
            patrimonios=patrimonios
        )

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")

        return render_template(
            "assets/list.html",
            patrimonios=[]
        )


# =========================================================
# CADASTRO DE PATRIMÔNIO
# =========================================================

@assets_bp.route("/novo", methods=["GET", "POST"])
@permission_required("patrimonio.registrar_manutencao")
def novo():
    if request.method == "POST":
        _validar_csrf()
    usuarios = _usuarios_ativos()
    patrimonio = None

    if request.method == "POST":
        patrimonio = _dados_formulario()

        try:
            service.cadastrar_patrimonio(patrimonio, session.get('usuario_id'))

            flash(
                "Patrimônio cadastrado com sucesso.",
                "success"
            )

            return redirect(url_for("assets.index"))

        except service.AssetServiceError as erro:
            flash(str(erro), "danger")

    return render_template(
        "assets/form.html",
        usuarios=usuarios,
        patrimonio=patrimonio,
        csrf_token=_csrf_token()
    )


# =========================================================
# DETALHES E HISTÓRICO DE MANUTENÇÕES
# =========================================================

@assets_bp.route("/<int:patrimonio_id>", methods=["GET"])
@permission_required("patrimonio.visualizar")
def detalhe(patrimonio_id):
    try:
        patrimonio = service.buscar_patrimonio(patrimonio_id)
        manutencoes = service.listar_manutencoes(patrimonio_id)

        return render_template(
            "assets/detail.html",
            patrimonio=patrimonio,
            manutencoes=manutencoes,
            possui_permissao=possui_permissao,
            csrf_token=_csrf_token()
        )

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")

        return redirect(url_for("assets.index"))


# =========================================================
# EXCLUSÃO DE PATRIMÔNIO
# =========================================================

@assets_bp.route(
    "/<int:patrimonio_id>/excluir",
    methods=["POST"]
)
@permission_required("patrimonio.excluir")
def excluir(patrimonio_id):
    _validar_csrf()
    try:
        service.excluir_patrimonio(patrimonio_id, session.get('usuario_id'))

        flash(
            "Patrimônio excluído com sucesso.",
            "success"
        )

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")

        return redirect(
            url_for(
                "assets.detalhe",
                patrimonio_id=patrimonio_id
            )
        )

    return redirect(url_for("assets.index"))


# =========================================================
# EDIÇÃO DE PATRIMÔNIO
# =========================================================

@assets_bp.route(
    "/<int:patrimonio_id>/editar",
    methods=["GET", "POST"]
)
@permission_required("patrimonio.registrar_manutencao")
def editar(patrimonio_id):
    if request.method == "POST":
        _validar_csrf()
    try:
        patrimonio = service.buscar_patrimonio(patrimonio_id)
        usuarios = _usuarios_ativos()

        if request.method == "POST":
            dados = _dados_formulario()

            service.atualizar_patrimonio(
                patrimonio_id,
                dados,
                session.get("usuario_id")
            )

            flash(
                "Patrimônio atualizado com sucesso.",
                "success"
            )

            return redirect(
                url_for(
                    "assets.detalhe",
                    patrimonio_id=patrimonio_id
                )
            )

        return render_template(
            "assets/form.html",
            patrimonio=patrimonio,
            usuarios=usuarios,
            csrf_token=_csrf_token()
        )

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")

        return redirect(
            url_for(
                "assets.detalhe",
                patrimonio_id=patrimonio_id
            )
        )


# =========================================================
# LISTAGEM GERAL DE MANUTENÇÕES
# =========================================================

@assets_bp.route("/manutencoes", methods=["GET"])
@permission_required("patrimonio.visualizar")
def listar_manutencoes_geral():
    try:
        manutencoes = service.listar_todas_manutencoes()

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")
        manutencoes = []

    return render_template(
        "manutencao/index.html",
        manutencoes=manutencoes,
        csrf_token=_csrf_token(),
        possui_permissao=possui_permissao
    )


# =========================================================
# CONSULTA, EDIÇÃO E EXCLUSÃO DE MANUTENÇÕES

@assets_bp.route("/manutencoes/<int:manutencao_id>/editar", methods=["GET", "POST"])
@permission_required("patrimonio.registrar_manutencao")
def editar_manutencao(manutencao_id):
    try:
        manutencao = service.buscar_manutencao(manutencao_id)
        if not manutencao:
            flash("Manutenção não encontrada.", "danger")
            return redirect(url_for("assets.listar_manutencoes_geral"))
        if request.method == "POST":
            _validar_csrf()
            dados = {
                "data_abertura": request.form.get("data_abertura", "").strip(),
                "tipo": request.form.get("tipo", "").strip(),
                "descricao": request.form.get("descricao", "").strip(),
                "responsavel_fornecedor": request.form.get("responsavel_fornecedor", "").strip(),
                "situacao": request.form.get("situacao", "").strip(),
                "data_conclusao": request.form.get("data_conclusao") or None,
                "proxima_revisao": request.form.get("proxima_revisao") or None,
                "custo_centavos": _converter_custo_para_centavos(request.form.get("custo", "").strip())
            }
            service.atualizar_manutencao(
                manutencao_id, manutencao["patrimonio_id"], dados,
                session.get("usuario_id")
            )
            flash("Manutenção atualizada com sucesso.", "success")
            return redirect(url_for("assets.detalhe", patrimonio_id=manutencao["patrimonio_id"]))
        return render_template(
            "manutencao/form.html", manutencao=manutencao,
            csrf_token=_csrf_token()
        )
    except service.AssetServiceError as erro:
        flash(str(erro), "danger")
        return redirect(url_for("assets.listar_manutencoes_geral"))


@assets_bp.route("/manutencoes/<int:manutencao_id>/excluir", methods=["POST"])
@permission_required("patrimonio.excluir")
def excluir_manutencao(manutencao_id):
    _validar_csrf()
    try:
        manutencao = service.buscar_manutencao(manutencao_id)
        if not manutencao:
            raise service.AssetServiceError("Manutenção não encontrada.")
        service.excluir_manutencao(
            manutencao_id, request.form.get("justificativa"),
            session.get("usuario_id")
        )
        flash("Manutenção excluída com sucesso.", "success")
        return redirect(url_for("assets.detalhe", patrimonio_id=manutencao["patrimonio_id"]))
    except service.AssetServiceError as erro:
        flash(str(erro), "danger")
        return redirect(url_for("assets.listar_manutencoes_geral"))




# =========================================================
# REGISTRO DE MANUTENÇÃO
# =========================================================

@assets_bp.route(
    "/<int:patrimonio_id>/manutencoes",
    methods=["POST"]
)
@permission_required("patrimonio.visualizar")
def cadastrar_manutencao(patrimonio_id):

    _validar_csrf()

    if not possui_permissao("patrimonio.registrar_manutencao"):
        return "Acesso não autorizado.", 403

    try:
        dados = {
            "data_abertura": request.form.get(
                "data_abertura", ""
            ).strip(),

            "tipo": request.form.get(
                "tipo", ""
            ).strip(),

            "descricao": request.form.get(
                "descricao", ""
            ).strip(),

            "responsavel_fornecedor": request.form.get(
                "responsavel_fornecedor", ""
            ).strip(),

            "situacao": request.form.get(
                "situacao", ""
            ).strip(),

            "data_conclusao": request.form.get(
                "data_conclusao"
            ) or None,

            "proxima_revisao": request.form.get(
                "proxima_revisao"
            ) or None,

            "custo_centavos": _converter_custo_para_centavos(
                request.form.get("custo", "").strip()
            )
        }

        service.cadastrar_manutencao(
            patrimonio_id,
            dados,
            session["usuario_id"]
        )

        flash(
            "Manutenção registrada com sucesso.",
            "success"
        )

    except service.AssetServiceError as erro:
        flash(str(erro), "danger")

    return redirect(
        url_for(
            "assets.detalhe",
            patrimonio_id=patrimonio_id
        )
    )
