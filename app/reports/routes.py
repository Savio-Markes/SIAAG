
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import (
    Blueprint,
    render_template,
    flash,
    request,
    session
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
@permission_required("atividades.visualizar")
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
@permission_required("estoque.visualizar")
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

def _render_relatorio_modulo(titulo, descricao, registros, campos):
    return render_template(
        "reports/module.html",
        titulo_relatorio=titulo,
        titulo=titulo,
        descricao=descricao,
        registros=registros,
        campos=campos,
        now=_agora()
    )


@reports_bp.route("/animais")
@permission_required("relatorios.visualizar")
@permission_required("animais.visualizar")
def animais():
    try:
        registros = service.listar_animais()
    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []
    return _render_relatorio_modulo(
        "Relatório de animais",
        "Cadastro, identificação, situação e localização dos animais.",
        registros,
        [
            {"key": "identificacao", "label": "Identificação"},
            {"key": "nome", "label": "Nome"},
            {"key": "especie", "label": "Espécie"},
            {"key": "raca", "label": "Raça"},
            {"key": "situacao", "label": "Situação"},
            {"key": "localizacao", "label": "Localização"},
            {"key": "ativo", "label": "Ativo"}
        ]
    )


@reports_bp.route("/veterinaria")
@permission_required("relatorios.visualizar")
@permission_required("veterinaria.consultar_historico")
def veterinaria():
    try:
        registros = service.listar_atendimentos_veterinarios()
    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []
    return _render_relatorio_modulo(
        "Relatório veterinário",
        "Atendimentos, animais acompanhados, responsáveis e retornos.",
        registros,
        [
            {"key": "data_hora", "label": "Data"},
            {"key": "identificacao", "label": "Identificação"},
            {"key": "animal_nome", "label": "Animal"},
            {"key": "motivo", "label": "Motivo"},
            {"key": "procedimento", "label": "Procedimento"},
            {"key": "responsavel_nome", "label": "Responsável"},
            {"key": "data_retorno", "label": "Retorno"}
        ]
    )


@reports_bp.route("/aulas-praticas")
@permission_required("relatorios.visualizar")
@permission_required("aulas.visualizar")
def aulas_praticas():
    try:
        registros = service.listar_aulas_praticas(
            professor_id=(session.get("usuario_id") if session.get("funcao_referencia") == "Professor" else None)
        )
    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []
    return _render_relatorio_modulo(
        "Relatório de aulas práticas",
        "Aulas, disciplinas, turmas, professores e horários registrados.",
        registros,
        [
            {"key": "titulo", "label": "Aula"},
            {"key": "disciplina", "label": "Disciplina"},
            {"key": "turma", "label": "Turma"},
            {"key": "data_aula", "label": "Data"},
            {"key": "hora_inicio", "label": "Início"},
            {"key": "hora_fim", "label": "Término"},
            {"key": "professor_nome", "label": "Professor"},
            {"key": "situacao", "label": "Situação"}
        ]
    )


@reports_bp.route("/pesquisa")
@permission_required("relatorios.visualizar")
@permission_required("pesquisa.visualizar")
def pesquisa():
    try:
        registros = service.listar_pesquisas(session.get("usuario_id"), {})
    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []
    return _render_relatorio_modulo(
        "Relatório de pesquisa",
        "Projetos, áreas temáticas, responsáveis e participação.",
        registros,
        [
            {"key": "titulo", "label": "Projeto"},
            {"key": "area_tema", "label": "Área/tema"},
            {"key": "responsavel_nome", "label": "Responsável"},
            {"key": "inicio_em", "label": "Início"},
            {"key": "fim_em", "label": "Encerramento"},
            {"key": "situacao", "label": "Situação"},
            {"key": "total_participantes", "label": "Participantes"}
        ]
    )


@reports_bp.route("/patrimonio")
@permission_required("relatorios.visualizar")
@permission_required("patrimonio.visualizar")
def patrimonio():
    try:
        registros = service.listar_patrimonios()
    except service.ReportServiceError as erro:
        flash(str(erro), "erro")
        registros = []
    return _render_relatorio_modulo(
        "Relatório de patrimônio",
        "Bens, tombamento, conservação, localização e histórico de manutenção.",
        registros,
        [
            {"key": "codigo_tombamento", "label": "Tombamento"},
            {"key": "nome", "label": "Bem"},
            {"key": "categoria", "label": "Categoria"},
            {"key": "localizacao", "label": "Localização"},
            {"key": "estado_conservacao", "label": "Conservação"},
            {"key": "situacao", "label": "Situação"},
            {"key": "responsavel_nome", "label": "Responsável"},
            {"key": "total_manutencoes", "label": "Manutenções"}
        ]
    )
