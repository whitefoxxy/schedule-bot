import aiohttp
from config import API_URL, REGION, USER_ID, REQUIRED_SHIFTS

EMPTY_MARKERS = {"", "—", "-", "?", "нет", "не назначен", "none", "null"}


async def fetch_schedule(year: int, month: int) -> dict:
    """Запрашивает расписание на месяц у API."""
    payload = {"region": REGION, "userId": USER_ID, "year": year, "month": month}
    async with aiohttp.ClientSession() as session:
        async with session.post(
            API_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status}: {await resp.text()}")
            data = await resp.json()
            if not data.get("success"):
                raise RuntimeError(data.get("error", "API returned success=false"))
            return data


def get_day_schedule(data: dict, date_str: str) -> dict:
    """Возвращает словарь смен на конкретную дату (или пустой dict)."""
    return data.get("schedule", {}).get(date_str, {})


def is_day_filled(day: dict) -> tuple[bool, list[str]]:
    """Проверяет заполненность обязательных смен.
    Возвращает (всё_заполнено, список_отсутствующих_смен).
    """
    missing = []
    for shift in REQUIRED_SHIFTS:
        value = day.get(shift)
        if value is None or str(value).strip().lower() in EMPTY_MARKERS:
            missing.append(shift)
    return len(missing) == 0, missing
