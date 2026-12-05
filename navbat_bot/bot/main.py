import asyncio
import logging
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import availability, db
from .config import config
from .handlers import admin, client, payment, support
from .i18n import t
from .qoldau.client import qoldau
from .worker import auto_book_loop

RETRY_SECONDS = 10


async def wait_for_telegram(bot: Bot) -> bool:
    """Telegram'ga ulanguncha kutadi. Token noto'g'ri bo'lsa False qaytaradi."""
    logging.info("⏳ Telegram'ga ulanilmoqda...")
    while True:
        try:
            me = await bot.get_me(request_timeout=15)
        except TelegramUnauthorizedError:
            logging.error(
                "❌ BOT_TOKEN noto'g'ri! @BotFather dan tokenni qayta nusxalab, .env fayliga yozing."
            )
            return False
        except TelegramNetworkError as e:
            logging.warning(
                "🌐 Telegram'ga ulanib bo'lmadi — internetni tekshiring. %s soniyadan keyin qayta urinaman... (%s)",
                RETRY_SECONDS, e,
            )
            await asyncio.sleep(RETRY_SECONDS)
            continue
        logging.info("✅ BOT ISHLAYAPTI: @%s — Telegram'da shu botni oching va /start bosing", me.username)
        if not config.admin_ids:
            logging.warning("⚠️ ADMIN_IDS .env faylida yozilmagan — admin panel hech kimga ko'rinmaydi")
        if os.getenv("PRICE_TRUCK") and not os.getenv("PRICE"):
            logging.warning("ℹ️ .env eski: PRICE_TRUCK olindi — narx %s ₸. Keyinchalik PRICE=... deb yozing",
                            config.price)
        if config.price and not config.card_number:
            logging.warning("⚠️ PRICE yozilgan, lekin CARD_NUMBER yo'q — arizalar to'lovsiz qabul qilinadi")
        return True


async def setup_profile(bot: Bot) -> None:
    """Bot nomi, tavsifi va buyruqlar menyusini ruschaga o'rnatadi (faqat o'zgargan bo'lsa)."""
    steps = [
        ("nomi", lambda: bot.get_my_name(), "name", config.bot_name,
         lambda v: bot.set_my_name(name=v)),
        ("qisqa tavsifi", lambda: bot.get_my_short_description(), "short_description",
         t("bot_short_description"), lambda v: bot.set_my_short_description(short_description=v)),
        ("tavsifi", lambda: bot.get_my_description(), "description", t("bot_description"),
         lambda v: bot.set_my_description(description=v)),
    ]
    for title, get, attr, want, set_ in steps:
        if not want:
            continue
        try:
            if getattr(await get(), attr) != want:
                await set_(want)
                logging.info("✏️ Bot %s o'rnatildi: %s", title, want[:60])
        except Exception as e:  # noqa: BLE001
            # Internet uzilsa yoki Telegram cheklasa ham bot to'xtamasin
            logging.warning("Bot %s o'rnatilmadi: %s", title, e)
    try:
        await bot.set_my_commands([
            BotCommand(command="start", description="Главное меню"),
            BotCommand(command="help", description="Помощь"),
        ])
    except Exception as e:  # noqa: BLE001
        logging.warning("Buyruqlar menyusini o'rnatib bo'lmadi (internet?): %s", e)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    if not config.bot_token:
        logging.error("❌ BOT_TOKEN .env faylida ko'rsatilmagan")
        sys.exit(2)

    logging.info("🚀 Bot ishga tushmoqda...")
    await db.init_db()
    if n := await db.reset_processing():
        logging.info("↩️ %s ta to'xtab qolgan ariza qayta navbatga qo'yildi", n)
    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    # Tartib muhim: admin → payment → client → support (qolgan matnlar operatorga)
    dp.include_routers(admin.router, payment.router, client.router, support.router)

    if not await wait_for_telegram(bot):
        await bot.session.close()
        sys.exit(2)  # 2 = sozlamada xato (start.bat qayta urinmaydi)

    await setup_profile(bot)

    tasks = [asyncio.create_task(auto_book_loop(bot)),
             asyncio.create_task(availability.refresh_loop(bot, client.notify_watcher))]
    if config.report_hour is not None:
        tasks.append(asyncio.create_task(admin.daily_report_loop(bot)))
        logging.info("📈 Kunlik hisobot har kuni soat %s:00 da adminlarga yuboriladi", config.report_hour)
    try:
        await dp.start_polling(bot)
    finally:
        for task in tasks:
            task.cancel()
        await qoldau.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
