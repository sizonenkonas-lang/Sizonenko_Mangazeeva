from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta, timezone
from flask import current_app
import jwt

from app.repositories.user_repo import UserRepository
from app.decorators import jwt_required, role_required

auth_bp = Blueprint("auth", __name__)

VALID_ROLES = {"admin", "manager", "worker"}


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = data.get("role") or "worker"

    if not username or not email or not password:
        return jsonify({"error": "username, email, password обязательны"}), 400
    if len(password) < 6:
        return jsonify({"error": "пароль минимум 6 символов"}), 400
    if role not in VALID_ROLES:
        return jsonify({"error": f"role должен быть один из {VALID_ROLES}"}), 400

    if UserRepository.exists(username, email):
        return jsonify({"error": "пользователь уже существует"}), 409

    user = UserRepository.create(username, email, password, role)
    return jsonify({"id": user.id, "username": user.username, "role": user.role}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "username и password обязательны"}), 400

    user = UserRepository.get_by_username(username)
    if not user or not user.check_password(password):
        current_app.logger.info(f"LOGIN ok | user={user.username} | role={user.role}")
        return jsonify({"error": "неверный логин или пароль"}), 401

    if not user or not user.check_password(password):
        current_app.logger.warning(f"LOGIN failed | username={username}")
        return jsonify({"error": "неверный логин или пароль"}), 401

    # Генерация JWT
    payload = {
        "user_id": user.id,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=current_app.config["JWT_EXPIRATION_HOURS"])
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")

    return jsonify({
        "message": "вход выполнен",
        "access_token": token,
        "token_type": "Bearer"
    }), 200


@auth_bp.route("/admin-only", methods=["GET"])
@jwt_required
@role_required("admin")
def admin_only():
    return jsonify({"message": f"привет, админ {request.current_user.username}"}), 200