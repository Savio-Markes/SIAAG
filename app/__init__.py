# Desenvolvido por: Fábio Barbosa

from decimal import Decimal, InvalidOperation

from flask import Flask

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
    app.add_template_filter(formatar_quantidade, "quantidade")

    @app.context_processor
    def disponibilizar_permissoes_interface():
        """Disponibiliza permissões para a navegação sem derrubar páginas por falha auxiliar."""
        from flask import current_app, session
        from app.auth.permission_service import listar_permissoes_usuario

        usuario_id = session.get("usuario_id")
        if not usuario_id:
            return {"permissoes_interface": set()}

        try:
            codigos = listar_permissoes_usuario(usuario_id) or []
            return {"permissoes_interface": set(codigos)}
        except Exception:
            # A falha ao montar o menu não deve causar erro 500 em toda a aplicação.
            current_app.logger.exception(
                "Não foi possível carregar as permissões da interface do usuário %s.",
                usuario_id
            )
            return {"permissoes_interface": set()}

    # Importação dos módulos
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.users.routes import users_bp
    from app.animals.routes import animals_bp
    from app.inventory.routes import inventory_bp
    from app.activities.routes import activities_bp
    from app.veterinary.routes import veterinary_bp
    from app.classes.routes import class_bp
    from app.assets.routes import assets_bp
    from app.research.routes import pesquisas_bp
    from app.reports.routes import reports_bp

    # Registro dos módulos
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(animals_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(activities_bp)
    app.register_blueprint(veterinary_bp)
    app.register_blueprint(class_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(pesquisas_bp)
    app.register_blueprint(reports_bp)

    return app