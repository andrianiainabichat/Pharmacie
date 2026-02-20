from flask import Flask
from config import Config
from models.database import db, login_manager
from models import User, Medicament, Entree, Achat

from routes.auth import auth_bp
from routes.medicaments import med_bp
from routes.entrees import entree_bp
from routes.achats import achat_bp
from routes.dashboard import dashboard_bp


def format_number(value):
    """Filtre Jinja2 : formate un nombre avec séparateur espace (ex: 1 500 000)"""
    try:
        return "{:,}".format(int(value)).replace(",", " ")
    except (ValueError, TypeError):
        return value


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    # Filtres et globals Jinja2
    app.jinja_env.filters['format_number'] = format_number
    app.jinja_env.globals['enumerate'] = enumerate

    # Enregistrement des blueprints
    app.register_blueprint(auth_bp,      url_prefix='/auth')
    app.register_blueprint(med_bp,       url_prefix='/medicaments')
    app.register_blueprint(entree_bp,    url_prefix='/entrees')
    app.register_blueprint(achat_bp,     url_prefix='/achats')
    app.register_blueprint(dashboard_bp, url_prefix='/')

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)