import calendar
from datetime import date, timedelta

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .config import CHECKPOINTS, DIRECTIONS, QUICK_DAYS, config
from .i18n import TEXTS, t

ADMIN_PANEL_BTN = "⚙️ Админ-панель"
NOOP = "noop"


# ---------- Mijoz klaviaturalari ----------

def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    from .availability import enabled as free_dates_enabled
    rows = [[KeyboardButton(text=t("btn_book"))]]
    if free_dates_enabled():
        rows.append([KeyboardButton(text=t("btn_free_dates"))])
    rows += [
        [KeyboardButton(text=t("btn_my")), KeyboardButton(text=t("btn_help"))],
        [KeyboardButton(text=t("btn_operator"))],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=ADMIN_PANEL_BTN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_kb(no_trailer: bool = False) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=t("btn_no_trailer"))]] if no_trailer else []
    rows.append([KeyboardButton(text=t("btn_cancel"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def directions_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key in DIRECTIONS:
        b.button(text=t(f"dir_{key}"), callback_data=f"dir:{key}")
    b.adjust(1)
    return b.as_markup()


def checkpoints_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, title in CHECKPOINTS.items():
        b.button(text=f"🛂 {title}", callback_data=f"cp:{key}")
    b.adjust(1)
    return b.as_markup()


def date_range() -> tuple[date, date]:
    today = date.today()
    return today + timedelta(days=config.min_days_ahead), today + timedelta(days=config.max_days_ahead)


def _short(d: date) -> str:
    return f"{d:%d.%m} ({TEXTS['weekdays'][d.weekday()]})"


def quick_dates_kb() -> InlineKeyboardMarkup:
    lo, hi = date_range()
    b = InlineKeyboardBuilder()
    for n in QUICK_DAYS:
        d = date.today() + timedelta(days=n)
        if lo <= d <= hi:
            label = TEXTS.get(f"quick_{n}") or t("quick_n", n=n)
            b.button(text=f"{label} — {_short(d)}", callback_data=f"date:{d.isoformat()}")
    b.button(text=t("btn_calendar"), callback_data=f"cal:{lo:%Y-%m}")
    b.adjust(1)
    return b.as_markup()


def free_dates_kb(days: dict, prefix: str, checkpoint: str, direction: str) -> InlineKeyboardMarkup:
    """Saytda joy bor kunlar tugmalari. prefix: "adate" (ariza uchun) yoki "" (faqat ko'rish)."""
    b = InlineKeyboardBuilder()
    sizes = []
    if prefix:
        for d in sorted(days)[:30]:
            n = days[d]
            b.button(text=f"✅ {_short(d)}" + (f" · {n}" if n else ""), callback_data=f"{prefix}:{d.isoformat()}")
        sizes = [2] * ((min(len(days), 30) + 1) // 2)
    if not days:
        b.button(text=t("btn_watch"), callback_data=f"watch:{checkpoint}:{direction}")
        sizes.append(1)
    b.button(text=t("btn_refresh"), callback_data=f"fref:{prefix or 'view'}:{checkpoint}:{direction}")
    sizes.append(1)
    b.adjust(*sizes)
    return b.as_markup()


def free_directions_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key in DIRECTIONS:
        b.button(text=t("dir_" + key), callback_data=f"fdir:{key}")
    b.adjust(1)
    return b.as_markup()


def free_checkpoints_kb(direction: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, title in CHECKPOINTS.items():
        b.button(text=f"🛂 {title}", callback_data=f"fcp:{direction}:{key}")
    b.adjust(1)
    return b.as_markup()


def calendar_kb(year: int, month: int) -> InlineKeyboardMarkup:
    """Oylik kalendar. Ruxsat etilgan oraliqdagi kunlargina bosiladi."""
    lo, hi = date_range()
    noop = lambda text: InlineKeyboardButton(text=text, callback_data=NOOP)  # noqa: E731
    rows = [[noop(f"{TEXTS['months'][month - 1]} {year}")], [noop(wd) for wd in TEXTS["weekdays"]]]
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(year, month):
        row = []
        for d in week:
            if d.month != month:
                row.append(noop(" "))
            elif lo <= d <= hi:
                row.append(InlineKeyboardButton(text=str(d.day), callback_data=f"date:{d.isoformat()}"))
            else:
                row.append(noop("·"))
        rows.append(row)
    first = date(year, month, 1)
    prev_last = first - timedelta(days=1)
    next_first = date(year + (month == 12), month % 12 + 1, 1)
    nav = [
        InlineKeyboardButton(text="◀️", callback_data=f"cal:{prev_last:%Y-%m}") if prev_last >= lo else noop(" "),
        InlineKeyboardButton(text="▶️", callback_data=f"cal:{next_first:%Y-%m}") if next_first <= hi else noop(" "),
    ]
    rows.append(nav)
    rows.append([InlineKeyboardButton(text=t("btn_quick"), callback_data="quick")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t("btn_confirm"), callback_data="confirm:yes")
    b.button(text=t("btn_restart"), callback_data="confirm:restart")
    b.button(text=t("btn_cancel"), callback_data="confirm:no")
    b.adjust(1, 2)
    return b.as_markup()


def payment_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t("btn_cancel_request"), callback_data=f"ucancel:{req_id}")
    return b.as_markup()


def user_request_kb(req_id: int, status: str) -> InlineKeyboardMarkup | None:
    b = InlineKeyboardBuilder()
    if status == "unpaid":
        b.button(text=t("btn_pay"), callback_data=f"pay:{req_id}")
    if status == "no_slots":
        b.button(text=t("btn_redate"), callback_data=f"redate:{req_id}")
    if status in ("unpaid", "new", "manual", "no_slots"):
        b.button(text=t("btn_cancel_request"), callback_data=f"ucancel:{req_id}")
        b.adjust(1)
        return b.as_markup()
    return None


# ---------- Admin klaviaturalari ----------

def payment_check_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Оплата поступила", callback_data=f"paycheck:ok:{req_id}")
    b.button(text="❌ Оплаты нет", callback_data=f"paycheck:no:{req_id}")
    b.adjust(2)
    return b.as_markup()


def admin_request_kb(req_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🤖 Забронировать на сайте автоматически", callback_data=f"adm:auto:{req_id}")
    b.button(text="✅ Очередь получена", callback_data=f"adm:done:{req_id}")
    b.button(text="👨‍💼 Беру в работу", callback_data=f"adm:manual:{req_id}")
    b.button(text="❌ Отклонить", callback_data=f"adm:reject:{req_id}")
    b.adjust(1, 2, 1)
    return b.as_markup()


def admin_panel_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📥 Заявки в ожидании", callback_data="panel:pending")
    b.button(text="📊 Статистика по месяцам", callback_data="panel:stats")
    b.button(text="💵 Платежи и доход", callback_data="panel:payments")
    b.button(text="🔐 Проверить вход на сайт", callback_data="panel:session")
    b.button(text="💰 Баланс кошелька на сайте", callback_data="panel:balance")
    b.adjust(1)
    return b.as_markup()
