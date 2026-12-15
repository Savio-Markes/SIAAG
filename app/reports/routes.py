
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import (
    Blueprint,
    render_template,
    flash,
    request
)

from app.permissions import permission_required, possui_permissao
from app.reports import service, audit_service
from app.repositories import user_repository, audit_repository


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/relatorios"
)


def _agora():
    return datetime.now(ZoneInfo("America/Sao_Paulo"))


@reports_bp.route("/")
@permission_required("relatorios.visualizar")
def index():
    return render_template(
        "reports/index.html",
        possui_permissao=possui_permissao
    )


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


@reports_bp.route("/historico-acessos")
@permission_required("auditoria.visualizar")
def historico_acessos():
    filtros = {
        "data_inicio": request.args.get("data_inicio", "").strip(),
        "data_fim": request.args.get("data_fim", "").strip(),
        "usuario": request.args.get("usuario", "").strip(),
        "modulo": request.args.get("modulo", "").strip(),
        "acao": request.args.get("acao", "").strip()
    }

    registros = []
    usuarios = []
    opcoes = {"modulos": [], "acoes": []}

    try:
        registros = audit_service.listar_logs(**filtros)
        usuarios = user_repository.listar_usuarios()
        opcoes = audit_repository.listar_opcoes_filtros()

    except audit_service.AuditServiceError as erro:
        flash(str(erro), "erro")

    except Exception:
        flash(
            "Não foi possível carregar os filtros da auditoria.",
            "erro"
        )

    return render_template(
        "reports/access_history.html",
        registros=registros,
        usuarios=usuarios,
        modulos=opcoes["modulos"],
        acoes=opcoes["acoes"],
        filtros=filtros,
        now=_agora()
    )
