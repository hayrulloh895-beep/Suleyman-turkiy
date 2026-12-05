import re
from datetime import date, timedelta

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import availability, db, keyboards as kb
from ..config import CHECKPOINTS, DIRECTIONS, config
from ..i18n import t
from ..notify import notify_admins_new, notify_admins_text
from ..texts import fmt_date, fmt_sum, request_card
from .payment import payment_required, show_payment

router = Router(name="client")
log = logging.getLogger(__name__)

# Kirill harflarini lotinga (davlat raqamlarida ko'p ishlatiladiganlari)
CYR2LAT = str.maketrans("АВЕКМНОРСТУХ", "ABEKMHOPCTYX")
PLATE_RE = re.compile(r"^[A-Z0-9]{5,12}$")
DATE_RE = re.compile(r"^\s*(\d{1,2})[./\-\s](\d{1,2})(?:[./\-\s](\d{2,4}))?\s*$")


class Booking(StatesGroup):
    name = State()
    truck = State()
    trailer = State()
    direction = State()
    checkpoint = State()
    date = State()
    confirm = State()


class ReDate(StatesGroup):
    """Saytda joy topilmaganda — mavjud ariza uchun yangi sana tanlash."""
    date = State()


DATE_STATES = StateFilter(Booking.date, ReDate.date)


def is_admin(uid: int) -> bool:
    return uid in config.admin_ids


def menu(uid: int):
    return kb.main_menu(is_admin(uid))


def normalize_plate(text: str) -> str | None:
    p = re.sub(r"[\s\-_.]", "", text.upper()).translate(CYR2LAT)
    return p if PLATE_RE.match(p) else None


def parse_date(text: str) -> date | None:
    """'25.12', '25.12.2026', '25/12/26' kabi yozuvlarni tushunadi."""
    m = DATE_RE.match(text or "")
    if not m:
        return None
    day, month, year = int(m[1]), int(m[2]), m[3]
    today = date.today()
    if year:
        year = int(year) + (2000 if len(year) == 2 else 0)
    else:
        year = today.year
    try:
        d = date(year, month, day)
    except ValueError:
        return None
    if not m[3] and d < today:  # yil yozilmagan va sana o'tib ketgan bo'lsa — keyingi yil
        try:
            d = date(year + 1, month, day)
        except ValueError:
            return None
    return d


def date_bounds_text() -> dict:
    lo, hi = kb.date_range()
    example = min(hi, max(lo, date.today() + timedelta(days=20)))
    return {"min": f"{lo:%d.%m.%Y}", "max": f"{hi:%d.%m.%Y}", "example": f"{example:%d.%m.%Y}"}


def free_text(checkpoint: str, direction: str, when, days: dict) -> str:
    """Saytdagi bo'sh kunlar ro'yxati (matn)."""
    lines = [t("free_title", checkpoint=CHECKPOINTS.get(checkpoint, checkpoint),
               direction=t("dir_" + direction), time=f"{when:%H:%M}")]
    for d in sorted(days)[:30]:
        n = days[d]
        lines.append(t("free_line_n", date=fmt_date(d), n=n) if n else t("free_line", date=fmt_date(d)))
    if not days:
        lines.append(t("free_none", days=_avail_days()))
    return "\n".join(lines)


def _avail_days() -> int:
    try:
        from ..qoldau.client import qoldau
        return int(qoldau.scenario().get("availability", {}).get("days", 30))
    except Exception:  # noqa: BLE001
        return 30


async def notify_watcher(bot: Bot, uid: int, checkpoint: str, direction: str, days: dict) -> None:
    """Fon jarayoni: "bo'sh kun chiqsa xabar bering" degan mijozga yozadi."""
    from datetime import datetime
    try:
        await bot.send_message(uid, t("watch_found") + free_text(checkpoint, direction, datetime.now(), days)
                               + t("free_hint"))
    except Exception as e:  # noqa: BLE001
        log.warning("Obunachiga yuborilmadi %s: %s", uid, e)


async def show_free_dates_for_booking(message: Message, state: FSMContext, checkpoint: str, direction: str,
                                      req_id: int | None = None) -> None:
    """Ariza (yoki sanani almashtirish) uchun saytdagi bo'sh kunlarni tugma qilib ko'rsatadi.
    Sayt javob bermasa — eski usul: mijoz oxirgi sanani o'zi tanlaydi."""
    wait = await message.answer(t("free_checking"))
    try:
        when, days = await availability.get(checkpoint, direction)
    except Exception as e:  # noqa: BLE001
        log.warning("Bo'sh kunlarni olib bo'lmadi: %s", e)
        await state.update_data(date_mode=None)
        text = t("redate_ask", id=req_id, **date_bounds_text()) if req_id else t("ask_date", **date_bounds_text())
        await wait.edit_text(t("site_unavailable_fallback") + "\n\n" + text, reply_markup=kb.quick_dates_kb())
        return
    await state.update_data(date_mode="exact")
    head = (f"📅 <b>Заявка №{req_id}.</b> " if req_id else "") + (
        t("ask_free_date") if days else t("ask_free_date_none", days=_avail_days()))
    await wait.edit_text(head, reply_markup=kb.free_dates_kb(days, "adate", checkpoint, direction))


# ---------- Start va menyu ----------

