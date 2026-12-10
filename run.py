import threading
import webbrowser
import os
import sys


# Для корректной работы путей при сборке в .exe
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# Импортируем create_app
from app import create_app

app = create_app()


def open_browser():
    """Открывает браузер через 1.5 секунды после старта сервера."""
    webbrowser.open_new("http://127.0.0.1:5000/")


if __name__ == "__main__":
    # Запускаем таймер на открытие браузера в отдельном потоке
    threading.Timer(1.5, open_browser).start()

    # Запускаем Flask
    app.run(debug=False, host="127.0.0.1", port=5000)