from flask import Blueprint, request
from flask_login import login_required, current_user
from sqlalchemy import and_

from app import db
from app.models import Task, Project
from app.utils import get_pagination_params, paginated_response, error_response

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
        "created_at": task.created_at.isoformat() if task.created_at else None,
    }


@tasks_bp.route("/tasks", methods=["GET"])
@login_required
def list_tasks():
    page, per_page = get_pagination_params()

    # --- базовый query с учётом роли ---
    query = Task.query

    if current_user.role == "worker":
        query = query.filter(Task.assignee_id == current_user.id)
    elif current_user.role == "manager":
        # задачи только в проектах, где он manager
        query = query.join(Project).filter(Project.manager_id == current_user.id)
    # admin видит всё

    # --- фильтры из query string ---
    status = request.args.get("status")          # todo | in_progress | done
    priority = request.args.get("priority")      # low | medium | high
    project_id = request.args.get("project_id")  # int
    assignee_id = request.args.get("assignee_id")
    search = request.args.get("q")               # поиск по title

    if status:
        if status not in {"todo", "in_progress", "done"}:
            return error_response("status должен быть todo | in_progress | done", 400)
        query = query.filter(Task.status == status)

    if priority:
        if priority not in {"low", "medium", "high"}:
            return error_response("priority должен быть low | medium | high", 400)
        query = query.filter(Task.priority == priority)

    if project_id:
        try:
            pid = int(project_id)
        except ValueError:
            return error_response("project_id должен быть числом", 400)
        query = query.filter(Task.project_id == pid)

    if assignee_id:
        try:
            aid = int(assignee_id)
        except ValueError:
            return error_response("assignee_id должен быть числом", 400)
        query = query.filter(Task.assignee_id == aid)

    if search:
        query = query.filter(Task.title.ilike(f"%{search}%"))

    # --- сортировка и пагинация ---
    sort = request.args.get("sort", "-created_at")  # -created_at по умолчанию
    allowed_sorts = {"created_at", "-created_at", "deadline", "-deadline", "priority", "-priority"}
    if sort not in allowed_sorts:
        return error_response(f"sort должен быть из {sorted(allowed_sorts)}", 400)

    if sort.startswith("-"):
        query = query.order_by(getattr(Task, sort[1:]).desc())
    else:
        query = query.order_by(getattr(Task, sort).asc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated_response(pagination, serialize_task)