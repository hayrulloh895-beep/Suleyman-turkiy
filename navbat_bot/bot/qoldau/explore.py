"""Saytni "o'rgatish": operator saytda bir marta qo'lda navbat oladi, bu dastur esa
har bir bosish, to'ldirilgan maydon, sahifa (HTML + skrinshot) va sayt javoblarini yozib oladi.

    python -m bot.qoldau.explore        (Windows: saytni_organish.bat)

Natija: saytni_organish_natija.zip — shu faylni dasturchiga yuborasiz, u avtomatik
navbat olish ssenariysini (qoldau_scenario.json) yozadi. Kirish (login) sessiyasi ham
data/qoldau_session.json ga saqlanadi — bot shu sessiya bilan saytga kiradi.
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime

from ..config import BASE_DIR, DATA_DIR, config

OUT_DIR = DATA_DIR / "organish"
RESULT_ZIP = BASE_DIR / "saytni_organish_natija.zip"
MAX_SNAPSHOTS = 200
MAX_BODY = 40_000

RECORDER_JS = r"""
(() => {
  if (window.__recInstalled) return; window.__recInstalled = true;
  const txt = s => (s || '').replace(/\s+/g, ' ').trim().slice(0, 150);
  const cssPath = el => {
    const parts = [];
    while (el && el.nodeType === 1 && parts.length < 7) {
      let p = el.tagName.toLowerCase();
      if (el.id) { parts.unshift(p + '#' + CSS.escape(el.id)); break; }
      const cls = typeof el.className === 'string'
        ? el.className.split(/\s+/).filter(c => c && !/\d{3,}/.test(c)).slice(0, 2) : [];
      if (cls.length) p += '.' + cls.map(c => CSS.escape(c)).join('.');
      const sib = el.parentElement ? [...el.parentElement.children].filter(c => c.tagName === el.tagName) : [];
      if (sib.length > 1) p += ':nth-of-type(' + (sib.indexOf(el) + 1) + ')';
      parts.unshift(p); el = el.parentElement;
    }
    return parts.join(' > ');
  };
  const labelOf = el => {
    if (el.labels && el.labels.length) return txt(el.labels[0].innerText);
    const ref = el.getAttribute && el.getAttribute('aria-labelledby');
    const l = ref && document.getElementById(ref);
    return l ? txt(l.innerText) : '';
  };
  const describe = raw => {
    const el = (raw.closest && raw.closest('button, a, [role=button], [role=option], [role=menuitem], ' +
      '[role=gridcell], [role=tab], td, li, label, input, select, textarea')) || raw;
    const a = n => (el.getAttribute && el.getAttribute(n)) || '';
    return {
      tag: (el.tagName || '').toLowerCase(), id: el.id || '', name: a('name'), type: a('type'),
      role: a('role'), placeholder: a('placeholder'), aria: a('aria-label'), title: a('title'),
      testid: a('data-testid') || a('data-test') || a('data-qa'), href: a('href'),
      label: labelOf(el), text: txt(el.innerText || el.value || ''),
      cls: typeof el.className === 'string' ? txt(el.className) : '', css: cssPath(el),
    };
  };
  const send = (kind, el, extra) => {
    try { window.__rec(Object.assign({ kind, url: location.href, el: describe(el) }, extra || {})); } catch (e) {}
  };
  document.addEventListener('click', e => send('click', e.target), true);
  document.addEventListener('change', e => {
    const el = e.target;
    if (el.tagName === 'SELECT') {
      const o = el.options[el.selectedIndex];
      send('select', el, { value: el.value, option: txt(o && o.text) });
    } else if (el.type === 'password') send('fill', el, { value: '***' });
    else if (el.type === 'checkbox' || el.type === 'radio') send('check', el, { checked: el.checked });
    else send('fill', el, { value: (el.value || '').slice(0, 300) });
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Enter') send('press_enter', e.target); }, true);
})();
"""


class Recorder:
    def __init__(self, context) -> None:
        self.ctx = context
        self.step = 0
        self.snap_no = 0
        self.last_html_hash = None
        self.actions = (OUT_DIR / "actions.jsonl").open("a", encoding="utf-8")
        self.network = (OUT_DIR / "network.jsonl").open("a", encoding="utf-8")

    def _write(self, f, data: dict) -> None:
        data = {"time": datetime.now().strftime("%H:%M:%S"), **data}
        f.write(json.dumps(data, ensure_ascii=False) + "\n")
        f.flush()

    async def on_event(self, source, data: dict) -> None:
        self.step += 1
        data["step"] = self.step
        self._write(self.actions, data)
        el = data.get("el", {})
        what = el.get("text") or el.get("placeholder") or el.get("name") or el.get("css")
        print(f"  {self.step:>3}. {data['kind']:<11} {what[:60]}"
              + (f"  = {data['value'][:40]}" if data.get("value") else ""))
        self.schedule_snapshot(source["page"], f"{self.step:03d}_{data['kind']}")

    def schedule_snapshot(self, page, name: str, delay: float = 1.5) -> None:
        asyncio.create_task(self._snapshot_later(page, name, delay))

    async def _snapshot_later(self, page, name: str, delay: float) -> None:
        await asyncio.sleep(delay)
        await self.snapshot(page, name)

    async def snapshot(self, page, name: str) -> None:
        if self.snap_no >= MAX_SNAPSHOTS or page.is_closed():
            return
        try:
            html = await page.content()
            h = hash(html)
            if h == self.last_html_hash:
                return  # sahifa o'zgarmagan — takror saqlamaymiz
            self.last_html_hash = h
            self.snap_no += 1
            base = OUT_DIR / f"{self.snap_no:03d}_{name}"
            base.with_suffix(".html").write_text(f"<!-- {page.url} -->\n" + html, encoding="utf-8")
            await page.screenshot(path=str(base.with_suffix(".png")), full_page=True)
        except Exception:  # noqa: BLE001 — sahifa yopilgan bo'lishi mumkin
            pass
        await self.save_session()

    async def save_session(self) -> None:
        try:
            await self.ctx.storage_state(path=str(config.storage_state))
        except Exception:  # noqa: BLE001
            pass

    async def on_response(self, resp) -> None:
        req = resp.request
        if req.resource_type not in ("xhr", "fetch", "document"):
            return
        entry = {"method": req.method, "url": resp.url, "status": resp.status, "type": req.resource_type}
        post = req.post_data or ""
        if post:
            entry["post"] = "***" if "password" in post.lower() else post[:5000]
        ctype = resp.headers.get("content-type", "")
        if req.resource_type != "document" and ("json" in ctype or "text" in ctype):
            try:
                entry["body"] = (await resp.text())[:MAX_BODY]
            except Exception:  # noqa: BLE001
                pass
        self._write(self.network, entry)

    def attach(self, page) -> None:
        page.on("response", lambda r: asyncio.create_task(self.on_response(r)))
        page.on("load", lambda _p: self.schedule_snapshot(page, "page", delay=1.0))
        page.on("framenavigated", lambda fr: fr == page.main_frame and self._write(
            self.actions, {"kind": "nav", "url": fr.url}))

    def close(self) -> None:
        self.actions.close()
        self.network.close()


async def launch_browser(pw, headless: bool):
    """Avval kompyuterdagi Google Chrome / Edge, bo'lmasa Playwright Chromium (kerak bo'lsa o'rnatadi)."""
    for kw in ({"channel": "chrome"}, {"channel": "msedge"}, {}):
        try:
            return await pw.chromium.launch(headless=headless, **kw)
        except Exception:  # noqa: BLE001
            continue
    print("Brauzer o'rnatilmoqda (bir marta, 2-5 daqiqa)...")
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
    return await pw.chromium.launch(headless=headless)


async def main() -> None:
    from playwright.async_api import async_playwright

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    start_url = config.qoldau_base_url + json.loads(
        config.scenario_path.read_text(encoding="utf-8"))["session"]["check_url"]

    print(__doc__)
    print("=" * 70)
    print(" Brauzer ochiladi. Quyidagilarni bajaring:")
    print("  1) Saytga kiring (login / ЭЦП), agar so'ralsa.")
    print("  2) BO'SH JOY YO'Q sanani tanlab ko'ring — 'мест нет' degan yozuv chiqsin.")
    print("  3) Keyin bo'sh joy BOR sanani tanlab, navbatni oxirigacha oling.")
    print("  4) Tugagach brauzerni yoping (X). Natija o'zi saqlanadi.")
    print("=" * 70)

    async with async_playwright() as pw:
        browser = await launch_browser(pw, headless=False)
        kw = {"locale": "ru-RU", "viewport": {"width": 1366, "height": 850}}
        if config.storage_state.exists():
            kw["storage_state"] = str(config.storage_state)
        ctx = await browser.new_context(**kw)
        rec = Recorder(ctx)
        await ctx.expose_binding("__rec", rec.on_event)
        await ctx.add_init_script(RECORDER_JS)
        ctx.on("page", rec.attach)
        page = await ctx.new_page()
        await page.goto(start_url)

        last_save = time.monotonic()
        while browser.is_connected() and any(not p.is_closed() for p in ctx.pages):
            await asyncio.sleep(1)
            if time.monotonic() - last_save > 15:
                await rec.save_session()
                last_save = time.monotonic()
        rec.close()
        try:
            await browser.close()
        except Exception:  # noqa: BLE001
            pass

    make_zip()


def make_zip() -> None:
    files = sorted(OUT_DIR.iterdir())
    with zipfile.ZipFile(RESULT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f"organish/{f.name}")
        sc = config.scenario_path
        z.write(sc, sc.name)
    size = RESULT_ZIP.stat().st_size / 1024 / 1024
    print()
    print(f"✅ Tayyor! {len(files)} ta fayl yozildi -> {RESULT_ZIP.name} ({size:.1f} MB)")
    print("   Shu faylni dasturchiga (Claude'ga) yuboring.")
    if os.name == "nt":
        subprocess.run(["explorer", "/select,", str(RESULT_ZIP)], check=False)


if __name__ == "__main__":
    asyncio.run(main())
