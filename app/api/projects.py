from flask import Blueprint, request
from flask_login import login_required, current_user

from app import db
from app.models import Project, project_members
from app.utils import get_pagination_params, paginated_response, error_response

projects_bp = Blueprint("projects_api", __name__)


def serialize_project(project):
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "manager_id": project.manager_id,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "tasks_count": project.tasks.count(),
    }


@projects_bp.route("/projects", methods=["GET"])
@login_required
def list_projects():
    page, per_page = get_pagination_params()

    query = Project.query

    if current_user.role == "worker":
        # worker видит только проекты, в которых состоит
        query = query.join(project_members,
                           project_members.c.project_id == Project.id).filter(
            project_members.c.user_id == current_user.id
        )
    elif current_user.role == "manager":
        # manager — только свои проекты
        query = query.filter(Project.manager_id == current_user.id)
    # admin — все

    search = request.args.get("q")
    if search:
        query = query.filter(Project.name.ilike(f"%{search}%"))

    pagination = query.order_by(Project.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return paginated_response(pagination, serialize_project)