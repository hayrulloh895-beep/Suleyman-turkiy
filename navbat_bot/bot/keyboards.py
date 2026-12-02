from datetime import date, timedelta

from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .config import CHECKPOINTS, DIRECTIONS, VEHICLE_TYPES, config
from .i18n import LANGS, TEXTS, t

ADMIN_PANEL_BTN = "⚙️ Admin panel"


# ---------- Mijoz klaviaturalari (tanlangan tilda) ----------

def main_menu(lang: str, is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=t(lang, "btn_book"))],
        [KeyboardButton(text=t(lang, "btn_my")), KeyboardButton(text=t(lang, "btn_help"))],
        [KeyboardButton(text=t(lang, "btn_operator")), KeyboardButton(text=t(lang, "btn_lang"))],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=ADMIN_PANEL_BTN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def lang_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for code, title in LANGS.items():
        b.button(text=title, callback_data=f"lang:{code}")
    b.adjust(1)
    return b.as_markup()


def cancel_kb(lang: str, skip: bool = False) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=t(lang, "btn_skip"))]] if skip else []
    rows.append([KeyboardButton(text=t(lang, "btn_cancel"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def phone_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "btn_send_phone"), request_contact=True)],
            [KeyboardButton(text=t(lang, "btn_cancel"))],
        ],
        resize_keyboard=True,
    )


def checkpoints_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, title in CHECKPOINTS.items():
        b.button(text=title, callback_data=f"cp:{key}")
    b.adjust(2)
    return b.as_markup()


def directions_kb(lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key in DIRECTIONS:
        b.button(text=t(lang, f"dir_{key}"), callback_data=f"dir:{key}")
    b.adjust(1)
    return b.as_markup()


def vehicles_kb(lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key in VEHICLE_TYPES:
        b.button(text=t(lang, f"veh_{key}"), callback_data=f"veh:{key}")
    b.adjust(1)
    return b.as_markup()


def dates_kb(lang: str) -> InlineKeyboardMarkup:
    weekdays = TEXTS["weekdays"].get(lang) or TEXTS["weekdays"]["uz"]
    b = InlineKeyboardBuilder()
    today = date.today()
    for i in range(config.days_ahead):
        d = today + timedelta(days=i)
        b.button(text=f"{d:%d.%m} ({weekdays[d.weekday()]})", callback_data=f"date:{d.isoformat()}")
    b.adjust(3)
    return b.as_markup()


def confirm_kb(lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "btn_confirm"), callback_data="confirm:yes")
    b.button(text=t(lang, "btn_restart"), callback_data="confirm:restart")
    b.button(text=t(lang, "btn_cancel"), callback_data="confirm:no")
    b.adjust(1, 2)
    return b.as_markup()


def payment_kb(req_id: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if config.payment_provider_token:
        b.button(text=t(lang, "btn_pay_online"), callback_data=f"pay:online:{req_id}")
    if config.card_number:
        b.button(text=t(lang, "btn_pay_card"), callback_data=f"pay:card:{req_id}")
    b.button(text=t(lang, "btn_cancel_request"), callback_data=f"ucancel:{req_id}")
    b.adjust(1)
    return b.as_markup()


def user_request_kb(req_id: int, status: str, lang: str) -> InlineKeyboardMarkup | None:
    if status == "unpaid":
        return payment_kb(req_id, lang)
    if status not in ("new", "manual"):
        return None
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "btn_cancel_request"), callback_data=f"ucancel:{req_id}")
    return b.as_markup()


# ---------- Admin klaviaturalari (o'zbekcha) ----------

def payment_check_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ To'lov tushdi", callback_data=f"paycheck:ok:{req_id}")
    b.button(text="❌ To'lov topilmadi", callback_data=f"paycheck:no:{req_id}")
    b.adjust(2)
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
    b.button(text="💵 To'lovlar va tushum", callback_data="panel:payments")
    b.button(text="📊 Statistika", callback_data="panel:stats")
    b.button(text="🔐 Sayt sessiyasini tekshirish", callback_data="panel:session")
    b.button(text="💰 Saytdagi hamyon balansi", callback_data="panel:balance")
    b.adjust(1)
    return b.as_markup()
