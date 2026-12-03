import asyncio
import csv
import io
import logging
from datetime import datetime, timedelta

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message

from .. import db, keyboards as kb
from ..config import CHECKPOINTS, config
from ..db import STATUS_TEXT
from ..i18n import TEXTS, t
from ..notify import notify_admins_new, notify_admins_text, notify_user_status
from ..qoldau.client import qoldau
from ..texts import fmt_sum, request_card
from ..worker import process_request
from .support import QUESTION_TAG

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(F.from_user.id.in_(config.admin_ids))
router.callback_query.filter(F.from_user.id.in_(config.admin_ids))

METHOD_NAME = {"card": "Карта", "online": "Онлайн"}


class AdminFlow(StatesGroup):
    done_result = State()
    reject_reason = State()
    broadcast = State()


def month_title(ym: str) -> str:
    y, m = ym.split("-")
    return f"{TEXTS['months'][int(m) - 1]} {y}"


@router.message(Command("admin"))
@router.message(F.text == kb.ADMIN_PANEL_BTN)
async def panel(msg: Message):
    s = await db.revenue_summary()
    waiting = await db.requests_by_status("payment_check", "new", "manual", "processing", limit=200)
    await msg.answer(
        "⚙️ <b>Админ-панель</b>\n\n"
        f"📥 Заявок в ожидании: <b>{len(waiting)}</b>\n"
        f"💵 Доход сегодня: <b>{fmt_sum(s['today'][1])}</b>\n"
        f"🗓 Доход за месяц: <b>{fmt_sum(s['month'][1])}</b>\n\n"
        "Команды: /stats — статистика, /report — отчёт за сегодня, /broadcast — рассылка",
        reply_markup=kb.admin_panel_kb(),
    )


@router.callback_query(F.data == "panel:pending")
async def pending(cb: CallbackQuery):
    items = await db.requests_by_status("payment_check", "new", "manual", "processing")
    await cb.answer()
    if not items:
        await cb.message.answer("Заявок в ожидании нет 👌")
        return
    for r in items:
        markup = kb.payment_check_kb(r["id"]) if r["status"] == "payment_check" else kb.admin_request_kb(r["id"])
        await cb.message.answer(request_card(r, with_user=True), reply_markup=markup)


# ---------- Statistika ----------

async def stats_text() -> str:
    s = await db.stats()
    months = await db.monthly_stats(12)
    cur = months[0]
    lines = [
        f"📊 <b>Статистика — {month_title(cur['month'])}</b>",
        f"🚛 Заявок: <b>{cur['requests']}</b>",
        f"👥 Клиентов (подали заявку): <b>{cur['clients']}</b>",
        f"🆕 Новых пользователей бота: <b>{cur['new_users']}</b>",
        f"✅ Очередь получена: <b>{cur['done']}</b>",
        f"💰 Оплачено: <b>{cur['paid']}</b> на <b>{fmt_sum(cur['income'])}</b>",
    ]
    if cur["refund"]:
        lines.append(f"💸 К возврату: <b>{fmt_sum(cur['refund'])}</b>")
    if len(months) > 1:
        lines += ["", "<b>По месяцам</b> (заявки · клиенты · доход):"]
        for m in months:
            lines.append(f"• {month_title(m['month'])}: {m['requests']} · {m['clients']} · "
                         f"<b>{fmt_sum(m['income'])}</b>")
    lines += [
        "",
        "<b>За всё время</b>",
        f"👥 Пользователей бота: <b>{s['users']}</b>",
        f"💰 Оплаченных заявок: <b>{s['paid_count']}</b>, доход: <b>{fmt_sum(s['revenue'])}</b>",
        "",
        "<b>Заявки по статусам:</b>",
    ]
    for st, title in STATUS_TEXT.items():
        if s["by_status"].get(st):
            lines.append(f"{title}: <b>{s['by_status'][st]}</b>")
    return "\n".join(lines)


@router.message(Command("stats"))
async def stats_cmd(msg: Message):
    await msg.answer(await stats_text())


@router.callback_query(F.data == "panel:stats")
async def stats(cb: CallbackQuery):
    await cb.answer()
    await cb.message.answer(await stats_text())


async def day_report_text(day: datetime) -> str:
    d = await db.day_summary(day.strftime("%Y-%m-%d"))
    m = (await db.monthly_stats(1))[0]
    return (
        f"📈 <b>Отчёт за {day:%d.%m.%Y}</b>\n"
        f"🚛 Новых заявок: <b>{d['requests']}</b> (клиентов: {d['clients']})\n"
        f"🆕 Новых пользователей: <b>{d['new_users']}</b>\n"
        f"✅ Очередь получена: <b>{d['done']}</b>\n"
        f"💰 Оплат: <b>{d['paid']}</b> на <b>{fmt_sum(d['income'])}</b>\n\n"
        f"🗓 С начала месяца — заявок: {m['requests']}, клиентов: {m['clients']}, "
        f"доход: <b>{fmt_sum(m['income'])}</b>"
    )


