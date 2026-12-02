from html import escape

from .config import CHECKPOINTS
from .i18n import DEFAULT_LANG, t


def fmt_sum(amount: int, lang: str = DEFAULT_LANG) -> str:
    return f"{amount:,}".replace(",", " ") + " " + t(lang, "currency")


def request_card(r: dict, lang: str = DEFAULT_LANG, with_user: bool = False) -> str:
    """Ariza kartochkasi. Mijozga — uning tilida, adminga — o'zbekcha (lang='uz')."""
    lines = [
        f"<b>{t(lang, 'card_title', id=r['id'])}</b>",
        f"{t(lang, 'card_status')}: {t(lang, 'st_' + r['status'])}",
        "",
        f"{t(lang, 'card_checkpoint')}: <b>{escape(CHECKPOINTS.get(r['checkpoint'], r['checkpoint']))}</b>",
        f"{t(lang, 'card_direction')}: {t(lang, 'dir_' + r['direction'])}",
        f"{t(lang, 'card_vehicle')}: {t(lang, 'veh_' + r['vehicle_type'])}",
        f"{t(lang, 'card_plate')}: <code>{escape(r['plate'])}</code>",
    ]
    if r.get("trailer"):
        lines.append(f"{t(lang, 'card_trailer')}: <code>{escape(r['trailer'])}</code>")
    lines += [
        f"{t(lang, 'card_driver')}: {escape(r['driver_name'])}",
        f"{t(lang, 'card_phone')}: {escape(r['phone'])}",
        f"{t(lang, 'card_date')}: <b>{escape(r['date'])}</b>",
    ]
    if r.get("price"):
        paid = t(lang, "card_paid") if r.get("paid") else t(lang, "card_unpaid")
        lines.append(f"{t(lang, 'card_price')}: <b>{fmt_sum(r['price'], lang)}</b> ({paid})")
    if r.get("result"):
        lines += ["", f"{t(lang, 'card_result')}: {escape(r['result'])}"]
    if with_user:
        lines += ["", f"Telegram: <a href='tg://user?id={r['tg_id']}'>{r['tg_id']}</a>"]
    return "\n".join(lines)
