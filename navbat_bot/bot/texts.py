from datetime import date
from html import escape

from .config import CHECKPOINTS, CURRENCY
from .i18n import TEXTS, t


def fmt_sum(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " " + CURRENCY


def fmt_date(d: date) -> str:
    return f"{d:%d.%m.%Y} ({TEXTS['weekdays'][d.weekday()]})"


def request_card(r: dict, with_user: bool = False) -> str:
    lines = [
        f"<b>{t('card_title', id=r['id'])}</b>",
        f"{t('card_status')}: {t('st_' + r['status'])}",
        "",
        f"{t('card_driver')}: {escape(r['driver_name'])}",
        f"{t('card_truck')}: <code>{escape(r['plate'])}</code>",
        f"{t('card_trailer')}: " + (f"<code>{escape(r['trailer'])}</code>" if r.get("trailer") else t("card_no_trailer")),
        f"{t('card_direction')}: {t('dir_' + r['direction'])}",
        f"{t('card_checkpoint')}: <b>{escape(CHECKPOINTS.get(r['checkpoint'], r['checkpoint']))}</b>",
        f"{t('card_date_exact' if r.get('date_mode') == 'exact' else 'card_date')}: <b>{escape(r['date'])}</b>",
    ]
    if r.get("booked_date"):
        lines.append(f"{t('card_booked')}: <b>{escape(r['booked_date'])}</b>")
    if r.get("price"):
        paid = t("card_paid") if r.get("paid") else t("card_unpaid")
        lines.append(f"{t('card_price')}: <b>{fmt_sum(r['price'])}</b> ({paid})")
    if r.get("result"):
        lines += ["", f"{t('card_result')}: {escape(r['result'])}"]
    if with_user:
        lines += ["", f"Telegram: <a href='tg://user?id={r['tg_id']}'>{r['tg_id']}</a>"]
    return "\n".join(lines)
