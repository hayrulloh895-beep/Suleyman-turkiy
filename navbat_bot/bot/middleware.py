"""Har bir xabar/tugma uchun foydalanuvchi tilini aniqlab, handlerlarga `lang` sifatida beradi."""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from . import db
from .i18n import DEFAULT_LANG, guess_lang


class LangMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        lang = DEFAULT_LANG
        if user:
            lang = await db.get_lang(user.id) or guess_lang(user.language_code)
        data["lang"] = lang
        return await handler(event, data)
