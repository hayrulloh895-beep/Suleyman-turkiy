"""To'lov: mijoz kartaga tenge o'tkazadi va chek yuboradi, admin tasdiqlaydi."""
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards as kb
from ..config import config
from ..i18n import t
from ..notify import admin_targets
from ..texts import fmt_sum

log = logging.getLogger(__name__)
router = Router(name="payment")


class PayCard(StatesGroup):
    receipt = State()


def payment_required(price: int) -> bool:
    """Narx va karta raqami yozilgan bo'lsa — to'lov so'raladi."""
    if price <= 0:
        return False
    if not config.card_number:
        log.warning("PRICE=%s, lekin CARD_NUMBER yozilmagan — arizalar to'lovsiz qabul qilinmoqda", price)
        return False
    return True


def _menu(uid: int):
    return kb.main_menu(uid in config.admin_ids)


async def show_payment(message: Message, state: FSMContext, req_id: int) -> None:
    """Karta ma'lumotlarini ko'rsatadi va chekni kutish holatiga o'tadi."""
    r = await db.get_request(req_id)
    holder = " · ".join(x for x in (config.card_holder, config.card_bank) if x)
    await message.answer(
        t("pay_text", id=req_id, price=fmt_sum(r["price"]), card=escape(config.card_number),
          holder=f"👤 {escape(holder)}\n" if holder else ""),
        reply_markup=kb.payment_kb(req_id),
    )
    await message.answer("📸", reply_markup=kb.cancel_kb())
    await state.set_state(PayCard.receipt)
    await state.update_data(req_id=req_id)


@router.callback_query(F.data.startswith("pay:"))
async def pay_again(cb: CallbackQuery, state: FSMContext):
    """«Мои заявки» dagi «💳 Оплатить» tugmasi."""
    req_id = int(cb.data.split(":")[1])
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id:
        await cb.answer(t("pay_not_found"), show_alert=True)
        return
    if r["status"] != "unpaid":
        await cb.answer(t("pay_not_needed"), show_alert=True)
        return
    await show_payment(cb.message, state, req_id)
    await cb.answer()


@router.message(PayCard.receipt, F.photo | F.document)
async def got_receipt(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data()).get("req_id")
    await state.clear()
    r = await db.get_request(req_id) if req_id else None
    if not r or r["status"] != "unpaid":
        await msg.answer(t("receipt_not_accepted"), reply_markup=_menu(msg.from_user.id))
        return
    await db.set_status(req_id, "payment_check")
    await msg.answer(t("receipt_ok"), reply_markup=_menu(msg.from_user.id))
    caption = (
        f"🧾 <b>Проверьте оплату</b>\nЗаявка №{req_id}, сумма: <b>{fmt_sum(r['price'])}</b>\n"
        f"Водитель: {escape(r['driver_name'])}, тягач {escape(r['plate'])}\n"
        f"Клиент: <a href='tg://user?id={r['tg_id']}'>{escape(msg.from_user.full_name)}</a>"
    )
    for chat in admin_targets():
        try:
            await msg.copy_to(chat, caption=caption, reply_markup=kb.payment_check_kb(req_id))
        except Exception as e:  # noqa: BLE001
            log.warning("Chek adminga yuborilmadi %s: %s", chat, e)


# Chek kutilayotganda ham menyu tugmalari ishlashi kerak
MENU_BUTTONS = {t("btn_cancel"), t("btn_book"), t("btn_my"), t("btn_help"), t("btn_operator"), t("btn_free_dates"),
                kb.ADMIN_PANEL_BTN, "/start"}


@router.message(PayCard.receipt, ~F.text.in_(MENU_BUTTONS))
async def receipt_wrong(msg: Message):
    await msg.answer(t("receipt_wrong"))
