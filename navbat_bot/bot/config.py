import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

load_dotenv(BASE_DIR / ".env")


def _ids(raw: str) -> list[int]:
    # "ID: 123, 456" kabi yozilsa ham faqat raqamlarni ajratib oladi (guruh ID lari manfiy bo'ladi)
    return [int(x) for x in re.findall(r"-?\d+", raw or "")]


def _one_id(raw: str | None) -> int | None:
    ids = _ids(raw or "")
    return ids[0] if ids else None


def _int(name: str, default: int) -> int:
    """'15 000' yoki '15000 тг' kabi yozilsa ham raqamni oladi."""
    digits = re.sub(r"\D", "", os.getenv(name, "") or "")
    return int(digits) if digits else default


@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "").strip()
    admin_ids: list[int] = field(default_factory=lambda: _ids(os.getenv("ADMIN_IDS", "")))
    admin_chat_id: int | None = _one_id(os.getenv("ADMIN_CHAT_ID"))
    operator_phone: str = os.getenv("OPERATOR_PHONE", "").strip()

    # Bot nomi (ishga tushganda Telegram'da avtomatik o'rnatiladi)
    bot_name: str = os.getenv("BOT_NAME", "Очередь на границе").strip()

    # To'lov — qozoq tengesida
    # Eski .env dagi PRICE_TRUCK ham qabul qilinadi ("460.000" -> 460000)
    price: int = _int("PRICE", _int("PRICE_TRUCK", 0))
    card_number: str = os.getenv("CARD_NUMBER", "").strip()
    card_holder: str = os.getenv("CARD_HOLDER", "").strip()
    card_bank: str = os.getenv("CARD_BANK", "").strip()

    # Navbat sanasi: bugundan necha kun keyingacha tanlash mumkin
    min_days_ahead: int = _int("MIN_DAYS_AHEAD", 1)
    max_days_ahead: int = _int("MAX_DAYS_AHEAD", 60)

    # Har kuni shu soatda adminga hisobot (0-23). Bo'sh bo'lsa — o'chiq
    report_hour: int | None = (_int("REPORT_HOUR", -1) if os.getenv("REPORT_HOUR", "").strip() else None)

    qoldau_base_url: str = os.getenv("QOLDAU_BASE_URL", "https://cgr.qoldau.kz").rstrip("/")
    auto_book: bool = os.getenv("AUTO_BOOK", "0").strip() == "1"
    headless: bool = os.getenv("HEADLESS", "1").strip() == "1"
    db_path: Path = DATA_DIR / "bot.db"
    storage_state: Path = DATA_DIR / "qoldau_session.json"
    scenario_path: Path = BASE_DIR / "qoldau_scenario.json"
    screenshots_dir: Path = DATA_DIR / "screenshots"


config = Config()
config.screenshots_dir.mkdir(exist_ok=True)
if config.report_hour is not None and not 0 <= config.report_hour <= 23:
    config.report_hour = None
if config.max_days_ahead < config.min_days_ahead:
    config.max_days_ahead = config.min_days_ahead + 30

CURRENCY = "₸"

# Chegara o'tish punktlari (Qozog'iston — Xitoy).
# Kalit — ichki kod (o'zgartirmang), qiymat — botda ko'rinadigan nom.
CHECKPOINTS: dict[str, str] = {
    "khorgos": "Хоргос",
    "dulata": "Дулата",
    "alashankou": "Алашанькоу",
}

# Shu punktlarning cgr.qoldau.kz saytidagi (Qozog'iston tomonidagi) nomlari — avto-band qilish uchun.
# Saytdagi ro'yxat bilan solishtirib, kerak bo'lsa tuzating.
CHECKPOINT_SITE_NAMES: dict[str, str] = {
    "khorgos": "Нур Жолы",
    "dulata": "Кольжат",
    "alashankou": "Достык",
}

DIRECTIONS: tuple[str, ...] = ("in", "out")  # in — Qozog'istonga kirish, out — chiqish

# Sana tanlashdagi tezkor tugmalar: necha kundan keyin
QUICK_DAYS: tuple[int, ...] = (7, 14, 21, 30)
