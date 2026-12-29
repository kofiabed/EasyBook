"""Flask application factory."""

import os

from flask import Flask
from flask_cors import CORS

from config import Config


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["DEBUG"] = os.getenv("FLASK_DEBUG", "0") == "1"
    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": app.config["FRONTEND_ORIGIN"]}})

    from app.routes.health import health_bp
    from app.routes.appointments import appointments_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(appointments_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    return app