@router.message(Command("report"))
async def report_cmd(msg: Message):
    await msg.answer(await day_report_text(datetime.now()))


async def daily_report_loop(bot: Bot) -> None:
    """Har kuni REPORT_HOUR da adminlarga kechagi kun hisobotini yuboradi."""
    while True:
        now = datetime.now()
        nxt = now.replace(hour=config.report_hour, minute=0, second=0, microsecond=0)
        if nxt <= now:
            nxt += timedelta(days=1)
        await asyncio.sleep((nxt - now).total_seconds())
        try:
            await notify_admins_text(bot, await day_report_text(datetime.now() - timedelta(days=1)))
        except Exception:  # noqa: BLE001
            log.exception("daily_report_loop")
        await asyncio.sleep(60)


# ---------- To'lovlar ----------

@router.callback_query(F.data == "panel:payments")
async def payments(cb: CallbackQuery):
    await cb.answer()
    s = await db.revenue_summary()
    waiting = await db.requests_by_status("payment_check", limit=100)
    lines = [
        "💵 <b>Платежи и доход</b>",
        "",
        f"📅 Сегодня: <b>{fmt_sum(s['today'][1])}</b> ({s['today'][0]} шт.)",
        f"🗓 Этот месяц: <b>{fmt_sum(s['month'][1])}</b> ({s['month'][0]} шт.)",
        f"💰 Всего: <b>{fmt_sum(s['total'][1])}</b> ({s['total'][0]} шт.)",
    ]
    if s["refund"][0]:
        lines.append(f"💸 К возврату (отклонённые/отменённые): <b>{fmt_sum(s['refund'][1])}</b> "
                     f"({s['refund'][0]} шт.)")
    if waiting:
        lines.append(f"🧾 Чеков ждут проверки: <b>{len(waiting)}</b> → «📥 Заявки в ожидании»")

    last = await db.payments(limit=10)
    if last:
        lines += ["", "<b>Последние платежи:</b>"]
        for r in last:
            when = (r.get("paid_at") or r["updated_at"])[:16].replace("T", " ")
            mark = " 💸" if r["status"] in ("rejected", "cancelled") else ""
            lines.append(f"№{r['id']} · {when} · {fmt_sum(r['price'])} · "
                         f"{METHOD_NAME.get(r['payment_method'], r['payment_method'])}{mark}")
    else:
        lines += ["", "Платежей пока нет."]
    await cb.message.answer("\n".join(lines))

    all_paid = await db.payments()
    if all_paid:
        await cb.message.answer_document(
            BufferedInputFile(payments_csv(all_paid), filename=f"platezhi_{datetime.now():%Y-%m-%d}.csv"),
            caption="📎 Все платежи (открывается в Excel)",
        )


def payments_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Заявка №", "Дата оплаты", "Сумма (тенге)", "Способ", "Кто подтвердил",
                "Статус", "ФИО водителя", "Тягач", "Прицеп", "Въезд/выезд", "Пункт", "Пересечь до", "Дата очереди",
                "Telegram ID"])
    for r in rows:
        w.writerow([
            r["id"], (r.get("paid_at") or r["updated_at"]).replace("T", " "), r["price"],
            METHOD_NAME.get(r["payment_method"], r["payment_method"]), r["payment_ref"],
            STATUS_TEXT.get(r["status"], r["status"]),
            r["driver_name"], r["plate"], r.get("trailer") or "", t("dir_" + r["direction"]).split(" ", 1)[-1],
            CHECKPOINTS.get(r["checkpoint"], r["checkpoint"]), r["date"], r.get("booked_date") or "", r["tg_id"],
        ])
    return buf.getvalue().encode("utf-8-sig")  # Excel kirillni to'g'ri ko'rsatishi uchun


@router.callback_query(F.data == "panel:session")
async def session(cb: CallbackQuery):
    await cb.answer("Проверяю...")
    ok, info = await qoldau.check_session()
    await cb.message.answer(("✅ " if ok else "⚠️ ") + info)


