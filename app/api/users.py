from flask import Blueprint, jsonify
from app.decorators import jwt_required, role_required
from app.repositories.user_repo import UserRepository

users_bp = Blueprint("users_api", __name__)

@users_bp.route("/users", methods=["GET"])
@jwt_required
@role_required("admin")
def get_users():
    users = UserRepository.get_all()
    return jsonify([
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "role": u.role
        } for u in users
    ]), 200