from flask import Flask

from .config import Config
from .db import db, init_db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    init_db(app)

    from .routes import bp as main_bp

    app.register_blueprint(main_bp)

    return app
