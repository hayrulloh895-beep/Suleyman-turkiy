from html import escape

from .config import CHECKPOINTS, DIRECTIONS, VEHICLE_TYPES
from .db import STATUS_TEXT

WELCOME = (
    "Assalomu alaykum, <b>{name}</b>! 👋\n\n"
    "Bu bot orqali Qozog'iston chegarasidan o'tish uchun <b>elektron navbat</b> olishingiz mumkin.\n\n"
    "Kerakli bo'limni tanlang 👇"
)

HELP = (
    "<b>ℹ️ Qanday ishlaydi?</b>\n\n"
    "1️⃣ «🚗 Navbat olish» tugmasini bosing\n"
    "2️⃣ Chegara punkti, yo'nalish, transport va sanani tanlang\n"
    "3️⃣ Davlat raqami va haydovchi ma'lumotlarini kiriting\n"
    "4️⃣ Arizani tasdiqlang va xizmat haqini to'lang 💳\n"
    "5️⃣ Navbat olingach, bot sizga xabar beradi ✅\n\n"
    "Arizangiz holatini «📋 Mening arizalarim» bo'limida ko'rasiz."
)


def fmt_sum(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " so'm"


def request_card(r: dict, with_user: bool = False) -> str:
    lines = [
        f"<b>📄 Ariza №{r['id']}</b>",
        f"Holati: {STATUS_TEXT.get(r['status'], r['status'])}",
        "",
        f"🛂 Punkt: <b>{escape(CHECKPOINTS.get(r['checkpoint'], r['checkpoint']))}</b>",
        f"🧭 Yo'nalish: {DIRECTIONS.get(r['direction'], r['direction'])}",
        f"🚘 Transport: {VEHICLE_TYPES.get(r['vehicle_type'], r['vehicle_type'])}",
        f"🔢 Davlat raqami: <code>{escape(r['plate'])}</code>",
    ]
    if r.get("trailer"):
        lines.append(f"🔗 Tirkama: <code>{escape(r['trailer'])}</code>")
    lines += [
        f"👤 Haydovchi: {escape(r['driver_name'])}",
        f"📞 Telefon: {escape(r['phone'])}",
        f"📅 Sana: <b>{escape(r['date'])}</b>",
    ]
    if r.get("price"):
        paid = "✅ to'langan" if r.get("paid") else "❌ to'lanmagan"
        lines.append(f"💰 Narx: <b>{fmt_sum(r['price'])}</b> ({paid})")
    if r.get("result"):
        lines += ["", f"📝 Natija: {escape(r['result'])}"]
    if with_user:
        lines += ["", f"Telegram: <a href='tg://user?id={r['tg_id']}'>{r['tg_id']}</a>"]
    return "\n".join(lines)
