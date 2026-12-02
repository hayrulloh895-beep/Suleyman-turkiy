import asyncio
import csv
import io
import logging
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, config
from ..db import STATUS_TEXT
from ..i18n import t
from ..notify import notify_admins_new, notify_user_status, user_lang
from ..qoldau.client import qoldau
from ..texts import fmt_sum, request_card
from ..worker import process_request

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(F.from_user.id.in_(config.admin_ids))
router.callback_query.filter(F.from_user.id.in_(config.admin_ids))


class AdminFlow(StatesGroup):
    done_result = State()
    reject_reason = State()
    broadcast = State()


@router.message(Command("admin"))
@router.message(F.text == kb.ADMIN_PANEL_BTN)
async def panel(msg: Message):
    await msg.answer("⚙️ <b>Admin panel</b>", reply_markup=kb.admin_panel_kb())


@router.callback_query(F.data == "panel:pending")
async def pending(cb: CallbackQuery):
    items = await db.requests_by_status("payment_check", "new", "manual", "processing")
    await cb.answer()
    if not items:
        await cb.message.answer("Kutilayotgan arizalar yo'q 👌")
        return
    for r in items:
        markup = kb.payment_check_kb(r["id"]) if r["status"] == "payment_check" else kb.admin_request_kb(r["id"])
        await cb.message.answer(request_card(r, with_user=True), reply_markup=markup)


@router.callback_query(F.data == "panel:stats")
async def stats(cb: CallbackQuery):
    s = await db.stats()
    lines = [f"👥 Foydalanuvchilar: <b>{s['users']}</b>", ""]
    for st, title in STATUS_TEXT.items():
        lines.append(f"{title}: <b>{s['by_status'].get(st, 0)}</b>")
    lines += ["", f"💰 To'langan arizalar: <b>{s['paid_count']}</b>", f"💵 Jami tushum: <b>{fmt_sum(s['revenue'])}</b>"]
    await cb.message.answer("\n".join(lines))
    await cb.answer()


@router.callback_query(F.data == "panel:payments")
async def payments(cb: CallbackQuery):
    await cb.answer()
    s = await db.revenue_summary()
    waiting = await db.requests_by_status("payment_check", limit=100)
    lines = [
        "💵 <b>To'lovlar va tushum</b>",
        "",
        f"📅 Bugun: <b>{fmt_sum(s['today'][1])}</b> ({s['today'][0]} ta)",
        f"🗓 Shu oy: <b>{fmt_sum(s['month'][1])}</b> ({s['month'][0]} ta)",
        f"💰 Jami: <b>{fmt_sum(s['total'][1])}</b> ({s['total'][0]} ta)",
    ]
    if s["refund"][0]:
        lines.append(f"💸 Qaytarilishi kerak (rad etilgan/bekor qilingan): <b>{fmt_sum(s['refund'][1])}</b> "
                     f"({s['refund'][0]} ta)")
    if waiting:
        lines.append(f"🧾 Tekshirilishi kutilayotgan cheklar: <b>{len(waiting)}</b> ta → «📥 Kutilayotgan arizalar»")

    last = await db.payments(limit=10)
    if last:
        lines += ["", "<b>Oxirgi to'lovlar:</b>"]
        method_name = {"online": "Click/Payme", "card": "Karta"}
        for r in last:
            when = (r.get("paid_at") or r["updated_at"])[:16].replace("T", " ")
            mark = " 💸" if r["status"] in ("rejected", "cancelled") else ""
            lines.append(f"№{r['id']} · {when} · {fmt_sum(r['price'])} · "
                         f"{method_name.get(r['payment_method'], r['payment_method'])}{mark}")
    else:
        lines += ["", "Hali to'lovlar yo'q."]
    await cb.message.answer("\n".join(lines))

    all_paid = await db.payments()
    if all_paid:
        await cb.message.answer_document(
            BufferedInputFile(payments_csv(all_paid), filename=f"tolovlar_{datetime.now():%Y-%m-%d}.csv"),
            caption="📎 Barcha to'lovlar ro'yxati (Excel'da ochiladi)",
        )


def payments_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Ariza №", "To'langan vaqt", "Summa (so'm)", "Usul", "To'lov ID / kim tasdiqladi",
                "Holati", "Haydovchi", "Telefon", "Davlat raqami", "Punkt", "Sana", "Telegram ID"])
    for r in rows:
        w.writerow([
            r["id"], (r.get("paid_at") or r["updated_at"]).replace("T", " "), r["price"],
            r["payment_method"], r["payment_ref"], STATUS_TEXT.get(r["status"], r["status"]),
            r["driver_name"], r["phone"], r["plate"], CHECKPOINTS.get(r["checkpoint"], r["checkpoint"]),
            r["date"], r["tg_id"],
        ])
    return buf.getvalue().encode("utf-8-sig")  # Excel kirill/lotinni to'g'ri ko'rsatishi uchun


@router.callback_query(F.data == "panel:session")
async def session(cb: CallbackQuery):
    await cb.answer("Tekshirilmoqda...")
    ok, info = await qoldau.check_session()
    await cb.message.answer(("✅ " if ok else "⚠️ ") + info)


@router.callback_query(F.data == "panel:balance")
async def balance(cb: CallbackQuery):
    await cb.answer("Hamyon ochilmoqda...")
    ok, info, shot = await qoldau.wallet_balance()
    if shot:
        await cb.message.answer_photo(FSInputFile(shot), caption=info[:1000])
    else:
        await cb.message.answer(info)


# ---------- Ariza bo'yicha amallar ----------

