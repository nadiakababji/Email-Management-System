from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

db = SQLAlchemy()

def create_app(config_class=None):
    app = Flask(__name__, template_folder='templates', static_folder='static')

    if config_class:
        app.config.from_object(config_class)
    else:
        from .config import DevelopmentConfig
        app.config.from_object(DevelopmentConfig)

    db.init_app(app)

    from .admin import init_admin
    init_admin(app)

    with app.app_context():
        db.create_all()
        db.session.execute(text("PRAGMA foreign_keys=ON"))

    from .routes import main
    app.register_blueprint(main)

    return app

