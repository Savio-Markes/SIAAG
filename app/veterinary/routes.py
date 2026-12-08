from flask import Blueprint, flash, redirect, render_template, request, session, url_for, abort

from app.permissions import permission_required
from app.veterinary import service


veterinary_bp = Blueprint("veterinaria", __name__, url_prefix="/veterinaria")


@veterinary_bp.route("/")
@permission_required("veterinaria.consultar_historico")
def index():
    filtros = {"animal": request.args.get("animal", "").strip(), "data": request.args.get("data", "").strip()}
    try:
        indicadores = service.obter_indicadores()
        return render_template("veterinary/list.html", atendimentos=service.listar_atendimentos(filtros), **indicadores)
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return render_template("veterinary/list.html", atendimentos=[], total_atendimentos=0, retornos_previstos=0, animais_atendidos=0)


@veterinary_bp.route("/novo", methods=["GET", "POST"])
@permission_required("veterinaria.registrar")
def novo():
    if request.method == "POST":
        try:
            record_id = service.salvar_atendimento(request.form, session.get("usuario_id"))
            flash("Atendimento cadastrado com sucesso.", "sucesso")
            return redirect(url_for("veterinaria.detalhe", atendimento_id=record_id))
        except service.VeterinaryServiceError as error:
            flash(str(error), "erro")
    return render_template("veterinary/form.html", animais=service.listar_animais(), responsaveis=service.listar_responsaveis(), atendimento=None)


@veterinary_bp.route("/<int:atendimento_id>")
@permission_required("veterinaria.consultar_historico")
def detalhe(atendimento_id):
    try:
        atendimento = service.buscar_atendimento(atendimento_id)
        animal, _, _, _ = service.historico_animal(atendimento["animal_id"])
        responsavel = next((u for u in service.listar_responsaveis() if u["id"] == atendimento["responsavel_id"]), None)
        return render_template("veterinary/detail.html", atendimento=atendimento, animal=animal, responsavel=responsavel)
    except service.VeterinaryServiceError:
        abort(404)


@veterinary_bp.route("/<int:atendimento_id>/editar", methods=["GET", "POST"])
@permission_required("veterinaria.registrar")
def editar(atendimento_id):
    try:
        atendimento = service.buscar_atendimento(atendimento_id)
        if request.method == "POST":
            service.salvar_atendimento(request.form, session.get("usuario_id"), atendimento_id)
            flash("Atendimento atualizado com sucesso.", "sucesso")
            return redirect(url_for("veterinaria.detalhe", atendimento_id=atendimento_id))
        return render_template("veterinary/form.html", animais=service.listar_animais(), responsaveis=service.listar_responsaveis(), atendimento=atendimento)
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return redirect(url_for("veterinaria.index"))


@veterinary_bp.route("/<int:atendimento_id>/excluir", methods=["POST"])
@permission_required("veterinaria.registrar")
def excluir(atendimento_id):
    try:
        service.excluir_atendimento(atendimento_id, session.get("usuario_id"))
        flash("Atendimento excluído com sucesso.", "sucesso")
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
    return redirect(url_for("veterinaria.index"))


@veterinary_bp.route("/animais/<int:animal_id>/historico")
@permission_required("veterinaria.consultar_historico")
def historico(animal_id):
    try:
        animal, atendimentos, ocorrencias, pesagens = service.historico_animal(animal_id)
        return render_template("veterinary/history.html", animal=animal, atendimentos=atendimentos, ocorrencias=ocorrencias, pesagens=pesagens)
    except service.VeterinaryServiceError:
        abort(404)


@veterinary_bp.route("/ocorrencias")
@permission_required("veterinaria.consultar_historico")
def ocorrencias():
    return render_template("veterinary/occurrences.html", ocorrencias=service.listar_ocorrencias())


@veterinary_bp.route("/ocorrencias/nova", methods=["GET", "POST"])
@permission_required("veterinaria.registrar")
def nova_ocorrencia():
    if request.method == "POST":
        try:
            service.salvar_ocorrencia(request.form, session.get("usuario_id"))
            flash("Ocorrência registrada com sucesso.", "sucesso")
            return redirect(url_for("veterinaria.ocorrencias"))
        except service.VeterinaryServiceError as error:
            flash(str(error), "erro")
    return render_template("veterinary/occurrence_form.html", animais=service.listar_animais(), responsaveis=service.listar_responsaveis())


@veterinary_bp.route("/ocorrencias/<int:ocorrencia_id>/editar", methods=["GET", "POST"])
@permission_required("veterinaria.registrar")
def editar_ocorrencia(ocorrencia_id):
    if request.method == "POST":
        try:
            service.salvar_ocorrencia(request.form, session.get("usuario_id"), ocorrencia_id)
            flash("Ocorrência atualizada com sucesso.", "sucesso")
        except service.VeterinaryServiceError as error:
            flash(str(error), "erro")
        return redirect(url_for("veterinaria.ocorrencias"))
    registro = next((item for item in service.listar_ocorrencias() if int(item["id"]) == ocorrencia_id), None)
    if not registro:
        abort(404)
    return render_template("veterinary/occurrence_form.html", animais=service.listar_animais(), responsaveis=service.listar_responsaveis(), ocorrencia=registro)


@veterinary_bp.route("/ocorrencias/<int:ocorrencia_id>/excluir", methods=["POST"])
@permission_required("veterinaria.registrar")
def excluir_ocorrencia(ocorrencia_id):
    try:
        service.excluir_ocorrencia(ocorrencia_id, session.get("usuario_id"))
        flash("Ocorrência excluída com sucesso.", "sucesso")
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
    return redirect(url_for("veterinaria.ocorrencias"))
