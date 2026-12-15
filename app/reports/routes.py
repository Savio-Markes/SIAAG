from datetime import datetime
from zoneinfo import ZoneInfo

from flask import (
    Blueprint,
    render_template,
    flash
)

from app.permissions import permission_required
from app.reports import service


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/relatorios"
)


def _agora():
    return datetime.now(
        ZoneInfo("America/Sao_Paulo")
    )


# ==================================================
# PAINEL DE RELATÓRIOS
# ==================================================

@reports_bp.route("/")
@permission_required("relatorios.visualizar")
def index():

    return render_template(
        "reports/index.html"
    )


# ==================================================
# RELATÓRIO DE ATIVIDADES
# ==================================================

@reports_bp.route("/atividades")
@permission_required("relatorios.visualizar")
def atividades():

    try:
        registros = service.listar_atividades()

    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []

    campos = [
        {"key": "titulo", "label": "Atividade"},
        {"key": "tipo", "label": "Tipo"},
        {"key": "inicio_em", "label": "Data"},
        {"key": "responsavel_nome", "label": "Responsável"},
        {"key": "area_cultura_local", "label": "Área/local"},
        {"key": "situacao", "label": "Situação"}
    ]

    return render_template(
        "reports/activities.html",
        atividades=registros,
        campos_atividades=campos,
        now=_agora()
    )


# ==================================================
# RELATÓRIO DE ESTOQUE
# ==================================================

@reports_bp.route("/estoque")
@permission_required("relatorios.visualizar")
def estoque():

    try:
        dados = service.obter_relatorio_estoque()

    except service.ReportServiceError as erro:
        flash(str(erro), "erro")

        dados = {
            "produtos": [],
            "produtos_baixo": 0,
            "produtos_zerados": 0
        }

    campos = [
        {"key": "nome", "label": "Produto"},
        {"key": "categoria_nome", "label": "Categoria"},
        {"key": "quantidade_atual", "label": "Saldo"},
        {"key": "unidade", "label": "Unidade"},
        {"key": "estoque_minimo", "label": "Mínimo"},
        {"key": "ativo", "label": "Ativo"}
    ]

    return render_template(
        "reports/inventory.html",
        produtos=dados["produtos"],
        produtos_baixo=dados["produtos_baixo"],
        produtos_zerados=dados["produtos_zerados"],
        campos_produtos=campos,
        now=_agora()
    )


# ==================================================
# HISTÓRICO DE ACESSOS
# ==================================================

@reports_bp.route("/historico-acessos")
@permission_required("auditoria.visualizar")
def historico_acessos():

    try:
        registros = service.listar_historico_acessos()

    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []

    campos = [
        {"key": "nome_usuario", "label": "Usuário"},
        {"key": "data_hora", "label": "Data e hora"},
        {"key": "modulo", "label": "Módulo"},
        {"key": "acao", "label": "Ação"},
        {"key": "entidade", "label": "Registro"},
        {"key": "registro_id", "label": "ID"},
        {"key": "resultado", "label": "Resultado"}
    ]

    return render_template(
        "reports/access_history.html",
        registros=registros,
        campos_registros=campos,
        now=_agora()
    )