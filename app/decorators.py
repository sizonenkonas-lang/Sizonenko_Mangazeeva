from functools import wraps
from flask import request, jsonify, current_app
import jwt
from app.repositories.user_repo import UserRepository

def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({"error": "Требуется JWT токен (Bearer <token>)", "status": 401}), 401

        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
            user = UserRepository.get_by_id(payload["user_id"])
            if not user:
                return jsonify({"error": "Пользователь не найден", "status": 401}), 401
            request.current_user = user # Сохраняем юзера в контекст запроса
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Токен истек", "status": 401}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Неверный токен", "status": 401}), 401

        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = getattr(request, "current_user", None)
            if not user or user.role not in roles:
                return jsonify({"error": "Доступ запрещён", "status": 403}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator