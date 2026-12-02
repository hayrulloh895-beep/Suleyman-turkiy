import re
from datetime import date

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, config
from ..i18n import LANGS, t, variants
from ..notify import notify_admins_new, notify_admins_text
from ..texts import fmt_sum, request_card
from .payment import ask_payment, payment_required

router = Router(name="client")

# Kirill harflarini lotinga (raqamlarda ko'p ishlatiladiganlari)
CYR2LAT = str.maketrans("АВЕКМНОРСТУХ", "ABEKMHOPCTYX")
PLATE_RE = re.compile(r"^[A-Z0-9]{5,12}$")


class Booking(StatesGroup):
    checkpoint = State()
    direction = State()
    vehicle = State()
    plate = State()
    trailer = State()
    driver = State()
    phone = State()
    date = State()
    confirm = State()


def is_admin(uid: int) -> bool:
    return uid in config.admin_ids


def menu(lang: str, uid: int):
    return kb.main_menu(lang, is_admin(uid))


def normalize_plate(text: str) -> str | None:
    p = re.sub(r"[\s\-_.]", "", text.upper()).translate(CYR2LAT)
    return p if PLATE_RE.match(p) else None


# ---------- Start va til ----------

@router.message(CommandStart())
async def start(msg: Message, state: FSMContext, lang: str):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    if await db.get_lang(msg.from_user.id) is None:
        # Birinchi kirish — avval til tanlanadi
        await msg.answer(t(lang, "lang_pick"), reply_markup=kb.lang_kb())
        return
    await msg.answer(
        t(lang, "welcome", name=msg.from_user.first_name or ""),
        reply_markup=menu(lang, msg.from_user.id),
    )