@router.callback_query(F.data == "panel:balance")
async def balance(cb: CallbackQuery):
    await cb.answer("Открываю кошелёк...")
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
        await cb.answer("Заявка не найдена", show_alert=True)
        return
    if r["status"] in ("done", "rejected", "cancelled"):
        await cb.answer(f"Заявка уже закрыта: {STATUS_TEXT[r['status']]}", show_alert=True)
        return
    if r["status"] in ("unpaid", "payment_check"):
        await cb.answer("Заявка ещё не оплачена", show_alert=True)
        return

    if action == "auto":
        await cb.answer("Бронирую на сайте 🤖")
        await cb.message.edit_reply_markup()
        asyncio.create_task(process_request(bot, req_id, manual_trigger=True))
    elif action == "manual":
        await db.set_status(req_id, "manual")
        await cb.answer("Заявка закреплена за вами")
        await notify_user_status(bot, req_id)
    elif action == "done":
        await state.set_state(AdminFlow.done_result)
        await state.update_data(req_id=req_id)
        await cb.message.answer(
            f"Отправьте данные очереди для №{req_id} (номер талона, время).\n"
            "Можно текст, фото (скриншот) или PDF. /skip — закрыть без комментария."
        )
        await cb.answer()
    elif action == "reject":
        await state.set_state(AdminFlow.reject_reason)
        await state.update_data(req_id=req_id)
        await cb.message.answer(f"Напишите причину отказа по №{req_id} (/skip — без причины):")
        await cb.answer()


@router.message(AdminFlow.done_result)
async def done_result(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    note = None if msg.text == "/skip" else (msg.text or msg.caption or "Талон прикреплён")
    await db.set_status(req_id, "done", note)
    await notify_user_status(bot, req_id)
    r = await db.get_request(req_id)
    if msg.photo or msg.document:
        try:
            await msg.copy_to(r["tg_id"])
        except Exception as e:  # noqa: BLE001
            log.warning("Faylni mijozga yuborib bo'lmadi: %s", e)
    await msg.answer(f"✅ №{req_id} закрыта, клиент уведомлён.")


@router.message(AdminFlow.reject_reason, F.text)
async def reject_reason(msg: Message, state: FSMContext, bot: Bot):
    req_id = (await state.get_data())["req_id"]
    await state.clear()
    reason = None if msg.text == "/skip" else msg.text
    await db.set_status(req_id, "rejected", reason)
    await notify_user_status(bot, req_id)
    await msg.answer(f"❌ №{req_id} отклонена.")
    r = await db.get_request(req_id)
    if r["paid"]:
        await msg.answer(
            f"💸 Внимание: клиент оплатил <b>{fmt_sum(r['price'])}</b> — верните деньги.\n"
            f"Способ: {METHOD_NAME.get(r['payment_method'], r['payment_method'])}, "
            f"<code>{r['payment_ref']}</code>"
        )


# ---------- Kartaga o'tkazma chekini tasdiqlash ----------

@router.callback_query(F.data.startswith("paycheck:"))
async def payment_check(cb: CallbackQuery, bot: Bot):
    _, action, sid = cb.data.split(":")
    req_id = int(sid)
    r = await db.get_request(req_id)
    if not r or r["status"] != "payment_check":
        await cb.answer("Этот платёж уже проверен", show_alert=True)
        await cb.message.edit_reply_markup()
        return
    who = cb.from_user.full_name
    if action == "ok":
        if not await db.mark_paid(req_id, "card", f"подтвердил: {who}"):
            await cb.answer("Статус уже изменился", show_alert=True)
            return
        await cb.message.edit_reply_markup()
        await cb.message.reply(f"✅ Оплата подтверждена ({who})")
        await bot.send_message(r["tg_id"], t("pay_confirmed", id=req_id))
        await notify_admins_new(bot, req_id)
    else:
        await db.set_status(req_id, "unpaid")
        await cb.message.edit_reply_markup()
        await cb.message.reply(f"❌ Оплата не найдена ({who})")
        await bot.send_message(r["tg_id"], t("pay_not_received", id=req_id), reply_markup=kb.payment_kb(req_id))
    await cb.answer()


# ---------- Ommaviy xabar ----------

@router.message(Command("broadcast"))
async def broadcast_start(msg: Message, state: FSMContext):
    await state.set_state(AdminFlow.broadcast)
    await msg.answer("Отправьте сообщение для рассылки всем пользователям (/cancel — отмена):")


@router.message(AdminFlow.broadcast)
async def broadcast_send(msg: Message, state: FSMContext):
    await state.clear()
    if msg.text == "/cancel":
        await msg.answer("Отменено.")
        return
    sent = 0
    for uid in await db.all_user_ids():
        try:
            await msg.copy_to(uid)
            sent += 1
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(0.05)
    await msg.answer(f"📨 Отправлено: {sent} пользователям.")


# ---------- Mijoz savoliga javob ----------

@router.message(F.reply_to_message.text.contains(QUESTION_TAG))
async def reply_to_client(msg: Message):
    text = msg.reply_to_message.text
    try:
        uid = int(text.split("ID:")[1].split()[0])
    except (IndexError, ValueError):
        await msg.answer("ID клиента не найден.")
        return
    try:
        await msg.bot.send_message(uid, t("operator_reply"))
        await msg.copy_to(uid)
        await msg.answer("✅ Ответ отправлен.")
    except Exception as e:  # noqa: BLE001
        await msg.answer(f"Не удалось отправить: {e}")
