from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    import os
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(str(app.config["UPLOAD_FOLDER"]), exist_ok=True)

    from app.routes import main_bp
    app.register_blueprint(main_bp)

    with app.app_context():
        from app import models  # noqa: F401 — регистрирует модели
        db.create_all()

    return app