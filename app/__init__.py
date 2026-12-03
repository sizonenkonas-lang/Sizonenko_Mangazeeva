from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"          # куда редиректить неавторизованных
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
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")

    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

    return app


# --- user_loader для Flask-Login ---
@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return db.session.get(User, int(user_id))