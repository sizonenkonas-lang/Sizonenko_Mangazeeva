from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User
from app.decorators import role_required

auth_bp = Blueprint("auth", __name__)

VALID_ROLES = {"admin", "manager", "worker"}


# ---------- регистрация ----------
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
    if User.query.filter((User.username == username) | (User.email == email)).first():
        return jsonify({"error": "пользователь уже существует"}), 409

    user = User(username=username, email=email, role=role)
    user.set_password(password)          # ← хэш, не открытый пароль
    db.session.add(user)
    db.session.commit()

    return jsonify({"id": user.id, "username": user.username, "role": user.role}), 201


# ---------- вход ----------
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "username и password обязательны"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "неверный логин или пароль"}), 401

    login_user(user, remember=bool(data.get("remember")))
    return jsonify({
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "message": "вход выполнен",
    }), 200


# ---------- выход ----------
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "выход выполнен"}), 200


# ---------- кто я ----------
@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    return jsonify({
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role,
    }), 200


# ---------- демо: только админ ----------
@auth_bp.route("/admin-only", methods=["GET"])
@login_required
@role_required("admin")
def admin_only():
    return jsonify({"message": f"привет, админ {current_user.username}"}), 200