import os
import json
import requests

# URL локальной LLM (Ollama / LM Studio / vLLM).
# По умолчанию — Ollama: http://localhost:11434/api/generate
LLM_URL = os.environ.get("LLM_URL", "http://localhost:11434/api/generate")
LLM_MODEL = os.environ.get("LLM_MODEL", "llama3")


def _build_prompt(tasks: list[dict]) -> str:
    if not tasks:
        return "У пользователя нет задач в работе. Посоветуй отдохнуть."

    lines = []
    for t in tasks:
        lines.append(
            f"- Задача #{t['id']}: {t['title']} | приоритет: {t['priority']} | "
            f"дедлайн: {t.get('deadline') or 'без дедлайна'}"
        )
    return (
        "Ты — ИИ-ассистент в CRM-системе. Ниже задачи пользователя со статусом 'в работе'. "
        "Проанализируй их и коротко (3–5 предложений) скажи, с чего начать день и почему. "
        "Учитывай приоритет и близость дедлайна.\n\n"
        + "\n".join(lines)
    )


def _fallback_advice(tasks: list[dict]) -> str:
    """Если LLM недоступна — осмысленный ответ-заглушка на основе задач."""
    if not tasks:
        return "У вас нет задач в работе. Хороший момент разобрать бэклог."

    # Сортируем: сначала high, затем по дедлайну
    priority_weight = {"high": 0, "medium": 1, "low": 2}
    sorted_tasks = sorted(
        tasks,
        key=lambda t: (priority_weight.get(t["priority"], 1), t.get("deadline") or "9999"),
    )
    top = sorted_tasks[0]
    rest = ", ".join(f"#{t['id']}" for t in sorted_tasks[1:])

    advice = (
        f"Начните с задачи #{top['id']} «{top['title']}» — у неё приоритет "
        f"{top['priority']}"
    )
    if top.get("deadline"):
        advice += f" и дедлайн {top['deadline']}"
    advice += ". "
    if rest:
        advice += f"Затем переходите к задачам: {rest}. "
    advice += "Совет: закрывайте сначала самое «горящее» — это снижает стресс."
    return advice


def get_ai_advice(tasks: list[dict]) -> str:
    """
    Отправляет задачи в локальную LLM и возвращает рекомендацию.
    Если LLM недоступна — использует fallback.
    """
    prompt = _build_prompt(tasks)

    try:
        response = requests.post(
            LLM_URL,
            json={"model": LLM_MODEL, "prompt": prompt, "stream": False},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        # Ollama возвращает {"response": "..."}
        text = data.get("response") or data.get("text") or json.dumps(data)
        return text.strip()
    except Exception as e:
        print(f"[AI] LLM недоступна ({e}), используется fallback")
        return _fallback_advice(tasks)