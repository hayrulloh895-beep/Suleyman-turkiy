"""Mijozdan to'lov olish: Click/Payme (Telegram Payments) va kartaga o'tkazma (chek bilan)."""
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, config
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


async def ask_payment(msg: Message, req_id: int) -> None:
    r = await db.get_request(req_id)
    await msg.answer(
        f"💰 Xizmat narxi: <b>{fmt_sum(r['price'])}</b>\n\n"
        "Ariza to'lovdan keyin operatorga yuboriladi. To'lov usulini tanlang 👇",
        reply_markup=kb.payment_kb(req_id),
    )


async def _own_unpaid(cb: CallbackQuery, req_id: int) -> dict | None:
    r = await db.get_request(req_id)
    if not r or r["tg_id"] != cb.from_user.id:
        await cb.answer("Ariza topilmadi", show_alert=True)
        return None
    if r["status"] != "unpaid":
        await cb.answer("Bu ariza uchun to'lov kerak emas yoki allaqachon yuborilgan", show_alert=True)
        return None
    return r


# ---------- Click / Payme (Telegram Payments) ----------

@router.callback_query(F.data.startswith("pay:online:"))
async def pay_online(cb: CallbackQuery, bot: Bot):
    req_id = int(cb.data.split(":")[2])
    r = await _own_unpaid(cb, req_id)
    if not r:
        return
    if not config.payment_provider_token:
        await cb.answer("Onlayn to'lov hozircha o'chirilgan", show_alert=True)
        return
    await bot.send_invoice(
        chat_id=cb.from_user.id,
        title=f"Chegara navbati — ariza №{req_id}",
        description=(
            f"{CHECKPOINTS.get(r['checkpoint'], r['checkpoint'])}, {r['date']}, "
            f"raqam {r['plate']}. Elektron navbat olish xizmati."
        )[:255],
        payload=f"req:{req_id}",
        provider_token=config.payment_provider_token,
        currency="UZS",
        prices=[LabeledPrice(label="Navbat olish xizmati", amount=r["price"] * 100)],  # tiyinda
        start_parameter=f"req{req_id}",
    )
    await cb.answer()


@router.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery):
    # Telegram to'lovdan oldin so'raydi: ariza hali ham to'lanishi mumkinmi?
    try:
        req_id = int(q.invoice_payload.split(":")[1])
    except (IndexError, ValueError):
        await q.answer(ok=False, error_message="Noto'g'ri to'lov")
        return
    r = await db.get_request(req_id)
    if not r or r["status"] != "unpaid" or r["paid"]:
        await q.answer(ok=False, error_message="Ariza bekor qilingan yoki allaqachon to'langan")
    elif q.total_amount != r["price"] * 100 or q.currency != "UZS":
        await q.answer(ok=False, error_message="Narx o'zgargan, arizani qaytadan oching")
    else:
        await q.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(msg: Message, bot: Bot):
    sp = msg.successful_payment
    req_id = int(sp.invoice_payload.split(":")[1])
    ref = sp.provider_payment_charge_id or sp.telegram_payment_charge_id
    if await db.mark_paid(req_id, "online", ref):
        await msg.answer(
            f"✅ To'lov qabul qilindi! Ariza <b>№{req_id}</b> operatorga yuborildi.\n"
            "Navbat olinishi bilan xabar beramiz.",
            reply_markup=kb.main_menu(msg.from_user.id in config.admin_ids),
        )
        await notify_admins_new(bot, req_id)
    else:
        log.error("To'lov keldi, lekin ariza %s holati mos emas (ref=%s)", req_id, ref)
        await msg.answer("To'lov qabul qilindi. Operator tez orada bog'lanadi.")
        for chat in admin_targets():
            await bot.send_message(
                chat, f"⚠️ №{req_id} uchun to'lov keldi, lekin ariza holati mos emas. "
                      f"Tekshiring! Ref: <code>{escape(ref)}</code>",
            )


# ---------- Kartaga o'tkazma ----------

@router.callback_query(F.data.startswith("pay:card:"))
async def pay_card(cb: CallbackQuery, state: FSMContext):
    req_id = int(cb.data.split(":")[2])
    r = await _own_unpaid(cb, req_id)
    if not r:
        return
    await state.set_state(PayCard.receipt)
    await state.update_data(req_id=req_id)
    text = (
        f"🏦 Quyidagi kartaga <b>{fmt_sum(r['price'])}</b> o'tkazing:\n\n"
        f"💳 <code>{escape(config.card_number)}</code>\n"
    )
    if config.card_holder:
        text += f"👤 {escape(config.card_holder)}\n"
    text += (
        f"\nIzohga ariza raqamini yozing: <b>№{req_id}</b>\n\n"
        "To'lovdan so'ng <b>chek skrinshotini</b> shu yerga yuboring 📸"
    )
    await cb.message.answer(text, reply_markup=kb.cancel_kb())
    await cb.answer()


@router.message(PayCard.receipt, F.photo | F.document)
async def got_receipt(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    r = await db.get_request(req_id)
    if not r or r["status"] != "unpaid":
        await msg.answer("Bu ariza uchun chek qabul qilinmaydi.",
                         reply_markup=kb.main_menu(msg.from_user.id in config.admin_ids))
        return
    await db.set_status(req_id, "payment_check")
    await msg.answer(
        "🧾 Chek qabul qilindi! Operator to'lovni tekshirib, arizani ishga oladi.",
        reply_markup=kb.main_menu(msg.from_user.id in config.admin_ids),
    )
    caption = (
        f"🧾 <b>To'lovni tekshiring</b>\nAriza №{req_id}, summa: <b>{fmt_sum(r['price'])}</b>\n"
        f"Mijoz: <a href='tg://user?id={r['tg_id']}'>{escape(msg.from_user.full_name)}</a>"
    )
    for chat in admin_targets():
        try:
            await msg.copy_to(chat, caption=caption, reply_markup=kb.payment_check_kb(req_id))
        except Exception as e:  # noqa: BLE001
            log.warning("Chek adminga yuborilmadi %s: %s", chat, e)


MENU_BUTTONS = {kb.BTN_CANCEL, kb.BTN_BOOK, kb.BTN_MY, kb.BTN_HELP, kb.BTN_OPERATOR, "⚙️ Admin panel", "/start"}


@router.message(PayCard.receipt, ~F.text.in_(MENU_BUTTONS))
async def receipt_wrong(msg: Message):
    await msg.answer("📸 Iltimos, chekni <b>rasm</b> yoki <b>fayl</b> ko'rinishida yuboring "
                     "(yoki «❌ Bekor qilish»).")

