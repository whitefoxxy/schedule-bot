from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from config import FONT_BOLD, FONT_REGULAR, REQUIRED_SHIFTS

MONTHS_RU = ["", "января", "февраля", "марта", "апреля", "мая", "июня",
             "июля", "августа", "сентября", "октября", "ноября", "декабря"]
WEEKDAYS_RU = ["Понедельник", "Вторник", "Среда", "Четверг",
               "Пятница", "Суббота", "Воскресенье"]

EMPTY_MARKERS = {"", "—", "-", "?", "нет", "не назначен", "none", "null"}


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _is_empty(value) -> bool:
    return value is None or str(value).strip().lower() in EMPTY_MARKERS


def generate_schedule_image(date_str: str, day: dict,
                            shift_names: list[str] | None = None,
                            highlight_missing: bool = False) -> str:
    """Рисует PNG с расписанием на день. Возвращает путь к файлу."""
    shift_names = shift_names or REQUIRED_SHIFTS

    width = 900
    row_height = 90
    padding = 40
    header_height = 130
    height = header_height + row_height * len(shift_names) + padding

    img = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(img)

    font_title = _font(FONT_BOLD, 46)
    font_sub = _font(FONT_REGULAR, 28)
    font_label = _font(FONT_REGULAR, 30)
    font_value = _font(FONT_BOLD, 32)
    font_warn = _font(FONT_BOLD, 32)

    dt = datetime.strptime(date_str, "%Y-%m-%d")
    title = f"{dt.day} {MONTHS_RU[dt.month]} {dt.year}"
    subtitle = WEEKDAYS_RU[dt.weekday()]

    # Шапка — красная, если есть пустые смены и включена подсветка
    has_empty = any(_is_empty(day.get(s)) for s in shift_names)
    header_color = "#c0392b" if (highlight_missing and has_empty) else "#2c3e50"
    draw.rectangle([(0, 0), (width, header_height)], fill=header_color)
    draw.text((padding, 25), title, fill="#ffffff", font=font_title)
    draw.text((padding, 85), subtitle, fill="#ecf0f1", font=font_sub)

    y = header_height
    for i, shift in enumerate(shift_names):
        raw = day.get(shift)
        is_empty = _is_empty(raw)
        employee = "⚠ НЕ НАЗНАЧЕН" if is_empty else str(raw)

        if i % 2 == 0:
            draw.rectangle([(0, y), (width, y + row_height)], fill="#f4f6f7")

        label = shift.replace("_", " ")
        draw.text((padding, y + 28), label, fill="#34495e", font=font_label)

        draw.line(
            [(width // 2 - 10, y + 15), (width // 2 - 10, y + row_height - 15)],
            fill="#d5dbdb", width=2,
        )

        if is_empty and highlight_missing:
            draw.text((width // 2 + 10, y + 28), employee,
                      fill="#c0392b", font=font_warn)
        else:
            draw.text((width // 2 + 10, y + 28), employee,
                      fill="#2c3e50", font=font_value)

        y += row_height

    path = f"/tmp/schedule_{date_str}.png"
    img.save(path, "PNG")
    return path
