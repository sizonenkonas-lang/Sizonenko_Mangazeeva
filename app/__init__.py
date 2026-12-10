from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from werkzeug.exceptions import HTTPException
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Требуется авторизация"
login_manager.login_message_category = "warning"


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    import os
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(str(app.config["UPLOAD_FOLDER"]), exist_ok=True)

    # blueprints
    from app.routes import main_bp
    from app.auth import auth_bp
    from app.api.tasks import tasks_bp
    from app.api.projects import projects_bp

    from app.api.ai import ai_bp
    app.register_blueprint(ai_bp, url_prefix="/api/ai")

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(tasks_bp, url_prefix="/api")
    app.register_blueprint(projects_bp, url_prefix="/api")

    # --- единая JSON-обработка ошибок ---
    register_error_handlers(app)

    with app.app_context():
        from app import models  # noqa
        db.create_all()

    return app


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({
            "error": e.description,
            "status": e.code,
            "type": e.name,
        }), e.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception("Unhandled error: %s", e)
        return jsonify({
            "error": "internal server error",
            "status": 500,
        }), 500


@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    """JSON вместо HTML-редиректа для неавторизованных API-запросов."""
    return jsonify({"error": "требуется авторизация", "status": 401}), 401