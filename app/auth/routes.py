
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
from app.repositories.audit_repository import registrar_evento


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
