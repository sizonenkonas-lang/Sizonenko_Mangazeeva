from functools import wraps
from flask import jsonify
from flask_login import current_user


def role_required(*roles):
    """Пускает только пользователей с указанными ролями."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({"error": "требуется авторизация"}), 401
            if current_user.role not in roles:
                return jsonify({
                    "error": "доступ запрещён",
                    "required_roles": list(roles),
                    "your_role": current_user.role,
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator