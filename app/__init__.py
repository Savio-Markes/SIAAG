
# Desenvolvido por: Fábio Barbosa

from decimal import Decimal, InvalidOperation

from flask import Flask, render_template

from config import Config
from app.extensions import close_db


def formatar_quantidade(valor):
    """Formata quantidades, removendo zeros decimais desnecessários."""

    try:
        numero = Decimal(str(valor if valor is not None else 0))

        texto = format(numero.normalize(), "f")

        if "." in texto:
            texto = texto.rstrip("0").rstrip(".")

        return texto.replace(".", ",")

    except (InvalidOperation, ValueError, TypeError):
        return valor


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.teardown_appcontext(close_db)

    # Filtro global para formatação de quantidades.
    app.add_template_filter(formatar_quantidade, "quantidade")

    # Importação dos módulos.
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.users.routes import users_bp
    from app.animals.routes import animals_bp
    from app.inventory.routes import inventory_bp
    from app.activities.routes import activities_bp
    from app.veterinary.routes import veterinary_bp
    from app.classes.routes import class_bp

    # Registro dos módulos.
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(animals_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(activities_bp)
    app.register_blueprint(veterinary_bp)
    app.register_blueprint(class_bp)

    # ROTA TEMPORÁRIA PARA TESTE DO FORMULÁRIO DE PATRIMÔNIO.
    @app.route("/patrimonio/novo", methods=["GET"])
    def formulario_patrimonio():
        return render_template("assets/form.html")

    return app
