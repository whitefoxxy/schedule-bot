import argparse
import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.types import FSInputFile

from config import (
    BOT_TOKEN, SCHEDULE_CHAT_IDS, ALERT_CHAT_ID, ALL_ALERT_CHATS,
    REQUIRED_SHIFTS, DEADLINE_HOUR,
)
from api_client import fetch_schedule, get_day_schedule, is_day_filled
from image_generator import generate_schedule_image
from state import delivered_chats, mark_delivered, all_delivered

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Отправка
# ----------------------------------------------------------------------
async def _send_text_to(bot: Bot, chat_ids: list[int], text: str) -> dict[int, bool]:
    results = {}
    for chat_id in chat_ids:
        try:
            await bot.send_message(chat_id, text, parse_mode="HTML")
            results[chat_id] = True
            log.info("Сообщение доставлено в %s", chat_id)
        except Exception as e:
            results[chat_id] = False
            log.error("Не удалось отправить сообщение в %s: %s", chat_id, e)
    return results


async def notify_problem(bot: Bot, text: str):
    """Шлёт предупреждение во все основные чаты + alert-чат."""
    log.info("NOTIFY: %s", text.split("\n")[0])
    await _send_text_to(bot, ALL_ALERT_CHATS, text)


# ----------------------------------------------------------------------
# CHECK (22:00) — предупреждение о незаполненных сменах на завтра
# ----------------------------------------------------------------------
async def do_check(bot: Bot, target: datetime) -> bool:
    date_str = target.strftime("%Y-%m-%d")
    log.info("CHECK: проверка смен на %s", date_str)

    try:
        data = await fetch_schedule(target.year, target.month)
    except Exception as e:
        log.error("CHECK: ошибка API: %s", e)
        await _send_text_to(
            bot, [ALERT_CHAT_ID],
            f"🚨 <b>Ошибка API при проверке расписания на {date_str}</b>\n"
            f"<code>{e}</code>",
        )
        return False

    day = get_day_schedule(data, date_str)

    if not day:
        await notify_problem(
            bot,
            f"⚠️ <b>Внимание!</b>\n"
            f"Расписание на <b>{date_str}</b> отсутствует в системе.\n"
            f"Пожалуйста, заполните смены до 00:00.",
        )
        return False

    filled, missing = is_day_filled(day)
    if filled:
        log.info("CHECK: всё заполнено")
        return True

    missing_str = "\n".join(f" • {s.replace('_', ' ')}" for s in missing)
    await notify_problem(
        bot,
        f"⚠️ <b>Не все смены заполнены на {date_str}!</b>\n\n"
        f"Отсутствуют:\n{missing_str}\n\n"
        f"<i>Расписание будет отправлено автоматически, как только смены "
        f"заполнят. Если не успеют до {DEADLINE_HOUR:02d}:00 — уйдёт "
        f"с пометками.</i>",
    )
    return False


# ----------------------------------------------------------------------
# SEND (каждые 30 мин) — отправка расписания на сегодня
# ----------------------------------------------------------------------
async def do_send(bot: Bot, target: datetime, force: bool = False):
    date_str = target.strftime("%Y-%m-%d")
    today = target.date()

    if not force:
        already = delivered_chats(today)
        pending = [cid for cid in SCHEDULE_CHAT_IDS if cid not in already]
        if not pending:
            log.info("SEND: расписание на %s уже доставлено во все чаты", date_str)
            return
    else:
        pending = list(SCHEDULE_CHAT_IDS)

    log.info("SEND: попытка отправки расписания на %s", date_str)

    try:
        data = await fetch_schedule(target.year, target.month)
    except Exception as e:
        log.error("SEND: ошибка API: %s", e)
        await _send_text_to(
            bot, [ALERT_CHAT_ID],
            f"🚨 <b>Ошибка API при отправке расписания на {date_str}</b>\n"
            f"<code>{e}</code>",
        )
        return

    day = get_day_schedule(data, date_str)

    if not day:
        log.warning("SEND: расписания на %s нет в системе", date_str)
        await _send_text_to(
            bot, [ALERT_CHAT_ID],
            f"🚨 <b>Расписание на {date_str} отсутствует в системе</b>\n"
            f"Картинка не может быть сгенерирована.",
        )
        return

    filled, missing = is_day_filled(day)
    deadline_passed = datetime.now().hour >= DEADLINE_HOUR

    if not filled and not deadline_passed and not force:
        log.info("SEND: смены не заполнены (%s), дедлайн не наступил — ждём",
                 ", ".join(missing))
        return

    path = generate_schedule_image(
        date_str, day, REQUIRED_SHIFTS,
        highlight_missing=not filled,
    )

    if filled:
        caption = f"📅 <b>Расписание на {date_str}</b>"
    else:
        missing_str = ", ".join(s.replace("_", " ") for s in missing)
        caption = (
            f"📅 <b>Расписание на {date_str}</b>\n"
            f"⚠️ <b>Не заполнены смены:</b> {missing_str}"
        )
        await _send_text_to(
            bot, [ALERT_CHAT_ID],
            f"⚠️ <b>Расписание на {date_str} отправлено "
            f"с незаполненными сменами</b>\n"
            f"Отсутствуют: {missing_str}",
        )

    for chat_id in pending:
        try:
            await bot.send_photo(
                chat_id, FSInputFile(path),
                caption=caption, parse_mode="HTML",
            )
            mark_delivered(today, chat_id)
            log.info("SEND: фото доставлено в %s", chat_id)
        except Exception as e:
            log.error("SEND: ошибка отправки в %s: %s", chat_id, e)

    if all_delivered(today):
        log.info("SEND: расписание на %s доставлено во все чаты ✅", date_str)
    else:
        log.warning("SEND: часть чатов ещё не получила — повторим через 30 мин")


# ----------------------------------------------------------------------
# Точка входа
# ----------------------------------------------------------------------
async def main():
    parser = argparse.ArgumentParser(description="Расписание ОД — cron-скрипт")
    parser.add_argument("--mode", choices=["check", "send"], required=True,
                        help="check — проверка; send — отправка")
    parser.add_argument("--date-offset", type=int, default=None,
                        help="Смещение в днях от сегодня")
    parser.add_argument("--force", action="store_true",
                        help="Отправить, даже если уже отправляли")
    args = parser.parse_args()

    offset = args.date_offset
    if offset is None:
        offset = 1 if args.mode == "check" else 0

    target = datetime.now() + timedelta(days=offset)

    bot = Bot(token=BOT_TOKEN)
    try:
        if args.mode == "check":
            await do_check(bot, target)
        else:
            await do_send(bot, target, force=args.force)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
