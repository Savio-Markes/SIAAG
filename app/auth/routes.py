# Desenvolvido por: Fábio Barbosa

from flask import (
    Blueprint,
    render_template,
    request,
    session,
    flash,
    redirect,
    url_for
)
from psycopg.errors import UniqueViolation

from app.auth.service import autenticar_usuario
from app.repositories.audit_repository import registrar_evento
from app.auth.password_reset_service import (
    solicitar_recuperacao,
    redefinir_senha
)
from app.repositories.user_repository import (
    buscar_perfil_usuario,
    atualizar_email_usuario
)


auth_bp = Blueprint("auth", __name__)


# Rotas responsáveis pela autenticação e pelo perfil do usuário.

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Exibe a tela de login e processa a autenticação."""

    if request.method == "POST":
        login_usuario = request.form.get("login", "").strip()
        senha = request.form.get("senha", "")

        usuario = autenticar_usuario(login_usuario, senha)

        if usuario:
            session.clear()
            session["usuario_id"] = usuario["id"]
            session["usuario_nome"] = usuario["nome"]
            session["funcao_referencia"] = usuario["funcao_referencia"]
            try:
                registrar_evento(
                    usuario["id"], "autenticacao", "login",
                    "usuarios", usuario["id"],
                    detalhes="Sessão iniciada com credenciais válidas."
                )
            except Exception:
                # A falha de auditoria não deve impedir o acesso legítimo.
                pass

            return redirect(url_for("dashboard.index"))

        flash("Login ou senha inválidos.", "erro")

    return render_template("auth/login.html")


@auth_bp.route("/perfil", methods=["GET", "POST"])
def perfil():
    """Permite ao usuário autenticado cadastrar ou alterar seu e-mail."""

    usuario_id = session.get("usuario_id")
    if not usuario_id:
        return redirect(url_for("auth.login"))

    usuario = buscar_perfil_usuario(usuario_id)
    if not usuario:
        session.clear()
        flash("Não foi possível localizar seu usuário. Entre novamente.", "erro")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        if not email:
            flash("Informe um e-mail para continuar.", "erro")
        elif len(email) > 150 or "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            flash("Informe um endereço de e-mail válido.", "erro")
        else:
            try:
                atualizado = atualizar_email_usuario(usuario_id, email)
            except UniqueViolation:
                from app.extensions import get_db
                get_db().rollback()
                flash("Este e-mail já está vinculado a outra conta.", "erro")
            else:
                if atualizado:
                    flash("E-mail salvo com sucesso.", "sucesso")
                    return redirect(url_for("auth.perfil"))
                flash("Não foi possível salvar o e-mail. Tente novamente.", "erro")

        usuario = buscar_perfil_usuario(usuario_id)

    return render_template("auth/profile.html", usuario=usuario)


@auth_bp.route("/esqueci-senha", methods=["GET", "POST"])
def password_reset_request():
    """Solicita código de recuperação sem revelar se a conta existe."""

    if request.method == "POST":
        email = request.form.get("email", "").strip()

        try:
            solicitar_recuperacao(email)
        except Exception:
            # A resposta permanece genérica para evitar enumeração de contas.
            flash(
                "Se o e-mail estiver vinculado a uma conta ativa, você receberá um código em instantes.",
                "sucesso"
            )
            return redirect(url_for("auth.password_reset_confirm"))
        else:
            flash(
                "Se o e-mail estiver vinculado a uma conta ativa, você receberá um código em instantes.",
                "sucesso"
            )
            return redirect(url_for("auth.password_reset_confirm"))

    return render_template("auth/password_reset_request.html")


@auth_bp.route("/redefinir-senha", methods=["GET", "POST"])
def password_reset_confirm():
    """Confirma o código e altera a senha da conta."""

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        codigo = request.form.get("codigo", "").strip()
        nova_senha = request.form.get("nova_senha", "")

        if len(nova_senha) < 8:
            flash("A nova senha deve possuir pelo menos 8 caracteres.", "erro")
        elif redefinir_senha(email, codigo, nova_senha):
            flash("Senha redefinida com sucesso. Faça login.", "sucesso")
            return redirect(url_for("auth.login"))
        else:
            flash("Código inválido, expirado ou já utilizado.", "erro")

    return render_template("auth/password_reset_confirm.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Encerra a sessão do usuário autenticado."""

    usuario_id = session.get("usuario_id")
    if usuario_id:
        try:
            registrar_evento(
                usuario_id, "autenticacao", "logout",
                "usuarios", usuario_id,
                detalhes="Sessão encerrada pelo usuário."
            )
        except Exception:
            pass

    session.clear()

    flash("Sessão encerrada com sucesso.", "sucesso")

    return redirect(url_for("auth.login"))
