import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import db
from .config import config
from .handlers import admin, client, payment, support
from .middleware import LangMiddleware
from .qoldau.client import qoldau
from .worker import auto_book_loop


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    if not config.bot_token:
        sys.exit("BOT_TOKEN .env faylida ko'rsatilmagan")

    await db.init_db()
    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(LangMiddleware())  # har bir xabarga foydalanuvchi tilini qo'shadi
    # Tartib muhim: admin → payment → client → support (qolgan matnlar operatorga)
    dp.include_routers(admin.router, payment.router, client.router, support.router)

    await bot.set_my_commands([
        BotCommand(command="start", description="Menyu / Меню / Мәзір"),
    ])

    worker = asyncio.create_task(auto_book_loop(bot))
    try:
        await dp.start_polling(bot)
    finally:
        worker.cancel()
        await qoldau.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
