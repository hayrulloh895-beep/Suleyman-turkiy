"""Mijozdan to'lov olish: Click/Payme (Telegram Payments) va kartaga o'tkazma (chek bilan)."""
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, config
from ..i18n import t, variants
from ..notify import admin_targets, notify_admins_new
from ..texts import fmt_sum

log = logging.getLogger(__name__)
router = Router(name="payment")


class PayCard(StatesGroup):
    receipt = State()


def payment_required(price: int) -> bool:
    """Narx belgilangan va kamida bitta to'lov usuli sozlangan bo'lsa — to'lov so'raladi."""
    if price <= 0:
        return False
    if not (config.payment_provider_token or config.card_number):
        log.warning("Narx %s, lekin to'lov usuli sozlanmagan — to'lovsiz qabul qilinmoqda", price)
        return False
    return True


def _menu(lang: str, uid: int):
    return kb.main_menu(lang, uid in config.admin_ids)


async def ask_payment(msg: Message, req_id: int, lang: str) -> None:
    r = await db.get_request(req_id)
    await msg.answer(
        t(lang, "pay_ask", price=fmt_sum(r["price"], lang)),
        reply_markup=kb.payment_kb(req_id, lang),
    )


async def _own_unpaid(cb: CallbackQuery, req_id: int, lang: str) -> dict | None:
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id:
        await cb.answer(t(lang, "pay_not_found"), show_alert=True)
        return None
    if r["status"] != "unpaid":
        await cb.answer(t(lang, "pay_not_needed"), show_alert=True)
        return None
    return r


# ---------- Click / Payme (Telegram Payments) ----------

@router.callback_query(F.data.startswith("pay:online:"))
async def pay_online(cb: CallbackQuery, bot: Bot, lang: str):
    req_id = int(cb.data.split(":")[2])
    r = await _own_unpaid(cb, req_id, lang)
    if not r:
        return
    if not config.payment_provider_token:
        await cb.answer(t(lang, "pay_online_off"), show_alert=True)
        return
    await bot.send_invoice(
        chat_id=cb.from_user.id,
        title=t(lang, "invoice_title", id=req_id)[:32],
        description=t(
            lang, "invoice_desc",
            checkpoint=CHECKPOINTS.get(r["checkpoint"], r["checkpoint"]), date=r["date"], plate=r["plate"],
        )[:255],
        payload=f"req:{req_id}",
        provider_token=config.payment_provider_token,
        currency="UZS",
        prices=[LabeledPrice(label=t(lang, "invoice_label"), amount=r["price"] * 100)],  # tiyinda
        start_parameter=f"req{req_id}",
    )
    await cb.answer()


@router.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery, lang: str):
    # Telegram to'lovdan oldin so'raydi: ariza hali ham to'lanishi mumkinmi?
    try:
        req_id = int(q.invoice_payload.split(":")[1])
    except (IndexError, ValueError):
        await q.answer(ok=False, error_message=t(lang, "pc_bad"))
        return
    r = await db.get_request(req_id)
    if not r or r["status"] != "unpaid" or r["paid"]:
        await q.answer(ok=False, error_message=t(lang, "pc_closed"))
    elif q.total_amount != r["price"] * 100 or q.currency != "UZS":
        await q.answer(ok=False, error_message=t(lang, "pc_price"))
    else:
        await q.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(msg: Message, bot: Bot, lang: str):
    sp = msg.successful_payment
    req_id = int(sp.invoice_payload.split(":")[1])
    ref = sp.provider_payment_charge_id or sp.telegram_payment_charge_id
    if await db.mark_paid(req_id, "online", ref):
        await msg.answer(t(lang, "paid_ok", id=req_id), reply_markup=_menu(lang, msg.from_user.id))
        await notify_admins_new(bot, req_id)
    else:
        log.error("To'lov keldi, lekin ariza %s holati mos emas (ref=%s)", req_id, ref)
        await msg.answer(t(lang, "paid_mismatch"))
        for chat in admin_targets():
            await bot.send_message(
                chat, f"⚠️ №{req_id} uchun to'lov keldi, lekin ariza holati mos emas. "
                      f"Tekshiring! Ref: <code>{escape(ref)}</code>",
            )


# ---------- Kartaga o'tkazma ----------

@router.callback_query(F.data.startswith("pay:card:"))
async def pay_card(cb: CallbackQuery, state: FSMContext, lang: str):
    req_id = int(cb.data.split(":")[2])
    r = await _own_unpaid(cb, req_id, lang)
    if not r:
        return
    await state.set_state(PayCard.receipt)
    await state.update_data(req_id=req_id)
    text = t(lang, "card_instr", price=fmt_sum(r["price"], lang), card=escape(config.card_number))
    if config.card_holder:
        text += f"👤 {escape(config.card_holder)}\n"
    text += t(lang, "card_instr_tail", id=req_id)
    await cb.message.answer(text, reply_markup=kb.cancel_kb(lang))
    await cb.answer()


@router.message(PayCard.receipt, F.photo | F.document)
async def got_receipt(msg: Message, state: FSMContext, bot: Bot, lang: str):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    r = await db.get_request(req_id)
    if not r or r["status"] != "unpaid":
        await msg.answer(t(lang, "receipt_not_accepted"), reply_markup=_menu(lang, msg.from_user.id))
        return
    await db.set_status(req_id, "payment_check")
    await msg.answer(t(lang, "receipt_ok"), reply_markup=_menu(lang, msg.from_user.id))
    caption = (
        f"🧾 <b>To'lovni tekshiring</b>\nAriza №{req_id}, summa: <b>{fmt_sum(r['price'])}</b>\n"
        f"Mijoz: <a href='tg://user?id={r['tg_id']}'>{escape(msg.from_user.full_name)}</a>"
    )
    for chat in admin_targets():
        try:
            await msg.copy_to(chat, caption=caption, reply_markup=kb.payment_check_kb(req_id))
        except Exception as e:  # noqa: BLE001
            log.warning("Chek adminga yuborilmadi %s: %s", chat, e)


# Chek kutilayotganda ham menyu tugmalari ishlashi kerak
MENU_BUTTONS = variants("btn_cancel", "btn_book", "btn_my", "btn_help", "btn_operator", "btn_lang") | {
    kb.ADMIN_PANEL_BTN, "/start",
}


@router.message(PayCard.receipt, ~F.text.in_(MENU_BUTTONS))
async def receipt_wrong(msg: Message, lang: str):
    await msg.answer(t(lang, "receipt_wrong"))
