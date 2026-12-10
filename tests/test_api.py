import pytest
from app import create_app, db
from app.models import User, Project, Task


# ---------- Фикстуры ----------
@pytest.fixture
def app():
    """Тестовое приложение с БД в памяти."""
    app = create_app()
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        JWT_SECRET="test-secret",
    )
    with app.app_context():
        db.drop_all()
        db.create_all()
        _seed()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _seed():
    """Минимальный набор для тестов."""
    admin = User(username="admin", email="a@a.a", role="admin"); admin.set_password("admin123")
    mgr   = User(username="mgr",   email="m@m.m", role="manager"); mgr.set_password("mgr123")
    wrk1  = User(username="w1",    email="w1@w.w", role="worker");  wrk1.set_password("w1pass")
    wrk2  = User(username="w2",    email="w2@w.w", role="worker");  wrk2.set_password("w2pass")
    db.session.add_all([admin, mgr, wrk1, wrk2]); db.session.commit()

    p = Project(name="P1", manager_id=mgr.id); db.session.add(p); db.session.commit()

    db.session.add_all([
        Task(title="T1", status="todo", priority="high",   project_id=p.id, assignee_id=wrk1.id),
        Task(title="T2", status="in_progress", priority="medium", project_id=p.id, assignee_id=wrk1.id),
        Task(title="T3", status="done", priority="low",    project_id=p.id, assignee_id=wrk2.id),
    ])
    db.session.commit()


def login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    return r.get_json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- Тесты ----------

# 1. Успешная авторизация и выдача JWT
def test_login_success_returns_jwt(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    data = r.get_json()
    assert "access_token" in data
    assert data["token_type"] == "Bearer"
    assert len(data["access_token"]) > 20


# 2. Ошибка при неверном пароле
def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401
    assert "error" in r.get_json()


# 3. Ошибка при отсутствии пароля
def test_login_missing_password(client):
    r = client.post("/api/auth/login", json={"username": "admin"})
    assert r.status_code == 400
    assert r.is_json


# 4. Доступ к API без токена → 401
def test_tasks_without_token_401(client):
    r = client.get("/api/tasks")
    assert r.status_code == 401
    assert r.is_json
    assert "Требуется JWT" in r.get_json()["error"]


# 5. Worker видит только свои задачи (RBAC)
def test_worker_sees_only_own_tasks(client):
    token = login(client, "w1", "w1pass")
    r = client.get("/api/tasks", headers=auth(token))
    assert r.status_code == 200
    items = r.get_json()["items"]
    assert len(items) == 2
    assert all(i["assignee_id"] == 3 for i in items)  # wrk1.id = 3


# 6. Worker не может изменить чужую задачу → 403
def test_worker_cannot_change_foreign_task(client):
    token = login(client, "w1", "w1pass")
    r = client.patch("/api/tasks/3/status", headers=auth(token), json={"status": "done"})
    assert r.status_code == 403


# 7. Manager видит задачи только своих проектов
def test_manager_sees_only_own_projects_tasks(client):
    token = login(client, "mgr", "mgr123")
    r = client.get("/api/tasks", headers=auth(token))
    assert r.status_code == 200
    assert r.get_json()["meta"]["total"] == 3  # все 3 задачи — в его проекте


# 8. Валидация статуса при PATCH
def test_patch_invalid_status(client):
    token = login(client, "admin", "admin123")
    r = client.patch("/api/tasks/1/status", headers=auth(token), json={"status": "xxx"})
    assert r.status_code == 400
    assert r.is_json


# 9. Успешная смена статуса admin'ом
def test_patch_status_ok(client):
    token = login(client, "admin", "admin123")
    r = client.patch("/api/tasks/1/status", headers=auth(token), json={"status": "in_progress"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "in_progress"


# 10. Регистрация нового пользователя
def test_register_new_user(client):
    r = client.post("/api/auth/register", json={
        "username": "newbie", "email": "n@n.n", "password": "secret1", "role": "worker"
    })
    assert r.status_code == 201
    assert r.get_json()["username"] == "newbie"


# 11. Регистрация дубликата → 409
def test_register_duplicate_409(client):
    r = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@a.a", "password": "secret1", "role": "worker"
    })
    assert r.status_code == 409


# 12. Пагинация
def test_pagination(client):
    token = login(client, "admin", "admin123")
    r = client.get("/api/tasks?page=1&per_page=2", headers=auth(token))
    assert r.status_code == 200
    data = r.get_json()
    assert len(data["items"]) == 2
    assert data["meta"]["page"] == 1
    assert data["meta"]["per_page"] == 2
    assert data["meta"]["pages"] == 2
    assert data["meta"]["has_next"] is True


# 13. Фильтр по статусу
def test_filter_by_status(client):
    token = login(client, "admin", "admin123")
    r = client.get("/api/tasks?status=done", headers=auth(token))
    assert r.status_code == 200
    items = r.get_json()["items"]
    assert len(items) == 1
    assert items[0]["status"] == "done"


# 14. Невалидный фильтр → 400 JSON
def test_invalid_filter_returns_json(client):
    token = login(client, "admin", "admin123")
    r = client.get("/api/tasks?status=xxx", headers=auth(token))
    assert r.status_code == 400
    assert r.is_json