import logging

from aiogram import Bot

from . import db
from .config import config
from .i18n import t
from .keyboards import admin_request_kb, user_request_kb
from .texts import request_card

log = logging.getLogger(__name__)


def admin_targets() -> list[int]:
    return [config.admin_chat_id] if config.admin_chat_id else config.admin_ids


async def notify_admins_new(bot: Bot, req_id: int) -> None:
    r = await db.get_request(req_id)
    if not r:
        return
    for chat in admin_targets():
        try:
            await bot.send_message(
                chat, "🔔 <b>Новая заявка!</b>\n\n" + request_card(r, with_user=True),
                reply_markup=admin_request_kb(req_id),
            )
        except Exception as e:  # noqa: BLE001
            log.warning("Adminga yuborilmadi %s: %s", chat, e)


async def notify_admins_text(bot: Bot, text: str) -> None:
    for chat in admin_targets():
        try:
            await bot.send_message(chat, text)
        except Exception as e:  # noqa: BLE001
            log.warning("Adminga yuborilmadi %s: %s", chat, e)


async def notify_user_status(bot: Bot, req_id: int, extra: str = "") -> None:
    r = await db.get_request(req_id)
    if not r:
        return
    key = f"ns_{r['status']}" if r["status"] in ("processing", "manual", "no_slots", "done", "rejected") else "ns_default"
    if key == "ns_no_slots" and r.get("date_mode") == "exact":
        key = "ns_no_slots_exact"  # mijoz tanlagan kunni boshqalar band qilib qo'ygan
    elif key == "ns_no_slots" and config.auto_book:
        key = "ns_no_slots_search"  # bot o'zi qayta qidiradi
    text = t(key) + ("\n" + extra if extra else "") + "\n\n" + request_card(r)
    try:
        await bot.send_message(r["tg_id"], text, reply_markup=user_request_kb(req_id, r["status"])
                               if r["status"] == "no_slots" else None)
    except Exception as e:  # noqa: BLE001
        log.warning("Mijozga yuborilmadi %s: %s", r["tg_id"], e)
