from flask import Blueprint, render_template, redirect, url_for

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    # Автоматически перенаправляем на страницу входа
    return redirect(url_for("main.login_page"))


@main_bp.route("/login")
def login_page():
    return render_template("login.html")


@main_bp.route("/dashboard")
def dashboard():
    # Проверка JWT-токена происходит на клиенте (в kanban.js)
    return render_template("dashboard.html")


@main_bp.route("/admin")
def admin_panel():
    return render_template("admin.html")