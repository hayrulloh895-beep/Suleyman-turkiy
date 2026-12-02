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
    return [int(x) for x in re.findall(r"-?\d{5,}", raw or "")]


def _one_id(raw: str | None) -> int | None:
    ids = _ids(raw or "")
    return ids[0] if ids else None


@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: list[int] = field(default_factory=lambda: _ids(os.getenv("ADMIN_IDS", "")))
    admin_chat_id: int | None = _one_id(os.getenv("ADMIN_CHAT_ID"))
    operator_phone: str = os.getenv("OPERATOR_PHONE", "")
    qoldau_base_url: str = os.getenv("QOLDAU_BASE_URL", "https://cgr.qoldau.kz").rstrip("/")
    auto_book: bool = os.getenv("AUTO_BOOK", "0") == "1"
    headless: bool = os.getenv("HEADLESS", "1") == "1"
    days_ahead: int = int(os.getenv("DAYS_AHEAD", "7"))
    payment_provider_token: str = os.getenv("PAYMENT_PROVIDER_TOKEN", "")
    card_number: str = os.getenv("CARD_NUMBER", "")
    card_holder: str = os.getenv("CARD_HOLDER", "")
    prices: dict[str, int] = field(default_factory=lambda: {
        "truck": int(os.getenv("PRICE_TRUCK", "0")),
        "car": int(os.getenv("PRICE_CAR", "0")),
        "bus": int(os.getenv("PRICE_BUS", "0")),
    })
    db_path: Path = DATA_DIR / "bot.db"
    storage_state: Path = DATA_DIR / "qoldau_session.json"
    scenario_path: Path = BASE_DIR / "qoldau_scenario.json"
    screenshots_dir: Path = DATA_DIR / "screenshots"


config = Config()
config.screenshots_dir.mkdir(exist_ok=True)

# Chegara o'tish punktlari. O'zingizga keraklilarini qo'shing/o'chiring.
# Kalit - ichki kod, qiymat - ko'rsatiladigan nom (saytdagi nom bilan bir xil bo'lgani ma'qul).
CHECKPOINTS: dict[str, str] = {
    "zhibek_zholy": "Жибек жолы (Ғишт кўприк)",
    "kazygurt": "Казыгурт",
    "atameken": "Атамекен",
    "kaplanbek": "Капланбек",
    "syrdarya": "Сырдария",
    "tazhen": "Тажен",
}

VEHICLE_TYPES: dict[str, str] = {
    "truck": "🚛 Yuk mashinasi",
    "car": "🚗 Yengil avtomobil",
    "bus": "🚌 Avtobus",
}

DIRECTIONS: dict[str, str] = {
    "in": "⬅️ Qozog'istonga kirish",
    "out": "➡️ Qozog'istondan chiqish",
}
