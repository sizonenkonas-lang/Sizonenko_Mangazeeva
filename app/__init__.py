import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException
from config import Config

db = SQLAlchemy()


def resource_path(relative_path):
    """Возвращает абсолютный путь к ресурсу (работает и в обычном режиме, и в .exe)."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def setup_logging(app):
    """Настройка логирования в файл и консоль."""
    if getattr(sys, 'frozen', False):
        log_dir = os.path.dirname(sys.executable)
    else:
        log_dir = os.path.abspath(".")

    log_path = os.path.join(log_dir, "app.log")

    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    handler.setLevel(logging.INFO)

    stream = logging.StreamHandler()
    stream.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    stream.setLevel(logging.INFO)

    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.addHandler(stream)
    app.logger.setLevel(logging.INFO)


def create_app(config_class=Config):
    app = Flask(__name__,
                template_folder=resource_path("app/templates"),
                static_folder=resource_path("app/static"))

    app.config.from_object(config_class)

    # --- ЖЕСТКАЯ НАСТРОЙКА ПУТЕЙ ДЛЯ SQLITE ---
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.abspath(".")

    db_path = os.path.abspath(os.path.join(base_dir, "crm.db"))
    db_path = db_path.replace("\\", "/")

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"

    upload_folder = os.path.abspath(os.path.join(base_dir, "uploads"))
    app.config["UPLOAD_FOLDER"] = upload_folder

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(upload_folder, exist_ok=True)

    db.init_app(app)
    setup_logging(app)

    # Импорт и регистрация Blueprint'ов
    from app.routes import main_bp
    from app.auth import auth_bp
    from app.api.tasks import tasks_bp
    from app.api.projects import projects_bp
    from app.api.ai import ai_bp
    from app.api.users import users_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(tasks_bp, url_prefix="/api")
    app.register_blueprint(projects_bp, url_prefix="/api")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")
    app.register_blueprint(users_bp, url_prefix="/api")

    register_error_handlers(app)

    # Создание таблиц и автосоздание админа
    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

        # --- АВТОСОЗДАНИЕ АДМИНА ---
        from app.models import User
        if not User.query.filter_by(username="admin").first():
            admin = User(username="admin", email="admin@crm.local", role="admin")
            admin.set_password("admin123")
            db.session.add(admin)
            db.session.commit()
            print("==================================================")
            print("✅ СОЗДАН АДМИНИСТРАТОР ПО УМОЛЧАНИЮ")
            print("   Логин: admin")
            print("   Пароль: admin123")
            print("==================================================")
        # ---------------------------

    app.logger.info(f"Приложение запущено. База данных: {db_path}")
    return app


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        app.logger.warning(f"HTTP {e.code}: {e.description} | path={request.path}")
        return jsonify({"error": e.description, "status": e.code, "type": e.name}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception("Unhandled error: %s", e)
        return jsonify({"error": "internal server error", "status": 500}), 500