from flask import Blueprint, request, jsonify
from app.decorators import jwt_required
from app.repositories.task_repo import TaskRepository
from app.services.ai_assistant import get_ai_advice

ai_bp = Blueprint("ai_api", __name__)


@ai_bp.route("/advice", methods=["POST"])
@jwt_required
def advice():
    user = request.current_user

    # Берём задачи пользователя со статусом "в работе"
    query = TaskRepository.get_filtered_query(
        user_role=user.role,
        user_id=user.id,
        status="in_progress",
    )
    tasks = query.all()

    payload = [
        {
            "id": t.id,
            "title": t.title,
            "priority": t.priority,
            "deadline": t.deadline.isoformat()[:10] if t.deadline else None,
        }
        for t in tasks
    ]

    text = get_ai_advice(payload)
    return jsonify({
        "advice": text,
        "tasks_count": len(payload),
        "source": "llm" if "fallback" not in text.lower() else "fallback",
    }), 200