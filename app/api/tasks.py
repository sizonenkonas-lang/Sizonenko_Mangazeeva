from flask import Blueprint, request, current_app
from app.utils import get_pagination_params, paginated_response, error_response
from app.decorators import jwt_required
from app.repositories.task_repo import TaskRepository
from app.services.notifier import send_status_notification
from app.models import Task
from datetime import datetime

tasks_bp = Blueprint("tasks_api", __name__)


def serialize_task(task):
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "project_id": task.project_id,
        "assignee_id": task.assignee_id,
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

    priority = request.args.get("priority")
    if priority and priority not in {"low", "medium", "high"}:
        return error_response("priority должен быть low | medium | high", 400)

    project_id = request.args.get("project_id")
    assignee_id = request.args.get("assignee_id")

    try:
        pid = int(project_id) if project_id else None
        aid = int(assignee_id) if assignee_id else None
    except ValueError:
        return error_response("project_id и assignee_id должны быть числами", 400)

    # Получаем готовый запрос из репозитория
    query = TaskRepository.get_filtered_query(
        user_role=user.role,
        user_id=user.id,
        status=status,
        priority=priority,
        project_id=pid,
        assignee_id=aid,
        search=request.args.get("q")
    )

    # Сортировка
    sort = request.args.get("sort", "-created_at")
    allowed_sorts = {"created_at", "-created_at", "deadline", "-deadline", "priority", "-priority"}
    if sort not in allowed_sorts:
        return error_response(f"sort должен быть из {sorted(allowed_sorts)}", 400)

    if sort.startswith("-"):
        query = query.order_by(getattr(Task, sort[1:]).desc())
    else:
        query = query.order_by(getattr(Task, sort).asc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated_response(pagination, serialize_task)


@tasks_bp.route("/tasks", methods=["POST"])
@jwt_required
def create_task():
    user = request.current_user

    # Только менеджеры и админы могут создавать задачи
    if user.role not in ["admin", "manager"]:
        return error_response("Только менеджеры и админы могут создавать задачи", 403)

    data = request.get_json()
    if not data or not data.get("title") or not data.get("project_id"):
        return error_response("Поля title и project_id обязательны", 400)

    try:
        project_id = int(data["project_id"])
        assignee_id = int(data.get("assignee_id")) if data.get("assignee_id") else None
    except ValueError:
        return error_response("project_id и assignee_id должны быть числами", 400)

    deadline = None
    if data.get("deadline"):
        try:
            deadline = datetime.fromisoformat(data["deadline"])
        except ValueError:
            return error_response("Неверный формат даты deadline (нужен ISO)", 400)

    task = TaskRepository.create(
        title=data["title"],
        project_id=project_id,
        assignee_id=assignee_id,
        priority=data.get("priority", "medium"),
        deadline=deadline,
        description=data.get("description")
    )

    current_app.logger.info(f"TASK created | id={task.id} | {task.title!r} | by={user.username}")
    return serialize_task(task), 201


@tasks_bp.route("/tasks/<int:task_id>/status", methods=["PATCH"])
@jwt_required
def update_task_status(task_id):
    user = request.current_user

    # Запрос к репозиторию
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return error_response("Задача не найдена", 404)

    # Проверка прав
    if user.role == "worker" and task.assignee_id != user.id:
        return error_response("Нет прав на изменение этой задачи", 403)
    if user.role == "manager" and task.project.manager_id != user.id:
        return error_response("Нет прав на изменение этой задачи", 403)

    data = request.get_json()
    if not data or "status" not in data:
        return error_response("Требуется поле status", 400)

    new_status = data.get("status")
    if new_status not in ["todo", "in_progress", "done"]:
        return error_response("Неверный статус", 400)

    # Обновление через репозиторий
    TaskRepository.update_status(task, new_status)

    # 🔔 Фоновое уведомление (НЕ блокирует ответ сервера)
    send_status_notification(
        task_id=task.id,
        title=task.title,
        new_status=new_status,
        user=user.username,
    )

    current_app.logger.info(f"TASK status changed | id={task.id} | {new_status} | by={user.username}")
    return serialize_task(task), 200