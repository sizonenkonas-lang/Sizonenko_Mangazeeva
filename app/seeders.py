from datetime import datetime, timezone, timedelta
from app import db
from app.models import User, Project, Task, Comment

def seed_admin():
    """Автоматически создает админа, если база пустая."""
    # Проверяем, есть ли хоть один пользователь с ролью admin
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", email="admin@crm.local", role="admin")
        admin.set_password("admin111")
        db.session.add(admin)
        db.session.commit()
        print("✅ Создан администратор по умолчанию (admin / admin123)")
    else:
        print("ℹ️ Администратор уже существует в базе.")

def seed_all():
    """Заполнить БД демо-данными. Идемпотентно: если данные есть — пропускает."""
    if User.query.first():
        print("Seed: данные уже есть, пропускаем.")
        return

    # --- Пользователи ---
    admin = User(username="admin", email="admin@crm.local", role="admin")
    admin.set_password("admin111")

    managers = [
        User(username="manager_anna",  email="anna@crm.local",  role="manager"),
        User(username="manager_oleg",  email="oleg@crm.local",  role="manager"),
    ]
    for m in managers:
        m.set_password("manager123")

    workers = [
        User(username="worker_ivan",    email="ivan@crm.local",    role="worker"),
        User(username="worker_maria",   email="maria@crm.local",   role="worker"),
        User(username="worker_dmitry",  email="dmitry@crm.local",  role="worker"),
    ]
    for w in workers:
        w.set_password("worker123")

    db.session.add_all([admin, *managers, *workers])
    db.session.commit()

    # --- Проекты ---
    p1 = Project(
        name="CRM MVP",
        description="Разработка минимальной версии CRM-системы",
        manager_id=managers[0].id,
    )
    p2 = Project(
        name="AI Assistant",
        description="Интеграция локальной LLM для рекомендаций по задачам",
        manager_id=managers[1].id,
    )
    db.session.add_all([p1, p2])
    db.session.commit()

    # участники проектов (M:M)
    p1.members.extend([managers[0], workers[0], workers[1]])
    p2.members.extend([managers[1], workers[1], workers[2]])
    db.session.commit()

    # --- Задачи ---
    now = datetime.now(timezone.utc)
    tasks = [
        Task(title="Спроектировать ER-диаграмму", status="done",
             priority="high", deadline=now + timedelta(days=2),
             project_id=p1.id, assignee_id=workers[0].id),
        Task(title="Реализовать канбан-доску", status="in_progress",
             priority="high", deadline=now + timedelta(days=5),
             project_id=p1.id, assignee_id=workers[1].id),
        Task(title="Добавить загрузку файлов к задачам", status="todo",
             priority="medium", deadline=now + timedelta(days=7),
             project_id=p1.id, assignee_id=workers[0].id),
        Task(title="Написать промпт для ИИ-ассистента", status="in_progress",
             priority="medium", deadline=now + timedelta(days=4),
             project_id=p2.id, assignee_id=workers[2].id),
        Task(title="Обернуть LLM в API-эндпоинт", status="todo",
             priority="high", deadline=now + timedelta(days=6),
             project_id=p2.id, assignee_id=workers[1].id),
    ]
    db.session.add_all(tasks)
    db.session.commit()

    # --- Комментарии ---
    comments = [
        Comment(text="Диаграмма готова, проверьте связи M:M.",
                task_id=tasks[0].id, author_id=workers[0].id),
        Comment(text="Учтите drag-and-drop между колонками todo/in_progress/done.",
                task_id=tasks[1].id, author_id=managers[0].id),
        Comment(text="Файлы кладём в static/uploads, ограничение 16 МБ.",
                task_id=tasks[2].id, author_id=workers[1].id),
    ]
    db.session.add_all(comments)
    db.session.commit()

    print("Seed: создано пользователей:", User.query.count())
    print("Seed: создано проектов:", Project.query.count())
    print("Seed: создано задач:", Task.query.count())
    print("Seed: создано комментариев:", Comment.query.count())
