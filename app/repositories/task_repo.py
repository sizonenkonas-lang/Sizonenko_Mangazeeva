from app import db
from app.models import Task, Project

class TaskRepository:
    @staticmethod
    def get_by_id(task_id: int):
        return db.session.get(Task, task_id)

    @staticmethod
    def get_filtered_query(user_role: str, user_id: int, status: str = None, priority: str = None, project_id: int = None, assignee_id: int = None, search: str = None):
        query = Task.query

        if user_role == "worker":
            query = query.filter(Task.assignee_id == user_id)
        elif user_role == "manager":
            query = query.join(Project).filter(Project.manager_id == user_id)

        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        if project_id:
            query = query.filter(Task.project_id == project_id)
        if assignee_id:
            query = query.filter(Task.assignee_id == assignee_id)
        if search:
            query = query.filter(Task.title.ilike(f"%{search}%"))

        return query

    @staticmethod
    def update_status(task: Task, new_status: str) -> Task:
        task.status = new_status
        db.session.commit()
        return task

    # НОВЫЙ МЕТОД: Создание задачи
    @staticmethod
    def create(title: str, project_id: int, assignee_id: int, priority: str, deadline=None, description=None) -> Task:
        task = Task(
            title=title,
            project_id=project_id,
            assignee_id=assignee_id,
            priority=priority,
            deadline=deadline,
            description=description,
            status="todo" # По умолчанию всегда в Todo
        )
        db.session.add(task)
        db.session.commit()
        return task