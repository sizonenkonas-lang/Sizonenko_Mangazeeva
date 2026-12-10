import threading
import logging
from datetime import datetime

# Настройка логгера для уведомлений
logger = logging.getLogger("notifier")
logger.setLevel(logging.INFO)
if not logger.handlers:
    fh = logging.FileHandler("notifications.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
    logger.addHandler(fh)


def _send_notification_background(task_id: int, title: str, new_status: str, user: str):
    """Работа, которая выполняется в отдельном потоке."""
    import time
    time.sleep(2)  # имитация долгой работы (SMTP-сервер, внешний API и т.п.)

    msg = f"[NOTIFY] user={user} | task_id={task_id} | '{title}' → {new_status}"
    print(msg)          # видно в консоли сервера
    logger.info(msg)    # пишется в notifications.log


def send_status_notification(task_id: int, title: str, new_status: str, user: str):
    """Публичная функция — запускает поток и НЕ блокирует вызывающий код."""
    thread = threading.Thread(
        target=_send_notification_background,
        args=(task_id, title, new_status, user),
        daemon=True,   # не мешает завершению процесса
    )
    thread.start()
    print(f"[NOTIFY] фоновое уведомление запущено для task_id={task_id}")
    return thread