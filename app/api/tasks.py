from flask import Blueprint, request
from app.utils import get_pagination_params, paginated_response, error_response
from app.decorators import jwt_required
from app.repositories.task_repo import TaskRepository

tasks_bp = Blueprint("tasks_api", __name__)


def serialize_task(task):
    return {
        "id": task.id, "title": task.title, "description": task.description,
        "status": task.status, "priority": task.priority,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "project_id": task.project_id, "assignee_id": task.assignee_id,
    }


@tasks_bp.route("/tasks", methods=["GET"])
@jwt_required
def list_tasks():
    page, per_page = get_pagination_params()
    user = request.current_user

    # Валидация фильтров
    status = request.args.get("status")
    if status and status not in {"todo", "in_progress", "done"}:
        return error_response("status должен быть todo | in_progress | done", 400)

    # Получаем готовый запрос из репозитория
    query = TaskRepository.get_filtered_query(
        user_role=user.role, user_id=user.id,
        status=status,
        priority=request.args.get("priority"),
        project_id=int(request.args.get("project_id")) if request.args.get("project_id") else None,
        assignee_id=int(request.args.get("assignee_id")) if request.args.get("assignee_id") else None,
        search=request.args.get("q")
    )

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated_response(pagination, serialize_task)


@tasks_bp.route("/tasks/<int:task_id>/status", methods=["PATCH"])
@jwt_required
def update_task_status(task_id):
    user = request.current_user

    # Запрос к репозиторию
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return error_response("Задача не найдена", 404)

    # Проверка прав (бизнес-логика контроллера)
    if user.role == "worker" and task.assignee_id != user.id:
        return error_response("Нет прав", 403)
    if user.role == "manager" and task.project.manager_id != user.id:
        return error_response("Нет прав", 403)

    data = request.get_json()
    new_status = data.get("status")
    if new_status not in ["todo", "in_progress", "done"]:
        return error_response("Неверный статус", 400)

    # Обновление через репозиторий
    TaskRepository.update_status(task, new_status)
    return serialize_task(task), 200