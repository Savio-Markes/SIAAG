# Desenvolvido por: Fábio Barbosa

from flask import Blueprint, render_template, request, flash

from app.decorators import login_required
from app.permissions import permission_required

from app.reports.service import (
    gerar_relatorio,
    listar_tipos_relatorios,
    ReportServiceError
)

from app.reports.audit_service import (
    listar_logs,
    AuditServiceError
)


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/relatorios"
)


# ==========================================================
# RELATÓRIOS GERAIS
# ==========================================================

@reports_bp.route("/", methods=["GET"])
@login_required
@permission_required("relatorios.visualizar")
def index():

    tipos = listar_tipos_relatorios()

    tipo = request.args.get("tipo", "").strip()
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    relatorio = None

    if tipo:
        try:
            relatorio = gerar_relatorio(
                tipo,
                data_inicio or None,
                data_fim or None
            )

        except ReportServiceError as erro:
            flash(str(erro), "danger")

    return render_template(
        "reports/index.html",
        tipos=tipos,
        relatorio=relatorio,
        tipo_selecionado=tipo,
        data_inicio=data_inicio,
        data_fim=data_fim
    )


# ==========================================================
# AUDITORIA - HISTÓRICO DE ACESSOS
# ==========================================================

@reports_bp.route("/acessos", methods=["GET"])
@login_required
@permission_required("auditoria.visualizar")
def acessos():

    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()
    usuario = request.args.get("usuario", "").strip()
    modulo = request.args.get("modulo", "").strip()
    acao = request.args.get("acao", "").strip()

    logs = []

    try:

        if usuario and not usuario.isdigit():
            raise AuditServiceError(
                "Informe um ID de usuário válido."
            )

        logs = listar_logs(
            data_inicio=data_inicio or None,
            data_fim=data_fim or None,
            usuario=usuario or None,
            modulo=modulo or None,
            acao=acao or None
        )

    except AuditServiceError as erro:
        flash(str(erro), "danger")

    return render_template(
        "auditoria/index.html",
        logs=logs,
        data_inicio=data_inicio,
        data_fim=data_fim,
        usuario=usuario,
        modulo=modulo,
        acao=acao
    )