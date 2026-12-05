"""Saytdagi bo'sh kunlar: kesh, fon yangilanishi va "bo'sh kun chiqsa xabar bering" obunasi.

Sayt sekin bo'lishi mumkin, shuning uchun natija xotirada saqlanadi va har REFRESH_MINUTES da
fon jarayoni barcha punkt × yo'nalish uchun yangilaydi. Mijoz so'raganda kesh darhol ko'rsatiladi.
"""
import asyncio
import logging
from datetime import date, datetime

from aiogram import Bot

from . import db
from .config import CHECKPOINTS, DIRECTIONS
from .qoldau.client import NotConfigured, SessionExpired, qoldau

log = logging.getLogger(__name__)
REFRESH_MINUTES = 10
MAX_AGE_SECONDS = 15 * 60

# (punkt, yo'nalish) -> (yangilangan vaqt, {kun: bo'sh joylar soni})
_cache: dict[tuple[str, str], tuple[datetime, dict[date, int | None]]] = {}
_locks: dict[tuple[str, str], asyncio.Lock] = {}


def enabled() -> bool:
    return qoldau.availability_enabled()


async def get(checkpoint: str, direction: str, force: bool = False) -> tuple[datetime, dict[date, int | None]]:
    """Bo'sh kunlar (keshdan yoki saytdan). Xato bo'lsa istisno chiqaradi."""
    key = (checkpoint, direction)
    lock = _locks.setdefault(key, asyncio.Lock())
    async with lock:
        cached = _cache.get(key)
        if cached and not force and (datetime.now() - cached[0]).total_seconds() < MAX_AGE_SECONDS:
            return _fresh(cached)
        days = await qoldau.available_dates(checkpoint, direction)
        _cache[key] = (datetime.now(), days)
        return _fresh(_cache[key])


def _fresh(item: tuple[datetime, dict]) -> tuple[datetime, dict]:
    """O'tib ketgan kunlarni olib tashlaydi."""
    when, days = item
    today = date.today()
    return when, {d: n for d, n in days.items() if d >= today}


def drop_day(checkpoint: str, direction: str, day: date) -> None:
    """Saytda shu kunga joy qolmagani ma'lum bo'lsa — keshdan o'chiramiz."""
    cached = _cache.get((checkpoint, direction))
    if cached:
        cached[1].pop(day, None)


async def refresh_loop(bot: Bot, notify_watchers) -> None:
    """Fon: har REFRESH_MINUTES da barcha punktlar bo'yicha bo'sh kunlarni yangilaydi."""
    if not enabled():
        log.info("Bo'sh kunlarni ko'rsatish sozlanmagan — mijozlar oxirgi sanani o'zi tanlaydi")
        return
    log.info("📅 Saytdagi bo'sh kunlar har %s daqiqada yangilanadi", REFRESH_MINUTES)
    while True:
        for cp in CHECKPOINTS:
            for d in DIRECTIONS:
                try:
                    _, days = await get(cp, d, force=True)
                    if days:
                        for uid in await db.pop_watchers(cp, d):
                            await notify_watchers(bot, uid, cp, d, days)
                except (NotConfigured, SessionExpired) as e:
                    log.warning("Bo'sh kunlar yangilanmadi: %s", e)
                    break
                except Exception as e:  # noqa: BLE001 — sayt vaqtincha ishlamasa ham bot to'xtamasin
                    log.warning("Bo'sh kunlar (%s, %s) olinmadi: %s", cp, d, str(e)[:200])
        await asyncio.sleep(REFRESH_MINUTES * 60)
