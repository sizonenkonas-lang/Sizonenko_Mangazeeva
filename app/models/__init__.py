from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


def utcnow():
    return datetime.now(timezone.utc)


# --- ассоциативная таблица M:M ---
project_members = db.Table(
    "project_members",
    db.Column("project_id", db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    db.Column("user_id",    db.Integer, db.ForeignKey("users.id",    ondelete="CASCADE"), primary_key=True),
)

from flask_login import UserMixin
# ... импорты из задания 2 ...

class User(UserMixin, db.Model):   # ← добавить UserMixin
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False, default="worker")  # admin | manager | worker
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    managed_projects = db.relationship("Project", back_populates="manager", lazy="dynamic")
    assigned_tasks  = db.relationship("Task", back_populates="assignee", lazy="dynamic",
                                      foreign_keys="Task.assignee_id")
    comments        = db.relationship("Comment", back_populates="author", lazy="dynamic")
    projects        = db.relationship("Project", secondary=project_members,
                                      back_populates="members", lazy="dynamic")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    manager_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    manager = db.relationship("User", back_populates="managed_projects", foreign_keys=[manager_id])
    members = db.relationship("User", secondary=project_members,
                              back_populates="projects", lazy="dynamic")
    tasks = db.relationship("Task", back_populates="project", cascade="all, delete-orphan", lazy="dynamic")

    def __repr__(self):
        return f"<Project {self.name}>"


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(16), nullable=False, default="todo")     # todo | in_progress | done
    priority = db.Column(db.String(16), default="medium")                  # low | medium | high
    deadline = db.Column(db.DateTime)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    project = db.relationship("Project", back_populates="tasks")
    assignee = db.relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id])
    comments = db.relationship("Comment", back_populates="task", cascade="all, delete-orphan", lazy="dynamic")

    def __repr__(self):
        return f"<Task {self.id} {self.title[:30]} [{self.status}]>"


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    task = db.relationship("Task", back_populates="comments")
    author = db.relationship("User", back_populates="comments")

    def __repr__(self):
        return f"<Comment {self.id} on task {self.task_id}>"