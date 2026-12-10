from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user, login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    # Если пользователь залогинен — отправляем на доску, иначе на страницу входа
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login_page"))


@main_bp.route("/login")
def login_page():
    # Если уже вошел, нет смысла показывать логин
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("login.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    # Доска доступна только авторизованным
    return render_template("dashboard.html")


@main_bp.route("/admin")
@login_required
def admin_panel():
    # Админка доступна только роли 'admin'
    if current_user.role != "admin":
        return redirect(url_for("main.dashboard"))
    return render_template("admin.html")