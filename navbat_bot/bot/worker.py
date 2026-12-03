"""Fon jarayoni: yangi arizalarni saytda avtomatik band qilishga urinadi."""
import asyncio
import logging

from aiogram import Bot
from aiogram.types import FSInputFile

from . import db
from .config import config
from .i18n import t
from .notify import admin_targets, notify_admins_text, notify_user_status
from .qoldau.client import NotConfigured, SessionExpired, qoldau

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
POLL_SECONDS = 30
_session_alert_sent = False


async def process_request(bot: Bot, req_id: int, manual_trigger: bool = False) -> None:
    global _session_alert_sent
    r = await db.get_request(req_id)
    if not r or r["status"] not in ("new", "manual"):
        return
    prev_status = r["status"]
    await db.set_status(req_id, "processing")
    attempts = await db.inc_attempts(req_id)
    try:
        res = await qoldau.book(r)
    except NotConfigured as e:
        await db.set_status(req_id, "manual")
        if manual_trigger:
            await notify_admins_text(bot, f"⚠️ №{req_id}: {e}\nЗаявка оставлена для ручного оформления.")
        return
    except SessionExpired as e:
        await db.set_status(req_id, prev_status)
        if manual_trigger or not _session_alert_sent:
            _session_alert_sent = True
            await notify_admins_text(bot, f"🔐 {e}\nАвтобронирование остановлено, заявки ждут в очереди.")
        return

    _session_alert_sent = False
    if res.no_slots:
        # Shu sanaga joy yo'q — mijozdan boshqa sana so'raymiz (to'lov saqlanadi)
        await db.set_status(req_id, "no_slots", res.message)
        await notify_user_status(bot, req_id)
        await notify_admins_text(bot, f"📅 №{req_id}: на {r['date']} мест нет — клиенту предложено выбрать другую дату.")
        return
    if res.ok:
        await db.set_status(req_id, "done", res.message)
        await notify_user_status(bot, req_id)
        if res.screenshot:
            try:
                await bot.send_photo(r["tg_id"], FSInputFile(res.screenshot), caption=t("photo_caption", id=req_id))
            except Exception:  # noqa: BLE001
                pass
        await notify_admins_text(bot, f"🤖✅ №{req_id} автоматически забронирована на сайте.\n{res.message}")
        return

    # Muvaffaqiyatsiz
    final = manual_trigger or attempts >= MAX_ATTEMPTS
    await db.set_status(req_id, "manual" if final else "new")
    if final:
        await notify_user_status(bot, req_id)
        caption = f"🤖❌ №{req_id}: автобронирование не удалось (попытка {attempts}).\n{res.message}\nОформите вручную."
        for chat in admin_targets():
            try:
                if res.screenshot:
                    await bot.send_photo(chat, FSInputFile(res.screenshot), caption=caption[:1000])
                else:
                    await bot.send_message(chat, caption)
            except Exception:  # noqa: BLE001
                pass


async def auto_book_loop(bot: Bot) -> None:
    if not config.auto_book:
        log.info("AUTO_BOOK o'chiq — arizalar operator tomonidan ko'rib chiqiladi")
        return
    log.info("Avto-band qilish yoqildi, har %s soniyada tekshiriladi", POLL_SECONDS)
    while True:
        try:
            for r in await db.requests_by_status("new", limit=5):
                await process_request(bot, r["id"])
        except Exception:  # noqa: BLE001
            log.exception("auto_book_loop")
        await asyncio.sleep(POLL_SECONDS)
