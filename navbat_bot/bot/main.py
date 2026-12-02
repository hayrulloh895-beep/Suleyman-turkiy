import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import db
from .config import config
from .handlers import admin, client, payment, support
from .middleware import LangMiddleware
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
        return True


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
    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(LangMiddleware())  # har bir xabarga foydalanuvchi tilini qo'shadi
    # Tartib muhim: admin → payment → client → support (qolgan matnlar operatorga)
    dp.include_routers(admin.router, payment.router, client.router, support.router)

    if not await wait_for_telegram(bot):
        await bot.session.close()
        sys.exit(2)  # 2 = sozlamada xato (start.bat qayta urinmaydi)

    try:
        await bot.set_my_commands([
            BotCommand(command="start", description="Menyu / Меню / Мәзір"),
        ])
    except Exception as e:  # noqa: BLE001
        # Internet bir lahzaga uzilsa ham bot to'xtamasin — polling o'zi qayta ulanadi
        logging.warning("Buyruqlar menyusini o'rnatib bo'lmadi (internet?): %s", e)

    worker = asyncio.create_task(auto_book_loop(bot))
    try:
        await dp.start_polling(bot)
    finally:
        worker.cancel()
        await qoldau.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
