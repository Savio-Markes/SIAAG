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

from app.auth.service import autenticar_usuario
from app.auth.password_reset_service import (
    solicitar_recuperacao,
    redefinir_senha
)


auth_bp = Blueprint("auth", __name__)


# Rotas responsáveis pela autenticação dos usuários.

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

            return redirect(url_for("dashboard.index"))

        flash("Login ou senha inválidos.", "erro")

    return render_template("auth/login.html")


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

    session.clear()

    flash("Sessão encerrada com sucesso.", "sucesso")

    return redirect(url_for("auth.login"))
