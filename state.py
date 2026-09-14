import json
import os
from datetime import date
from config import STATE_DIR, STATE_FILE, SCHEDULE_CHAT_IDS


def _ensure_dir():
    os.makedirs(STATE_DIR, exist_ok=True)


def _load() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def _save(data: dict):
    _ensure_dir()
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def delivered_chats(d: date) -> set[int]:
    """chat_id, куда расписание уже успешно доставлено за эту дату."""
    return set(_load().get(d.strftime("%Y-%m-%d"), []))


def mark_delivered(d: date, chat_id: int):
    data = _load()
    key = d.strftime("%Y-%m-%d")
    data.setdefault(key, [])
    if chat_id not in data[key]:
        data[key].append(chat_id)
    _save(data)


def all_delivered(d: date) -> bool:
    """True, если картинка ушла во все SCHEDULE_CHAT_IDS."""
    return delivered_chats(d) >= set(SCHEDULE_CHAT_IDS)