@router.callback_query(F.data.startswith("adm:"))
async def request_action(cb: CallbackQuery, state: FSMContext, bot: Bot):
    _, action, sid = cb.data.split(":")
    req_id = int(sid)
    r = await db.get_request(req_id)
    if not r:
        await cb.answer("Ariza topilmadi", show_alert=True)
        return
    if r["status"] in ("done", "rejected", "cancelled"):
        await cb.answer(f"Ariza allaqachon yopilgan: {STATUS_TEXT[r['status']]}", show_alert=True)
        return
    if r["status"] in ("unpaid", "payment_check"):
        await cb.answer("Ariza hali to'lanmagan", show_alert=True)
        return

    if action == "auto":
        await cb.answer("Saytda band qilish boshlandi 🤖")
        await cb.message.edit_reply_markup()
        asyncio.create_task(process_request(bot, req_id, manual_trigger=True))
    elif action == "manual":
        await db.set_status(req_id, "manual")
        await cb.answer("Ariza sizga biriktirildi")
        await notify_user_status(bot, req_id)
    elif action == "done":
        await state.set_state(AdminFlow.done_result)
        await state.update_data(req_id=req_id)
        await cb.message.answer(
            f"№{req_id} uchun navbat ma'lumotini yuboring (talon raqami, vaqt).\n"
            "Matn, rasm (skrinshot) yoki PDF yuborishingiz mumkin. /skip — izohsiz yopish."
        )
        await cb.answer()
    elif action == "reject":
        await state.set_state(AdminFlow.reject_reason)
        await state.update_data(req_id=req_id)
        await cb.message.answer(f"№{req_id} ni rad etish sababini yozing (/skip — sababsiz):")
        await cb.answer()


@router.message(AdminFlow.done_result)
async def done_result(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    note = None if msg.text == "/skip" else (msg.text or msg.caption or "Talon biriktirildi")
    await db.set_status(req_id, "done", note)
    await notify_user_status(bot, req_id)
    r = await db.get_request(req_id)
    if msg.photo or msg.document:
        try:
            await msg.copy_to(r["tg_id"])
        except Exception as e:  # noqa: BLE001
            log.warning("Faylni mijozga yuborib bo'lmadi: %s", e)
    await msg.answer(f"✅ №{req_id} yopildi, mijozga xabar yuborildi.")


@router.message(AdminFlow.reject_reason, F.text)
async def reject_reason(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    reason = None if msg.text == "/skip" else msg.text
    await db.set_status(req_id, "rejected", reason)
    await notify_user_status(bot, req_id)
    await msg.answer(f"❌ №{req_id} rad etildi.")
    r = await db.get_request(req_id)
    if r["paid"]:
        await msg.answer(
            f"💸 Diqqat: mijoz <b>{fmt_sum(r['price'])}</b> to'lagan — pulni qaytaring.\n"
            f"Usul: {r['payment_method']}, ref: <code>{r['payment_ref']}</code>"
        )


# ---------- Kartaga o'tkazma chekini tasdiqlash ----------

@router.callback_query(F.data.startswith("paycheck:"))
async def payment_check(cb: CallbackQuery, bot: Bot):
    _, action, sid = cb.data.split(":")
    req_id = int(sid)
    r = await db.get_request(req_id)
    if not r or r["status"] != "payment_check":
        await cb.answer("Bu to'lov allaqachon ko'rib chiqilgan", show_alert=True)
        await cb.message.edit_reply_markup()
        return
    who = cb.from_user.full_name
    if action == "ok":
        if not await db.mark_paid(req_id, "card", f"tasdiqladi: {who}"):
            await cb.answer("Holat o'zgargan", show_alert=True)
            return
        await cb.message.edit_reply_markup()
        await cb.message.reply(f"✅ To'lov tasdiqlandi ({who})")
        lang = await user_lang(r["tg_id"])
        await bot.send_message(r["tg_id"], t(lang, "pay_confirmed", id=req_id))
        await notify_admins_new(bot, req_id)
    else:
        await db.set_status(req_id, "unpaid")
        await cb.message.edit_reply_markup()
        await cb.message.reply(f"❌ To'lov topilmadi ({who})")
        lang = await user_lang(r["tg_id"])
        await bot.send_message(
            r["tg_id"], t(lang, "pay_not_received", id=req_id), reply_markup=kb.payment_kb(req_id, lang),
        )
    await cb.answer()


# ---------- Ommaviy xabar ----------

@router.message(Command("broadcast"))
async def broadcast_start(msg: Message, state: FSMContext):
    await state.set_state(AdminFlow.broadcast)
    await msg.answer("Barcha foydalanuvchilarga yuboriladigan xabarni yuboring (/cancel — bekor):")


@router.message(AdminFlow.broadcast)
async def broadcast_send(msg: Message, state: FSMContext):
    await state.clear()
    if msg.text == "/cancel":
        await msg.answer("Bekor qilindi.")
        return
    sent = 0
    for uid in await db.all_user_ids():
        try:
            await msg.copy_to(uid)
            sent += 1
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(0.05)
    await msg.answer(f"📨 Yuborildi: {sent} ta foydalanuvchiga.")


# ---------- Mijoz savoliga javob ----------

@router.message(F.reply_to_message.text.contains("#savol"))
async def reply_to_client(msg: Message):
    text = msg.reply_to_message.text
    try:
        uid = int(text.split("ID:")[1].split()[0])
    except (IndexError, ValueError):
        await msg.answer("Mijoz ID topilmadi.")
        return
    try:
        await msg.bot.send_message(uid, t(await user_lang(uid), "operator_reply"))
        await msg.copy_to(uid)
        await msg.answer("✅ Javob yuborildi.")
    except Exception as e:  # noqa: BLE001
        await msg.answer(f"Yuborib bo'lmadi: {e}")