@router.message(CommandStart())
async def start(msg: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    await msg.answer(
        t("welcome", name=msg.from_user.first_name or "", checkpoints=" • ".join(CHECKPOINTS.values())),
        reply_markup=menu(msg.from_user.id),
    )


@router.message(F.text == t("btn_cancel"))
async def cancel(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer(t("cancelled"), reply_markup=menu(msg.from_user.id))


@router.message(Command("help"))
@router.message(F.text == t("btn_help"))
async def help_(msg: Message):
    await msg.answer(t("help"))


@router.message(F.text == t("btn_operator"))
async def operator(msg: Message):
    text = t("operator_info")
    if config.operator_phone:
        text += t("operator_phone", phone=config.operator_phone)
    text += t("operator_write")
    await msg.answer(text)


@router.message(F.text == t("btn_my"))
async def my_requests(msg: Message):
    items = await db.user_requests(msg.from_user.id)
    if not items:
        await msg.answer(t("no_requests"))
        return
    for r in items:
        await msg.answer(request_card(r), reply_markup=kb.user_request_kb(r["id"], r["status"]))


@router.callback_query(F.data.startswith("ucancel:"))
async def user_cancel(cb: CallbackQuery, state: FSMContext, bot: Bot):
    req_id = int(cb.data.split(":")[1])
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id or r["status"] not in ("unpaid", "new", "manual", "no_slots"):
        await cb.answer(t("cannot_cancel"), show_alert=True)
        return
    await db.set_status(req_id, "cancelled")
    await state.clear()
    await cb.message.edit_text(request_card(await db.get_request(req_id)))
    await cb.message.answer(t("request_cancelled"), reply_markup=menu(cb.from_user.id))
    if r["paid"]:
        await cb.answer(t("cancelled_refund"), show_alert=True)
        await notify_admins_text(
            bot, f"🚫💸 Клиент отменил ОПЛАЧЕННУЮ заявку №{req_id} — нужно вернуть "
                 f"<b>{fmt_sum(r['price'])}</b> ({r['payment_ref']}).",
        )
    else:
        await cb.answer()
        if r["status"] != "unpaid":
            await notify_admins_text(bot, f"🚫 Клиент отменил заявку №{req_id}.")


# ---------- Navbat olish: 1) ФИО  2) tyagach  3) pritsep  4) yo'nalish  5) punkt  6) sana ----------

@router.message(F.text == t("btn_book"))
async def book_start(msg: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    await msg.answer(t("book_started"), reply_markup=kb.cancel_kb())
    await msg.answer(t("ask_name"))
    await state.set_state(Booking.name)


@router.message(Booking.name, F.text)
async def got_name(msg: Message, state: FSMContext):
    name = " ".join(msg.text.split())
    if len(name) < 5 or len(name.split()) < 2 or any(ch.isdigit() for ch in name) or len(name) > 80:
        await msg.answer(t("bad_name"))
        return
    await state.update_data(driver_name=name)
    await msg.answer(t("ask_truck"))
    await state.set_state(Booking.truck)


@router.message(Booking.truck, F.text)
async def got_truck(msg: Message, state: FSMContext):
    plate = normalize_plate(msg.text)
    if not plate:
        await msg.answer(t("bad_plate"))
        return
    await state.update_data(plate=plate)
    await msg.answer(t("ask_trailer"), reply_markup=kb.cancel_kb(no_trailer=True))
    await state.set_state(Booking.trailer)


@router.message(Booking.trailer, F.text)
async def got_trailer(msg: Message, state: FSMContext):
    if msg.text == t("btn_no_trailer"):
        trailer = None
    else:
        trailer = normalize_plate(msg.text)
        if not trailer:
            await msg.answer(t("bad_plate"))
            return
    await state.update_data(trailer=trailer)
    await msg.answer("👍", reply_markup=kb.cancel_kb())
    await msg.answer(t("ask_direction"), reply_markup=kb.directions_kb())
    await state.set_state(Booking.direction)


@router.callback_query(Booking.direction, F.data.startswith("dir:"))
async def got_direction(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    if key not in DIRECTIONS:
        await cb.answer()
        return
    await state.update_data(direction=key)
    await cb.message.edit_text(f"{t('card_direction')}: <b>{t('dir_' + key)}</b>")
    await cb.message.answer(t("ask_checkpoint"), reply_markup=kb.checkpoints_kb())
    await state.set_state(Booking.checkpoint)
    await cb.answer()


@router.callback_query(Booking.checkpoint, F.data.startswith("cp:"))
async def got_checkpoint(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    if key not in CHECKPOINTS:
        await cb.answer(t("stale_button"), show_alert=True)
        return
    await state.update_data(checkpoint=key)
    await cb.message.edit_text(f"{t('card_checkpoint')}: <b>{CHECKPOINTS[key]}</b>")
    await state.set_state(Booking.date)
    await cb.answer()
    if availability.enabled():
        # Mijoz faqat saytda joy bor kunlardan tanlaydi
        await show_free_dates_for_booking(cb.message, state, key, (await state.get_data())["direction"])
    else:
        await cb.message.answer(t("ask_date", **date_bounds_text()), reply_markup=kb.quick_dates_kb())


@router.callback_query(DATE_STATES, F.data.startswith("cal:"))
async def show_calendar(cb: CallbackQuery):
    year, month = map(int, cb.data.split(":", 1)[1].split("-"))
    await cb.message.edit_text(t("ask_date_calendar", **date_bounds_text()), reply_markup=kb.calendar_kb(year, month))
    await cb.answer()


@router.callback_query(DATE_STATES, F.data == "quick")
async def back_to_quick(cb: CallbackQuery, state: FSMContext):
    if await state.get_state() == ReDate.date.state:
        text = t("redate_ask", id=(await state.get_data())["req_id"], **date_bounds_text())
    else:
        text = t("ask_date", **date_bounds_text())
    await cb.message.edit_text(text, reply_markup=kb.quick_dates_kb())
    await cb.answer()


async def _set_date(message: Message, state: FSMContext, d: date, uid: int) -> None:
    if await state.get_state() == ReDate.date.state:
        await _redate(message, state, d, uid)
        return
    await state.update_data(date=d.strftime("%d.%m.%Y"))
    data = await state.get_data()
    preview = request_card({**data, "id": "—", "status": "new", "tg_id": uid,
                            "price": config.price if payment_required(config.price) else 0})
    await message.answer(preview + "\n\n" + t("confirm_q"), reply_markup=kb.confirm_kb())
    await state.set_state(Booking.confirm)


@router.callback_query(DATE_STATES, F.data.startswith("date:"))
async def got_date(cb: CallbackQuery, state: FSMContext):
    d = date.fromisoformat(cb.data.split(":", 1)[1])
    lo, hi = kb.date_range()
    if not lo <= d <= hi:
        await cb.answer(t("stale_button"), show_alert=True)
        return
    await cb.message.edit_text(f"{t('card_date')}: <b>{fmt_date(d)}</b>")
    await _set_date(cb.message, state, d, cb.from_user.id)
    await cb.answer()


@router.message(DATE_STATES, F.text)
async def got_date_text(msg: Message, state: FSMContext):
    if (await state.get_data()).get("date_mode") == "exact":
        await msg.answer(t("pick_from_list"))  # sanani o'zi yozish yo'q — faqat ro'yxatdan
        return
    d = parse_date(msg.text)
    lo, hi = kb.date_range()
    if not d or not lo <= d <= hi:
        await msg.answer(t("bad_date", **date_bounds_text()))
        return
    await msg.answer(f"{t('card_date')}: <b>{fmt_date(d)}</b>")
    await _set_date(msg, state, d, msg.from_user.id)


@router.callback_query(Booking.confirm, F.data.startswith("confirm:"))
async def got_confirm(cb: CallbackQuery, state: FSMContext, bot: Bot):
    action = cb.data.split(":", 1)[1]
    if action == "no":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer(t("request_cancelled"), reply_markup=menu(cb.from_user.id))
    elif action == "restart":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer(t("ask_name"), reply_markup=kb.cancel_kb())
        await state.set_state(Booking.name)
    else:
        data = await state.get_data()
        await state.clear()
        need_pay = payment_required(config.price)
        req_id = await db.create_request({
            **data, "tg_id": cb.from_user.id, "vehicle_type": "truck", "phone": "",
            "price": config.price if need_pay else 0, "status": "unpaid" if need_pay else "new",
        })
        await cb.message.edit_text(request_card(await db.get_request(req_id)))
        if need_pay:
            # Oxirgi bosqich — karta va to'lov
            await show_payment(cb.message, state, req_id)
        else:
            await cb.message.answer(t("request_accepted", id=req_id), reply_markup=menu(cb.from_user.id))
            await notify_admins_new(bot, req_id)
    await cb.answer()


# ---------- Saytda joy bo'lmasa: boshqa sana tanlash ----------

@router.callback_query(F.data.startswith("redate:"))
async def redate_start(cb: CallbackQuery, state: FSMContext):
    req_id = int(cb.data.split(":")[1])
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id or r["status"] != "no_slots":
        await cb.answer(t("redate_not_allowed"), show_alert=True)
        return
    await state.clear()
    await state.set_state(ReDate.date)
    await state.update_data(req_id=req_id, checkpoint=r["checkpoint"], direction=r["direction"])
    await cb.message.answer("📅", reply_markup=kb.cancel_kb())
    await cb.answer()
    if availability.enabled():
        await show_free_dates_for_booking(cb.message, state, r["checkpoint"], r["direction"], req_id)
    else:
        await cb.message.answer(t("redate_ask", id=req_id, **date_bounds_text()), reply_markup=kb.quick_dates_kb())


async def _redate(message: Message, state: FSMContext, d: date, uid: int) -> None:
    data = await state.get_data()
    req_id = data.get("req_id")
    await state.clear()
    r = await db.get_request(req_id) if req_id else None
    if not r or r["tg_id"] != uid or not await db.change_date(req_id, d.strftime("%d.%m.%Y"), data.get("date_mode")):
        await message.answer(t("redate_not_allowed"), reply_markup=menu(uid))
        return
    done_key = "redate_done_exact" if data.get("date_mode") == "exact" else "redate_done"
    await message.answer(t(done_key, id=req_id, date=fmt_date(d)), reply_markup=menu(uid))
    # Adminlarga yangi sana bilan qayta yuboriladi; AUTO_BOOK=1 bo'lsa bot o'zi qayta urinadi
    await notify_admins_new(message.bot, req_id)


# ---------- Saytdagi bo'sh kunlar ----------

@router.callback_query(DATE_STATES, F.data.startswith("adate:"))
async def got_free_date(cb: CallbackQuery, state: FSMContext):
    d = date.fromisoformat(cb.data.split(":", 1)[1])
    data = await state.get_data()
    try:
        _, days = await availability.get(data["checkpoint"], data["direction"])
    except Exception:  # noqa: BLE001
        days = {d: None}  # sayt javob bermasa — tanlovni qabul qilamiz, band qilishda tekshiriladi
    if d not in days:
        await cb.answer(t("date_taken"), show_alert=True)
        return
    await state.update_data(date_mode="exact")
    await cb.message.edit_text(f"{t('card_date_exact')}: <b>{fmt_date(d)}</b>")
    await _set_date(cb.message, state, d, cb.from_user.id)
    await cb.answer()


@router.callback_query(F.data.startswith("fref:"))
async def refresh_free_dates(cb: CallbackQuery, state: FSMContext):
    _, prefix, checkpoint, direction = cb.data.split(":")
    if prefix == "adate" and await state.get_state() not in (Booking.date.state, ReDate.date.state):
        await cb.answer(t("stale_button"), show_alert=True)
        return
    await cb.answer(t("free_checking"))
    try:
        when, days = await availability.get(checkpoint, direction, force=True)
    except Exception:  # noqa: BLE001
        await cb.message.answer(t("free_error"))
        return
    if prefix == "adate":
        text = t("ask_free_date") if days else t("ask_free_date_none", days=_avail_days())
    else:
        text = free_text(checkpoint, direction, when, days) + (t("free_hint") if days else "")
    try:
        await cb.message.edit_text(text, reply_markup=kb.free_dates_kb(days, "" if prefix == "view" else prefix,
                                                                       checkpoint, direction))
    except Exception:  # noqa: BLE001 — matn o'zgarmagan bo'lsa Telegram xato beradi
        pass


@router.callback_query(F.data.startswith("watch:"))
async def watch_free_dates(cb: CallbackQuery):
    _, checkpoint, direction = cb.data.split(":")
    await db.add_watch(cb.from_user.id, checkpoint, direction)
    await cb.answer(t("watch_ok"), show_alert=True)


@router.message(F.text == t("btn_free_dates"))
async def free_dates_menu(msg: Message):
    await msg.answer(t("free_ask_direction"), reply_markup=kb.free_directions_kb())


@router.callback_query(F.data.startswith("fdir:"))
async def free_dates_direction(cb: CallbackQuery):
    direction = cb.data.split(":")[1]
    await cb.message.edit_text(f"{t('card_direction')}: <b>{t('dir_' + direction)}</b>\n\n" + t("free_ask_checkpoint"),
                               reply_markup=kb.free_checkpoints_kb(direction))
    await cb.answer()


@router.callback_query(F.data.startswith("fcp:"))
async def free_dates_show(cb: CallbackQuery):
    _, direction, checkpoint = cb.data.split(":")
    await cb.answer()
    await cb.message.edit_text(t("free_checking"))
    try:
        when, days = await availability.get(checkpoint, direction)
    except Exception:  # noqa: BLE001
        await cb.message.edit_text(t("free_error"))
        return
    await cb.message.edit_text(free_text(checkpoint, direction, when, days) + (t("free_hint") if days else ""),
                               reply_markup=kb.free_dates_kb(days, "", checkpoint, direction))


@router.callback_query(F.data == kb.NOOP)
async def noop(cb: CallbackQuery):
    await cb.answer()


@router.callback_query(F.data.regexp(r"^(cp|dir|date|adate|cal|quick|confirm)"))
async def stale_button(cb: CallbackQuery):
    await cb.answer(t("stale_button"), show_alert=True)


@router.message(DATE_STATES)
@router.message(Booking.direction)
@router.message(Booking.checkpoint)
@router.message(Booking.confirm)
async def use_buttons(msg: Message, state: FSMContext):
    # Tugma kutilayotganda boshqa narsa yozilsa — savolni qayta ko'rsatamiz
    current = await state.get_state()
    if current == Booking.direction.state:
        await msg.answer(t("ask_direction"), reply_markup=kb.directions_kb())
    elif current == Booking.checkpoint.state:
        await msg.answer(t("ask_checkpoint"), reply_markup=kb.checkpoints_kb())
    elif current == Booking.confirm.state:
        await msg.answer(t("confirm_q"), reply_markup=kb.confirm_kb())
    elif (await state.get_data()).get("date_mode") == "exact":
        await msg.answer(t("pick_from_list"))
    else:
        await msg.answer(t("bad_date", **date_bounds_text()))

