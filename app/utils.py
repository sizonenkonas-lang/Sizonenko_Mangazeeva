from flask import request, jsonify


def get_pagination_params(default_per_page=10, max_per_page=100):
    """Безопасно достаёт page и per_page из query string."""
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page

    page = max(page, 1)
    per_page = max(1, min(per_page, max_per_page))
    return page, per_page


def paginated_response(pagination, serializer):
    """Собирает JSON-ответ из объекта Pagination."""
    return jsonify({
        "items": [serializer(item) for item in pagination.items],
        "meta": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    })


def error_response(message, status=400, details=None):
    payload = {"error": message, "status": status}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status