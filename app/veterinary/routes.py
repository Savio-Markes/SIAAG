
import hmac
import secrets

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.permissions import permission_required
from app.veterinary import service


veterinary_bp = Blueprint(
    "veterinaria",
    __name__,
    url_prefix="/veterinaria",
)


def _csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def _validar_csrf():
    enviado = request.form.get("csrf_token", "")
    salvo = session.get("csrf_token", "")
    if not enviado or not salvo or not hmac.compare_digest(enviado, salvo):
        abort(400, description="Token de segurança ausente ou inválido.")


def _dados_formulario(atendimento=None, ocorrencia=None):
    return {
        "animais": service.listar_animais(),
        "responsaveis": service.listar_responsaveis(),
        "atendimento": atendimento,
        "ocorrencia": ocorrencia,
        "csrf_token": _csrf_token(),
    }


def _renderizar_atendimento(atendimento=None, status=200):
    dados = _dados_formulario(atendimento=atendimento)
    return render_template(
        "veterinary/form.html",
        **dados,
    ), status


def _renderizar_ocorrencia(ocorrencia=None, status=200):
    dados = _dados_formulario(ocorrencia=ocorrencia)
    return render_template(
        "veterinary/occurrence_form.html",
        **dados,
    ), status


@veterinary_bp.route("/", methods=["GET"])
@permission_required("veterinaria.consultar_historico")
def index():
    filtros = {
        "animal": request.args.get("animal", "").strip(),
        "data": request.args.get("data", "").strip(),
    }

    try:
        indicadores = service.obter_indicadores() or {}
        atendimentos = service.listar_atendimentos(filtros)

        return render_template(
            "veterinary/list.html",
            atendimentos=atendimentos,
            total_atendimentos=indicadores.get("total_atendimentos", 0),
            retornos_previstos=indicadores.get("retornos_previstos", 0),
            animais_atendidos=indicadores.get("animais_atendidos", 0),
        )

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return render_template(
            "veterinary/list.html",
            atendimentos=[],
            total_atendimentos=0,
            retornos_previstos=0,
            animais_atendidos=0,
        )


@veterinary_bp.route("/novo", methods=["GET", "POST"])
@permission_required("veterinaria.registrar")
def novo():
    if request.method == "POST":
        _validar_csrf()
        try:
            atendimento_id = service.salvar_atendimento(
                request.form,
                session.get("usuario_id"),
            )

            flash("Atendimento cadastrado com sucesso.", "sucesso")
            return redirect(
                url_for(
                    "veterinaria.detalhe",
                    atendimento_id=atendimento_id,
                )
            )

        except service.VeterinaryServiceError as error:
            flash(str(error), "erro")

            try:
                return _renderizar_atendimento(dict(request.form))
            except service.VeterinaryServiceError as form_error:
                flash(str(form_error), "erro")
                return redirect(url_for("veterinaria.index"))

    try:
        return _renderizar_atendimento()
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return redirect(url_for("veterinaria.index"))


@veterinary_bp.route("/<int:atendimento_id>", methods=["GET"])
@permission_required("veterinaria.consultar_historico")
def detalhe(atendimento_id):
    try:
        atendimento = service.buscar_atendimento(atendimento_id)
        animal = service.historico_animal(
            atendimento["animal_id"]
        )[0]

        responsaveis = service.listar_responsaveis()
        responsavel = next(
            (
                item for item in responsaveis
                if int(item["id"]) == int(atendimento["responsavel_id"])
            ),
            None,
        )

        return render_template(
            "veterinary/detail.html",
            atendimento=atendimento,
            animal=animal,
            responsavel=responsavel,
            csrf_token=_csrf_token(),
        )

    except service.VeterinaryServiceError:
        abort(404)


@veterinary_bp.route(
    "/<int:atendimento_id>/editar",
    methods=["GET", "POST"],
)
@permission_required("veterinaria.registrar")
def editar(atendimento_id):
    if request.method == "POST":
        _validar_csrf()
    try:
        atendimento = service.buscar_atendimento(atendimento_id)

        if request.method == "POST":
            try:
                service.salvar_atendimento(
                    request.form,
                    session.get("usuario_id"),
                    atendimento_id,
                )

                flash("Atendimento atualizado com sucesso.", "sucesso")
                return redirect(
                    url_for(
                        "veterinaria.detalhe",
                        atendimento_id=atendimento_id,
                    )
                )

            except service.VeterinaryServiceError as error:
                flash(str(error), "erro")
                return _renderizar_atendimento(dict(request.form))

        return _renderizar_atendimento(atendimento)

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return redirect(url_for("veterinaria.index"))


