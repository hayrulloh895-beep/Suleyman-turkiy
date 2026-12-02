"""Saytga bir marta qo'lda kirib, sessiyani saqlash.

Ishga tushirish (ekrani bor kompyuterda):
    python -m bot.qoldau.login

Brauzer ochiladi → cgr.qoldau.kz ga odatdagidek kiring (SMS / ЭЦП) →
terminalga qaytib Enter bosing. Sessiya data/qoldau_session.json ga saqlanadi.
Agar bot ekransiz serverda ishlasa — shu faylni serverdagi navbat_bot/data/ ga ko'chiring.
"""
import asyncio

from playwright.async_api import async_playwright

from ..config import config


async def main() -> None:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        ctx = await browser.new_context(locale="ru-RU", viewport={"width": 1366, "height": 900})
        page = await ctx.new_page()
        await page.goto(config.qoldau_base_url + "/ru")
        print("\nBrauzerda saytga kiring (login qiling), hamyon sahifasi ochilganiga ishonch hosil qiling.")
        await asyncio.get_running_loop().run_in_executor(None, input, "Tayyor bo'lsa Enter bosing... ")
        await ctx.storage_state(path=str(config.storage_state))
        print(f"✅ Sessiya saqlandi: {config.storage_state}")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