@router.message(F.text.in_(variants("btn_lang")))
async def change_lang(msg: Message, lang: str):
    await msg.answer(t(lang, "lang_pick"), reply_markup=kb.lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def lang_chosen(cb: CallbackQuery, state: FSMContext):
    lang = cb.data.split(":", 1)[1]
    if lang not in LANGS:
        await cb.answer()
        return
    await state.clear()
    await db.upsert_user(cb.from_user.id, cb.from_user.username, cb.from_user.full_name)
    await db.set_lang(cb.from_user.id, lang)
    await cb.message.edit_text(t(lang, "lang_set"))
    await cb.message.answer(
        t(lang, "welcome", name=cb.from_user.first_name or ""),
        reply_markup=menu(lang, cb.from_user.id),
    )
    await cb.answer()


# ---------- Menyu bo'limlari ----------

@router.message(F.text.in_(variants("btn_cancel")))
async def cancel(msg: Message, state: FSMContext, lang: str):
    await state.clear()
    await msg.answer(t(lang, "cancelled"), reply_markup=menu(lang, msg.from_user.id))


@router.message(F.text.in_(variants("btn_help")))
async def help_(msg: Message, lang: str):
    await msg.answer(t(lang, "help"))


@router.message(F.text.in_(variants("btn_operator")))
async def operator(msg: Message, lang: str):
    text = t(lang, "operator_info")
    if config.operator_phone:
        text += t(lang, "operator_phone", phone=config.operator_phone)
    text += t(lang, "operator_write")
    await msg.answer(text)


@router.message(F.text.in_(variants("btn_my")))
async def my_requests(msg: Message, lang: str):
    items = await db.user_requests(msg.from_user.id)
    if not items:
        await msg.answer(t(lang, "no_requests"))
        return
    for r in items:
        await msg.answer(request_card(r, lang), reply_markup=kb.user_request_kb(r["id"], r["status"], lang))


@router.callback_query(F.data.startswith("ucancel:"))
async def user_cancel(cb: CallbackQuery, bot: Bot, lang: str):
    req_id = int(cb.data.split(":")[1])
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id or r["status"] not in ("unpaid", "new", "manual"):
        await cb.answer(t(lang, "cannot_cancel"), show_alert=True)
        return
    await db.set_status(req_id, "cancelled")
    await cb.message.edit_text(request_card(await db.get_request(req_id), lang))
    if r["paid"]:
        await cb.answer(t(lang, "cancelled_refund"), show_alert=True)
        await notify_admins_text(
            bot, f"🚫💸 Mijoz to'langan №{req_id} arizani bekor qildi — "
                 f"<b>{fmt_sum(r['price'])}</b> qaytarilishi kerak ({r['payment_method']}, ref: {r['payment_ref']}).",
        )
    else:
        await cb.answer(t(lang, "request_cancelled"))
        if r["status"] != "unpaid":
            await notify_admins_text(bot, f"🚫 Mijoz №{req_id} arizani bekor qildi.")


# ---------- Navbat olish jarayoni ----------

@router.message(F.text.in_(variants("btn_book")))
async def book_start(msg: Message, state: FSMContext, lang: str):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    await msg.answer(t(lang, "book_started"), reply_markup=kb.cancel_kb(lang))
    await msg.answer(t(lang, "ask_checkpoint"), reply_markup=kb.checkpoints_kb())
    await state.set_state(Booking.checkpoint)


@router.callback_query(Booking.checkpoint, F.data.startswith("cp:"))
async def got_checkpoint(cb: CallbackQuery, state: FSMContext, lang: str):
    key = cb.data.split(":", 1)[1]
    if key not in CHECKPOINTS:
        await cb.answer(t(lang, "stale_button"), show_alert=True)
        return
    await state.update_data(checkpoint=key)
    await cb.message.edit_text(f"{t(lang, 'card_checkpoint')}: <b>{CHECKPOINTS[key]}</b>")
    await cb.message.answer(t(lang, "ask_direction"), reply_markup=kb.directions_kb(lang))
    await state.set_state(Booking.direction)
    await cb.answer()


@router.callback_query(Booking.direction, F.data.startswith("dir:"))
async def got_direction(cb: CallbackQuery, state: FSMContext, lang: str):
    key = cb.data.split(":", 1)[1]
    await state.update_data(direction=key)
    await cb.message.edit_text(f"{t(lang, 'card_direction')}: <b>{t(lang, 'dir_' + key)}</b>")
    await cb.message.answer(t(lang, "ask_vehicle"), reply_markup=kb.vehicles_kb(lang))
    await state.set_state(Booking.vehicle)
    await cb.answer()


@router.callback_query(Booking.vehicle, F.data.startswith("veh:"))
async def got_vehicle(cb: CallbackQuery, state: FSMContext, lang: str):
    key = cb.data.split(":", 1)[1]
    await state.update_data(vehicle_type=key)
    await cb.message.edit_text(f"{t(lang, 'card_vehicle')}: <b>{t(lang, 'veh_' + key)}</b>")
    await cb.message.answer(t(lang, "ask_plate"), reply_markup=kb.cancel_kb(lang))
    await state.set_state(Booking.plate)
    await cb.answer()


@router.message(Booking.plate, F.text)
async def got_plate(msg: Message, state: FSMContext, lang: str):
    plate = normalize_plate(msg.text)
    if not plate:
        await msg.answer(t(lang, "bad_plate"))
        return
    await state.update_data(plate=plate)
    data = await state.get_data()
    if data["vehicle_type"] == "truck":
        await msg.answer(t(lang, "ask_trailer"), reply_markup=kb.cancel_kb(lang, skip=True))
        await state.set_state(Booking.trailer)
    else:
        await state.update_data(trailer=None)
        await ask_driver(msg, state, lang)


@router.message(Booking.trailer, F.text)
async def got_trailer(msg: Message, state: FSMContext, lang: str):
    if msg.text in variants("btn_skip"):
        await state.update_data(trailer=None)
    else:
        trailer = normalize_plate(msg.text)
        if not trailer:
            await msg.answer(t(lang, "bad_trailer"))
            return
        await state.update_data(trailer=trailer)
    await ask_driver(msg, state, lang)


async def ask_driver(msg: Message, state: FSMContext, lang: str):
    await msg.answer(t(lang, "ask_driver"), reply_markup=kb.cancel_kb(lang))
    await state.set_state(Booking.driver)


@router.message(Booking.driver, F.text)
async def got_driver(msg: Message, state: FSMContext, lang: str):
    name = " ".join(msg.text.split())
    if len(name) < 5 or len(name.split()) < 2 or any(ch.isdigit() for ch in name):
        await msg.answer(t(lang, "bad_driver"))
        return
    await state.update_data(driver_name=name)
    await msg.answer(t(lang, "ask_phone"), reply_markup=kb.phone_kb(lang))
    await state.set_state(Booking.phone)


@router.message(Booking.phone, F.contact | F.text)
async def got_phone(msg: Message, state: FSMContext, lang: str):
    raw = msg.contact.phone_number if msg.contact else msg.text
    digits = re.sub(r"\D", "", raw or "")
    if not 9 <= len(digits) <= 15:
        await msg.answer(t(lang, "bad_phone"))
        return
    await state.update_data(phone="+" + digits)
    await msg.answer(t(lang, "almost_done"), reply_markup=ReplyKeyboardRemove())
    await msg.answer(t(lang, "ask_date"), reply_markup=kb.dates_kb(lang))
    await state.set_state(Booking.date)


@router.callback_query(Booking.date, F.data.startswith("date:"))
async def got_date(cb: CallbackQuery, state: FSMContext, lang: str):
    d = date.fromisoformat(cb.data.split(":", 1)[1])
    await state.update_data(date=d.strftime("%d.%m.%Y"))
    await cb.message.edit_text(f"{t(lang, 'card_date')}: <b>{d:%d.%m.%Y}</b>")
    data = await state.get_data()
    preview = request_card({**data, "id": "—", "status": "new", "tg_id": cb.from_user.id}, lang)
    await cb.message.answer(preview + "\n\n" + t(lang, "confirm_q"), reply_markup=kb.confirm_kb(lang))
    await state.set_state(Booking.confirm)
    await cb.answer()


@router.callback_query(Booking.confirm, F.data.startswith("confirm:"))
async def got_confirm(cb: CallbackQuery, state: FSMContext, bot: Bot, lang: str):
    action = cb.data.split(":", 1)[1]
    main = menu(lang, cb.from_user.id)
    if action == "no":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer(t(lang, "request_cancelled"), reply_markup=main)
    elif action == "restart":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer(t(lang, "ask_checkpoint"), reply_markup=kb.checkpoints_kb())
        await state.set_state(Booking.checkpoint)
    else:
        data = await state.get_data()
        await state.clear()
        price = config.prices.get(data["vehicle_type"], 0)
        need_pay = payment_required(price)
        req_id = await db.create_request({
            **data, "tg_id": cb.from_user.id, "price": price,
            "status": "unpaid" if need_pay else "new",
        })
        await cb.message.edit_text(request_card(await db.get_request(req_id), lang))
        if need_pay:
            await cb.message.answer(t(lang, "request_created", id=req_id), reply_markup=main)
            await ask_payment(cb.message, req_id, lang)
        else:
            await cb.message.answer(t(lang, "request_accepted", id=req_id), reply_markup=main)
            await notify_admins_new(bot, req_id)
    await cb.answer()


@router.callback_query(F.data.regexp(r"^(cp|dir|veh|date|confirm):"))
async def stale_button(cb: CallbackQuery, lang: str):
    await cb.answer(t(lang, "stale_button"), show_alert=True)
