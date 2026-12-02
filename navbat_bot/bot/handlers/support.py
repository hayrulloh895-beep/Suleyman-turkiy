"""Boshqa handlerlar ushlamagan xabarlar — operatorga savol sifatida yuboriladi."""
from html import escape

from aiogram import Bot, F, Router
from aiogram.types import Message

from ..config import config
from ..i18n import t
from ..notify import admin_targets

router = Router(name="support")


@router.message(F.chat.type == "private", F.text, ~F.from_user.id.in_(config.admin_ids))
async def question(msg: Message, bot: Bot, lang: str):
    u = msg.from_user
    header = (
        f"💬 #savol\nID: {u.id} \n"
        f"Mijoz: {escape(u.full_name)}" + (f" (@{u.username})" if u.username else "") + f" [{lang}]" +
        f"\n\n{escape(msg.text)}\n\n<i>Javob berish uchun shu xabarga reply qiling.</i>"
    )
    for chat in admin_targets():
        try:
            await bot.send_message(chat, header)
        except Exception:  # noqa: BLE001
            pass
    await msg.answer(t(lang, "question_sent"))
