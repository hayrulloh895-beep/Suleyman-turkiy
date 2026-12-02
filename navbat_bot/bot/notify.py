import logging

from aiogram import Bot

from . import db
from .config import config
from .i18n import DEFAULT_LANG, t
from .keyboards import admin_request_kb
from .texts import request_card

log = logging.getLogger(__name__)


def admin_targets() -> list[int]:
    return [config.admin_chat_id] if config.admin_chat_id else config.admin_ids


async def user_lang(tg_id: int) -> str:
    return await db.get_lang(tg_id) or DEFAULT_LANG


async def notify_admins_new(bot: Bot, req_id: int) -> None:
    r = await db.get_request(req_id)
    if not r:
        return
    for chat in admin_targets():
        try:
            await bot.send_message(
                chat, "🔔 <b>Yangi ariza!</b>\n\n" + request_card(r, "uz", with_user=True),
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
    lang = await user_lang(r["tg_id"])
    key = f"ns_{r['status']}" if r["status"] in ("processing", "manual", "done", "rejected") else "ns_default"
    text = t(lang, key) + "\n\n" + request_card(r, lang)
    if extra:
        text += "\n\n" + extra
    try:
        await bot.send_message(r["tg_id"], text)
    except Exception as e:  # noqa: BLE001
        log.warning("Mijozga yuborilmadi %s: %s", r["tg_id"], e)
