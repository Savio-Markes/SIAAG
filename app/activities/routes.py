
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
from app.activities import service


activities_bp = Blueprint(
    "atividades",
    __name__,
    url_prefix="/atividades"
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _obter_insumos_formulario():
    """Organiza os insumos enviados pelo formulário."""

    produtos = request.form.getlist("insumo_produto_id[]")
    quantidades = request.form.getlist("insumo_quantidade[]")
    lotes = request.form.getlist("insumo_lote_id[]")

    insumos = []

    for indice, produto_id in enumerate(produtos):
        quantidade = (
            quantidades[indice]
            if indice < len(quantidades)
            else ""
        )

        lote_id = (
            lotes[indice]
            if indice < len(lotes)
            else ""
        )

        if not produto_id and not quantidade and not lote_id:
            continue

        insumos.append({
            "produto_id": produto_id,
            "quantidade": quantidade,
            "lote_id": lote_id
        })

    return insumos


def _obter_dados_formulario():
    """Obtém os dados enviados pelo formulário."""

    data_inicio = request.form.get("data_inicio", "").strip()
    hora_inicio = request.form.get("hora_inicio", "").strip()
    inicio_em = f"{data_inicio}T{hora_inicio}" if data_inicio and hora_inicio else (
        "data ou horário incompleto" if data_inicio or hora_inicio else None
    )

    return {
        "titulo": request.form.get("titulo"),
        "tipo": request.form.get("tipo"),
        "responsavel_id": request.form.get("responsavel_id"),
        "inicio_em": inicio_em,
        "situacao": request.form.get("situacao"),
        "area_cultura_local": request.form.get("area_cultura_local"),
        "local": request.form.get("local"),
        "animal_id": request.form.get("animal_id"),
        "lote_animal": request.form.get("lote_animal"),
        "observacoes": request.form.get("observacoes"),
        "descricao": request.form.get("descricao"),
        "insumos": _obter_insumos_formulario()
    }


def _carregar_dados_formulario(atividade=None):
    """Carrega responsáveis, animais, produtos e lotes."""

    responsaveis = service.listar_responsaveis()
    animais = service.listar_animais_disponiveis()
    produtos = service.listar_produtos_disponiveis()

    lotes_por_produto = {}

    for produto in produtos:
        if int(produto["controla_lote_validade"]) == 1:
            lotes_por_produto[str(produto["id"])] = (
                service.listar_lotes_disponiveis(produto["id"])
            )

    return {
        "atividade": atividade,
        "responsaveis": responsaveis,
        "animais": animais,
        "produtos": produtos,
        "lotes_por_produto": lotes_por_produto
    }


def _obter_nome_responsavel(atividade):
    """Obtém o nome do responsável relacionado à atividade."""

    nome = atividade.get("responsavel_nome")

    if nome:
        return nome

    responsavel_id = atividade.get("responsavel_id")

    if not responsavel_id:
        return None

    responsaveis = service.listar_responsaveis()

    for responsavel in responsaveis:
        if int(responsavel["id"]) == int(responsavel_id):
            return responsavel.get("nome")

    return None


def _obter_identificacao_animal(atividade):
    """Obtém a identificação do animal relacionado."""

    identificacao = atividade.get("animal_identificacao")

    if identificacao:
        return identificacao

    animal_id = atividade.get("animal_id")

    if not animal_id:
        return None

    animais = service.listar_animais_disponiveis()

    for animal in animais:
        if int(animal["id"]) == int(animal_id):
            identificacao = animal.get("identificacao")

            if animal.get("nome"):
                identificacao = (
                    f"{identificacao} - {animal['nome']}"
                )

            return identificacao

    return None


# ============================================================
# LISTAGEM DE ATIVIDADES
# ============================================================

@activities_bp.route("/", methods=["GET"])
@permission_required("atividades.visualizar")
def index():

    filtros = {
        "busca": request.args.get("busca", "").strip(),
        "situacao": request.args.get("situacao", "").strip()
    }

    try:
        atividades = service.listar_atividades(
            filtros=filtros
        )

        return render_template(
            "activities/list.html",
            atividades=atividades
        )

    except service.ActivityServiceError as erro:
        flash(str(erro), "erro")

        return render_template(
            "activities/list.html",
            atividades=[]
        )


# ============================================================
# CADASTRO DE ATIVIDADE
# ============================================================

@activities_bp.route("/nova", methods=["GET", "POST"])
@permission_required("atividades.registrar")
def nova():

    if request.method == "POST":

        dados = _obter_dados_formulario()

        try:
            atividade_id = service.cadastrar_atividade(
                dados=dados,
                criado_por=session.get("usuario_id")
            )

            flash(
                "Atividade cadastrada com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for(
                    "atividades.detalhe",
                    id=atividade_id
                )
            )

        except service.ActivityServiceError as erro:
            flash(str(erro), "erro")

            try:
                return render_template(
                    "activities/form.html",
                    **_carregar_dados_formulario()
                )
            except service.ActivityServiceError as erro_formulario:
                flash(str(erro_formulario), "erro")

                return redirect(
                    url_for("atividades.index")
                )

    try:
        return render_template(
            "activities/form.html",
            **_carregar_dados_formulario()
        )

    except service.ActivityServiceError as erro:
        flash(str(erro), "erro")

        return redirect(
            url_for("atividades.index")
        )