@veterinary_bp.route(
    "/<int:atendimento_id>/excluir",
    methods=["POST"],
)
@permission_required("veterinaria.registrar")
def excluir(atendimento_id):
    _validar_csrf()
    try:
        service.excluir_atendimento(
            atendimento_id,
            session.get("usuario_id"),
        )
        flash("Atendimento excluído com sucesso.", "sucesso")

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")

    return redirect(url_for("veterinaria.index"))


@veterinary_bp.route(
    "/animais/<int:animal_id>/historico",
    methods=["GET"],
)
@permission_required("veterinaria.consultar_historico")
def historico(animal_id):
    try:
        animal, atendimentos, ocorrencias, pesagens = (
            service.historico_animal(animal_id)
        )

        return render_template(
            "veterinary/history.html",
            animal=animal,
            atendimentos=atendimentos,
            ocorrencias=ocorrencias,
            pesagens=pesagens,
        )

    except service.VeterinaryServiceError:
        abort(404)


@veterinary_bp.route("/ocorrencias", methods=["GET"])
@permission_required("veterinaria.consultar_historico")
def ocorrencias():
    try:
        registros = service.listar_ocorrencias()
        return render_template(
            "veterinary/occurrences.html",
            ocorrencias=registros,
        )

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return render_template(
            "veterinary/occurrences.html",
            ocorrencias=[],
        )


@veterinary_bp.route(
    "/ocorrencias/nova",
    methods=["GET", "POST"],
)
@permission_required("veterinaria.registrar")
def nova_ocorrencia():
    if request.method == "POST":
        _validar_csrf()
        try:
            service.salvar_ocorrencia(
                request.form,
                session.get("usuario_id"),
            )

            flash("Ocorrência registrada com sucesso.", "sucesso")
            return redirect(url_for("veterinaria.ocorrencias"))

        except service.VeterinaryServiceError as error:
            flash(str(error), "erro")

            try:
                return _renderizar_ocorrencia(dict(request.form))
            except service.VeterinaryServiceError as form_error:
                flash(str(form_error), "erro")
                return redirect(url_for("veterinaria.ocorrencias"))

    try:
        return _renderizar_ocorrencia()
    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return redirect(url_for("veterinaria.ocorrencias"))


@veterinary_bp.route(
    "/ocorrencias/<int:ocorrencia_id>/editar",
    methods=["GET", "POST"],
)
@permission_required("veterinaria.registrar")
def editar_ocorrencia(ocorrencia_id):
    if request.method == "POST":
        _validar_csrf()
    try:
        ocorrencia = service.buscar_ocorrencia(ocorrencia_id)

        if request.method == "POST":
            try:
                service.salvar_ocorrencia(
                    request.form,
                    session.get("usuario_id"),
                    ocorrencia_id,
                )

                flash("Ocorrência atualizada com sucesso.", "sucesso")
                return redirect(url_for("veterinaria.ocorrencias"))

            except service.VeterinaryServiceError as error:
                flash(str(error), "erro")
                return _renderizar_ocorrencia(dict(request.form))

        return _renderizar_ocorrencia(ocorrencia)

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")
        return redirect(url_for("veterinaria.ocorrencias"))


@veterinary_bp.route(
    "/ocorrencias/<int:ocorrencia_id>/excluir",
    methods=["POST"],
)
@permission_required("veterinaria.registrar")
def excluir_ocorrencia(ocorrencia_id):
    _validar_csrf()
    try:
        service.excluir_ocorrencia(
            ocorrencia_id,
            session.get("usuario_id"),
        )

        flash("Ocorrência excluída com sucesso.", "sucesso")

    except service.VeterinaryServiceError as error:
        flash(str(error), "erro")

    return redirect(url_for("veterinaria.ocorrencias"))
