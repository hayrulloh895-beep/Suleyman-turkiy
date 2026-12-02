from datetime import date, timedelta

from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .config import CHECKPOINTS, DIRECTIONS, VEHICLE_TYPES, config

BTN_BOOK = "🚗 Navbat olish"
BTN_MY = "📋 Mening arizalarim"
BTN_HELP = "ℹ️ Yordam"
BTN_OPERATOR = "📞 Operator"
BTN_CANCEL = "❌ Bekor qilish"
BTN_SKIP = "⏭ O'tkazib yuborish"

WEEKDAYS = ["Du", "Se", "Cho", "Pa", "Ju", "Sha", "Ya"]


def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_BOOK)],
        [KeyboardButton(text=BTN_MY), KeyboardButton(text=BTN_HELP)],
        [KeyboardButton(text=BTN_OPERATOR)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text="⚙️ Admin panel")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_kb(skip: bool = False) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=BTN_SKIP)]] if skip else []
    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)],
            [KeyboardButton(text=BTN_CANCEL)],
        ],
        resize_keyboard=True,
    )


def _choice_kb(prefix: str, items: dict[str, str], cols: int = 1) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, title in items.items():
        b.button(text=title, callback_data=f"{prefix}:{key}")
    b.adjust(cols)
    return b.as_markup()


def checkpoints_kb() -> InlineKeyboardMarkup:
    return _choice_kb("cp", CHECKPOINTS, cols=2)


def directions_kb() -> InlineKeyboardMarkup:
    return _choice_kb("dir", DIRECTIONS)


def vehicles_kb() -> InlineKeyboardMarkup:
    return _choice_kb("veh", VEHICLE_TYPES)


def dates_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    today = date.today()
    for i in range(config.days_ahead):
        d = today + timedelta(days=i)
        b.button(text=f"{d:%d.%m} ({WEEKDAYS[d.weekday()]})", callback_data=f"date:{d.isoformat()}")
    b.adjust(3)
    return b.as_markup()


def confirm_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Tasdiqlash", callback_data="confirm:yes")
    b.button(text="✏️ Qaytadan", callback_data="confirm:restart")
    b.button(text="❌ Bekor qilish", callback_data="confirm:no")
    b.adjust(1, 2)
    return b.as_markup()


def payment_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if config.payment_provider_token:
        b.button(text="💳 Click / Payme orqali to'lash", callback_data=f"pay:online:{req_id}")
    if config.card_number:
        b.button(text="🏦 Kartaga o'tkazma (chek bilan)", callback_data=f"pay:card:{req_id}")
    b.button(text="🚫 Arizani bekor qilish", callback_data=f"ucancel:{req_id}")
    b.adjust(1)
    return b.as_markup()


def payment_check_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ To'lov tushdi", callback_data=f"paycheck:ok:{req_id}")
    b.button(text="❌ To'lov topilmadi", callback_data=f"paycheck:no:{req_id}")
    b.adjust(2)
    return b.as_markup()


def user_request_kb(req_id: int, status: str) -> InlineKeyboardMarkup | None:
    if status == "unpaid":
        return payment_kb(req_id)
    if status not in ("new", "manual"):
        return None
    b = InlineKeyboardBuilder()
    b.button(text="🚫 Arizani bekor qilish", callback_data=f"ucancel:{req_id}")
    return b.as_markup()


def admin_request_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🤖 Saytda avto-band qilish", callback_data=f"adm:auto:{req_id}")
    b.button(text="✅ Navbat olindi", callback_data=f"adm:done:{req_id}")
    b.button(text="👨‍💼 Qo'lda olaman", callback_data=f"adm:manual:{req_id}")
    b.button(text="❌ Rad etish", callback_data=f"adm:reject:{req_id}")
    b.adjust(1, 2, 1)
    return b.as_markup()


def admin_panel_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📥 Kutilayotgan arizalar", callback_data="panel:pending")
    b.button(text="📊 Statistika", callback_data="panel:stats")
    b.button(text="🔐 Sayt sessiyasini tekshirish", callback_data="panel:session")
    b.button(text="💰 Hamyon balansi", callback_data="panel:balance")
    b.adjust(1)
    return b.as_markup()