# ============================================================
# DETALHES DA ATIVIDADE
# ============================================================

@activities_bp.route("/<int:id>", methods=["GET"])
@permission_required("atividades.visualizar")
def detalhe(id):

    try:
        atividade = service.buscar_atividade(id)

        responsavel_nome = _obter_nome_responsavel(
            atividade
        )

        animal_identificacao = _obter_identificacao_animal(
            atividade
        )

        insumos = service.listar_insumos_atividade(id)

        return render_template(
            "activities/detail.html",
            atividade=atividade,
            responsavel_nome=responsavel_nome,
            animal_identificacao=animal_identificacao,
            insumos=insumos
        )

    except service.ActivityServiceError as erro:
        flash(str(erro), "erro")

        return redirect(
            url_for("atividades.index")
        )


# ============================================================
# EDIÇÃO DE ATIVIDADE
# ============================================================

@activities_bp.route("/<int:id>/editar", methods=["GET", "POST"])
@permission_required("atividades.registrar")
def editar(id):

    try:
        atividade = service.buscar_atividade(id)

        if request.method == "POST":

            dados = _obter_dados_formulario()

            service.editar_atividade(
                atividade_id=id,
                dados=dados,
                atualizado_por=session.get("usuario_id")
            )

            flash(
                "Atividade atualizada com sucesso.",
                "sucesso"
            )

            return redirect(
                url_for(
                    "atividades.detalhe",
                    id=id
                )
            )

        return render_template(
            "activities/form.html",
            **_carregar_dados_formulario(atividade)
        )

    except service.ActivityServiceError as erro:
        flash(str(erro), "erro")

        return redirect(
            url_for("atividades.index")
        )


@activities_bp.route("/<int:id>/excluir", methods=["POST"])
@permission_required("atividades.registrar")
def excluir(id):
    consumidos = request.form.get("insumos_consumidos")
    justificativa = request.form.get("justificativa", "").strip()
    if consumidos not in ("sim", "nao"):
        flash("Informe se os insumos foram consumidos ou se serão devolvidos.", "erro")
        return redirect(url_for("atividades.detalhe", id=id))
    if not justificativa:
        flash("Informe a justificativa da exclusão.", "erro")
        return redirect(url_for("atividades.detalhe", id=id))
    if len(justificativa) > 500:
        flash("A justificativa deve ter no máximo 500 caracteres.", "erro")
        return redirect(url_for("atividades.detalhe", id=id))
    try:
        service.excluir_atividade(
            id,
            insumos_consumidos=(consumidos == "sim"),
            justificativa=justificativa,
            excluido_por=session.get("usuario_id")
        )
        flash("Atividade excluída com sucesso.", "sucesso")
    except service.ActivityServiceError as erro:
        flash(str(erro), "erro")
        return redirect(url_for("atividades.detalhe", id=id))
    return redirect(url_for("atividades.index"))
