import os
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException
from config import Config

db = SQLAlchemy()


def setup_logging(app):
    """Единая настройка логгера: пишет в app.log и в консоль."""
    log_path = os.path.join(os.path.dirname(app.root_path), "app.log")
    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    ))
    handler.setLevel(logging.INFO)

    stream = logging.StreamHandler()
    stream.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    stream.setLevel(logging.INFO)

    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.addHandler(stream)
    app.logger.setLevel(logging.INFO)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    setup_logging(app)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(str(app.config["UPLOAD_FOLDER"]), exist_ok=True)

    from app.routes import main_bp
    from app.auth import auth_bp
    from app.api.tasks import tasks_bp
    from app.api.projects import projects_bp
    from app.api.ai import ai_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(tasks_bp, url_prefix="/api")
    app.register_blueprint(projects_bp, url_prefix="/api")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")

    register_error_handlers(app)

    with app.app_context():
        from app import models  # noqa
        db.create_all()

    app.logger.info("Приложение запущено")
    return app


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        app.logger.warning(f"HTTP {e.code}: {e.description} | path={getattr(__import__('flask').request, 'path', '?')}")
        return jsonify({"error": e.description, "status": e.code, "type": e.name}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception("Unhandled error: %s", e)
        return jsonify({"error": "internal server error", "status": 500}), 500