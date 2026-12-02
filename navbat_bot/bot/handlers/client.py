import re
from datetime import date

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, DIRECTIONS, VEHICLE_TYPES, config
from ..notify import notify_admins_new, notify_admins_text
from ..texts import HELP, WELCOME, fmt_sum, request_card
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


def normalize_plate(text: str) -> str | None:
    p = re.sub(r"[\s\-_.]", "", text.upper()).translate(CYR2LAT)
    return p if PLATE_RE.match(p) else None


@router.message(CommandStart())
async def start(msg: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    await msg.answer(
        WELCOME.format(name=msg.from_user.first_name or "mijoz"),
        reply_markup=kb.main_menu(is_admin(msg.from_user.id)),
    )


@router.message(F.text == kb.BTN_CANCEL)
async def cancel(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("Bekor qilindi.", reply_markup=kb.main_menu(is_admin(msg.from_user.id)))


@router.message(F.text == kb.BTN_HELP)
async def help_(msg: Message):
    await msg.answer(HELP)


@router.message(F.text == kb.BTN_OPERATOR)
async def operator(msg: Message):
    text = "📞 Operator bilan bog'lanish:\n"
    if config.operator_phone:
        text += f"Telefon: <b>{config.operator_phone}</b>\n"
    text += "\nYoki savolingizni shu yerga yozing — operatorga yetkaziladi."
    await msg.answer(text)


@router.message(F.text == kb.BTN_MY)
async def my_requests(msg: Message):
    items = await db.user_requests(msg.from_user.id)
    if not items:
        await msg.answer("Sizda hali arizalar yo'q. «🚗 Navbat olish» tugmasini bosing.")
        return
    for r in items:
        await msg.answer(request_card(r), reply_markup=kb.user_request_kb(r["id"], r["status"]))


@router.callback_query(F.data.startswith("ucancel:"))
async def user_cancel(cb: CallbackQuery, bot: Bot):
    req_id = int(cb.data.split(":")[1])
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id or r["status"] not in ("unpaid", "new", "manual"):
        await cb.answer("Bu arizani bekor qilib bo'lmaydi", show_alert=True)
        return
    await db.set_status(req_id, "cancelled")
    await cb.message.edit_text(request_card(await db.get_request(req_id)))
    if r["paid"]:
        await cb.answer("Ariza bekor qilindi. Pulni qaytarish bo'yicha operator bog'lanadi.", show_alert=True)
        await notify_admins_text(
            bot, f"🚫💸 Mijoz to'langan №{req_id} arizani bekor qildi — "
                 f"<b>{fmt_sum(r['price'])}</b> qaytarilishi kerak ({r['payment_method']}, ref: {r['payment_ref']}).",
        )
    else:
        await cb.answer("Ariza bekor qilindi")
        if r["status"] != "unpaid":
            await notify_admins_text(bot, f"🚫 Mijoz №{req_id} arizani bekor qildi.")


# ---------- Navbat olish jarayoni ----------

@router.message(F.text == kb.BTN_BOOK)
async def book_start(msg: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    await msg.answer("Navbat olish boshlandi. Istalgan payt bekor qilishingiz mumkin.",
                     reply_markup=kb.cancel_kb())
    await msg.answer("🛂 <b>1/8.</b> Chegara o'tish punktini tanlang:", reply_markup=kb.checkpoints_kb())
    await state.set_state(Booking.checkpoint)


@router.callback_query(Booking.checkpoint, F.data.startswith("cp:"))
async def got_checkpoint(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(checkpoint=key)
    await cb.message.edit_text(f"🛂 Punkt: <b>{CHECKPOINTS[key]}</b>")
    await cb.message.answer("🧭 <b>2/8.</b> Yo'nalishni tanlang:", reply_markup=kb.directions_kb())
    await state.set_state(Booking.direction)
    await cb.answer()


@router.callback_query(Booking.direction, F.data.startswith("dir:"))
async def got_direction(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(direction=key)
    await cb.message.edit_text(f"🧭 Yo'nalish: <b>{DIRECTIONS[key]}</b>")
    await cb.message.answer("🚘 <b>3/8.</b> Transport turini tanlang:", reply_markup=kb.vehicles_kb())
    await state.set_state(Booking.vehicle)
    await cb.answer()


@router.callback_query(Booking.vehicle, F.data.startswith("veh:"))
async def got_vehicle(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(vehicle_type=key)
    await cb.message.edit_text(f"🚘 Transport: <b>{VEHICLE_TYPES[key]}</b>")
    await cb.message.answer(
        "🔢 <b>4/8.</b> Avtomobil davlat raqamini kiriting\n(masalan: <code>01A123BC</code>):",
        reply_markup=kb.cancel_kb(),
    )
    await state.set_state(Booking.plate)
    await cb.answer()


@router.message(Booking.plate, F.text)
async def got_plate(msg: Message, state: FSMContext):
    plate = normalize_plate(msg.text)
    if not plate:
        await msg.answer("⚠️ Raqam noto'g'ri. Faqat lotin harflari va raqamlar, 5–12 belgi. Qaytadan kiriting:")
        return
    await state.update_data(plate=plate)
    data = await state.get_data()
    if data["vehicle_type"] == "truck":
        await msg.answer("🔗 <b>5/8.</b> Tirkama (pritsep) raqamini kiriting yoki o'tkazib yuboring:",
                         reply_markup=kb.cancel_kb(skip=True))
        await state.set_state(Booking.trailer)
    else:
        await state.update_data(trailer=None)
        await ask_driver(msg, state)


@router.message(Booking.trailer, F.text)
async def got_trailer(msg: Message, state: FSMContext):
    if msg.text == kb.BTN_SKIP:
        await state.update_data(trailer=None)
    else:
        trailer = normalize_plate(msg.text)
        if not trailer:
            await msg.answer("⚠️ Tirkama raqami noto'g'ri. Qaytadan kiriting yoki o'tkazib yuboring:")
            return
        await state.update_data(trailer=trailer)
    await ask_driver(msg, state)


async def ask_driver(msg: Message, state: FSMContext):
    await msg.answer("👤 <b>6/8.</b> Haydovchining to'liq ism-familiyasini kiriting\n(pasportdagidek):",
                     reply_markup=kb.cancel_kb())
    await state.set_state(Booking.driver)


@router.message(Booking.driver, F.text)
async def got_driver(msg: Message, state: FSMContext):
    name = " ".join(msg.text.split())
    if len(name) < 5 or len(name.split()) < 2 or any(ch.isdigit() for ch in name):
        await msg.answer("⚠️ Iltimos, ism va familiyani to'liq kiriting:")
        return
    await state.update_data(driver_name=name)
    await msg.answer("📞 <b>7/8.</b> Telefon raqamingizni yuboring (tugmani bosing yoki yozing):",
                     reply_markup=kb.phone_kb())
    await state.set_state(Booking.phone)


@router.message(Booking.phone, F.contact | F.text)
async def got_phone(msg: Message, state: FSMContext):
    raw = msg.contact.phone_number if msg.contact else msg.text
    digits = re.sub(r"\D", "", raw or "")
    if not 9 <= len(digits) <= 15:
        await msg.answer("⚠️ Telefon raqam noto'g'ri. Masalan: <code>+998901234567</code>")
        return
    await state.update_data(phone="+" + digits)
    await msg.answer("Deyarli tayyor ✅", reply_markup=ReplyKeyboardRemove())
    await msg.answer("📅 <b>8/8.</b> Chegaradan o'tish sanasini tanlang:", reply_markup=kb.dates_kb())
    await state.set_state(Booking.date)


@router.callback_query(Booking.date, F.data.startswith("date:"))
async def got_date(cb: CallbackQuery, state: FSMContext):
    d = date.fromisoformat(cb.data.split(":", 1)[1])
    await state.update_data(date=d.strftime("%d.%m.%Y"))
    await cb.message.edit_text(f"📅 Sana: <b>{d:%d.%m.%Y}</b>")
    data = await state.get_data()
    preview = request_card({**data, "id": "—", "status": "new", "tg_id": cb.from_user.id})
    await cb.message.answer(preview + "\n\nMa'lumotlar to'g'rimi?", reply_markup=kb.confirm_kb())
    await state.set_state(Booking.confirm)
    await cb.answer()


@router.callback_query(Booking.confirm, F.data.startswith("confirm:"))
async def got_confirm(cb: CallbackQuery, state: FSMContext, bot: Bot):
    action = cb.data.split(":", 1)[1]
    menu = kb.main_menu(is_admin(cb.from_user.id))
    if action == "no":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer("Ariza bekor qilindi.", reply_markup=menu)
    elif action == "restart":
        await state.clear()
        await cb.message.edit_reply_markup()
        await cb.message.answer("🛂 <b>1/8.</b> Chegara o'tish punktini tanlang:", reply_markup=kb.checkpoints_kb())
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
        await cb.message.edit_text(request_card(await db.get_request(req_id)))
        if need_pay:
            await cb.message.answer(f"📝 Ariza <b>№{req_id}</b> yaratildi.", reply_markup=menu)
            await ask_payment(cb.message, req_id)
        else:
            await cb.message.answer(
                f"✅ Arizangiz qabul qilindi! Raqami: <b>№{req_id}</b>\n"
                "Navbat olinishi bilan sizga xabar beramiz.",
                reply_markup=menu,
            )
            await notify_admins_new(bot, req_id)
    await cb.answer()


@router.callback_query(F.data.regexp(r"^(cp|dir|veh|date|confirm):"))
async def stale_button(cb: CallbackQuery):
    await cb.answer("Bu tugma eskirgan. «🚗 Navbat olish» ni qaytadan bosing.", show_alert=True)
