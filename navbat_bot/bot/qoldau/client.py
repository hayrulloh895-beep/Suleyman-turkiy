"""cgr.qoldau.kz saytida brauzer (Playwright) orqali ishlash.

Sayt tuzilishi kodga qattiq yozilmagan: barcha qadamlar `qoldau_scenario.json` faylida.
Sayt o'zgarsa yoki yangi maydon qo'shilsa — faqat JSON ni tahrirlaysiz, kod o'zgarmaydi.
"""
import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from ..config import CHECKPOINT_SITE_NAMES, CHECKPOINTS, config

log = logging.getLogger(__name__)

DIRECTION_RU = {"in": "Въезд", "out": "Выезд"}
VEHICLE_RU = {"truck": "Грузовой"}


class NotConfigured(Exception):
    pass


class SessionExpired(Exception):
    pass


class NoSlots(Exception):
    """Tanlangan sanaga saytda bo'sh navbat yo'q."""


@dataclass
class BookResult:
    ok: bool
    message: str
    screenshot: Path | None = None
    no_slots: bool = False
    booked_date: str | None = None  # qaysi kunga navbat olindi (dd.mm.yyyy)


def candidate_days(r: dict, each_day: bool = True) -> list[date]:
    """Mijoz "shu sanagacha o'tishim kerak" degan — eng yaqin ruxsat etilgan kundan shu sanagacha."""
    deadline = datetime.strptime(r["date"], "%d.%m.%Y").date()
    if not each_day or r.get("date_mode") == "exact":
        # Mijoz saytdagi bo'sh kunlar ro'yxatidan aniq bir kunni tanlagan
        return [deadline] if deadline >= date.today() else []
    start = date.today() + timedelta(days=config.min_days_ahead)
    return [start + timedelta(days=i) for i in range((deadline - start).days + 1)]


def request_vars(r: dict, day: date | None = None) -> dict[str, str]:
    """Ssenariy uchun o'zgaruvchilar. {date} — hozir tekshirilayotgan kun, {deadline} — mijoz aytgan oxirgi kun."""
    d = day or datetime.strptime(r["date"], "%d.%m.%Y").date()
    return {
        "id": str(r["id"]),
        "deadline": r["date"],
        "plate": r["plate"],
        "trailer": r.get("trailer") or "",
        "driver_name": r["driver_name"],
        "phone": r.get("phone") or "",
        "phone_digits": (r.get("phone") or "").lstrip("+"),
        "date": f"{d:%d.%m.%Y}",
        "date_iso": d.isoformat(),
        "day": str(d.day),
        "checkpoint": r["checkpoint"],
        # Saytdagi nom (Нур Жолы / Кольжат / Достык) va botdagi nom (Хоргос / Дулата / Алашанькоу)
        "checkpoint_name": CHECKPOINT_SITE_NAMES.get(r["checkpoint"], r["checkpoint"]),
        "checkpoint_title": CHECKPOINTS.get(r["checkpoint"], r["checkpoint"]),
        "checkpoint_id": str(_checkpoint_ids().get(r["checkpoint"], "")),
        "direction": r["direction"],
        "direction_ru": DIRECTION_RU.get(r["direction"], r["direction"]),
        "vehicle_type": r.get("vehicle_type") or "truck",
        "vehicle_ru": VEHICLE_RU.get(r.get("vehicle_type") or "truck", "Грузовой"),
    }


def _checkpoint_ids() -> dict:
    """Saytdagi punkt ID lari (qoldau_scenario.json → checkpoint_ids), API so'rovlari uchun."""
    try:
        return json.loads(Path(config.scenario_path).read_text(encoding="utf-8")).get("checkpoint_ids", {})
    except Exception:  # noqa: BLE001
        return {}


def _json_get(data, path: str):
    """'data.items.0.free' kabi yo'l bo'yicha JSON qiymatini oladi."""
    for part in [p for p in (path or "").split(".") if p]:
        if isinstance(data, list):
            data = data[int(part)] if part.isdigit() and int(part) < len(data) else None
        elif isinstance(data, dict):
            data = data.get(part)
        else:
            return None
    return data


def _to_count(value) -> int | None:
    """Bo'sh joylar soni: raqam, "12", True/False yoki ro'yxat bo'lishi mumkin."""
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, (list, dict)):
        return len(value)
    if isinstance(value, str):
        digits = "".join(ch for ch in value if ch.isdigit())
        return int(digits) if digits else None
    return None


def _fmt(value: str, vars_: dict) -> str:
    return value.format(**vars_) if isinstance(value, str) else value


class QoldauClient:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()  # saytda bir vaqtda faqat bitta amal
        self._pw = None
        self._browser = None

    # ---------- infratuzilma ----------

    def scenario(self) -> dict:
        return json.loads(Path(config.scenario_path).read_text(encoding="utf-8"))

    def url(self, path: str) -> str:
        return path if path.startswith("http") else config.qoldau_base_url + path

    async def _context(self):
        if not config.storage_state.exists():
            raise SessionExpired(
                "Saytga kirilmagan. Avval `python -m bot.qoldau.login` ni ishga tushiring."
            )
        from playwright.async_api import async_playwright

        if self._browser is None:
            from .explore import launch_browser
            self._pw = await async_playwright().start()
            self._browser = await launch_browser(self._pw, headless=config.headless)
        return await self._browser.new_context(
            storage_state=str(config.storage_state), locale="ru-RU",
            viewport={"width": 1366, "height": 900},
        )

    async def close(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()
        self._browser = self._pw = None

    async def _shot(self, page, name: str) -> Path | None:
        path = config.screenshots_dir / f"{datetime.now():%Y%m%d_%H%M%S}_{name}.png"
        try:
            await page.screenshot(path=str(path), full_page=True)
            return path
        except Exception:  # noqa: BLE001
            return None

    async def _ensure_logged_in(self, page) -> None:
        sc = self.scenario().get("session", {})
        markers = sc.get("login_url_contains", ["login", "auth", "signin"])
        if any(m in page.url.lower() for m in markers):
            raise SessionExpired("Sayt sessiyasi tugagan — qaytadan login qiling.")
        sel = sc.get("logged_in_selector")
        if sel:
            try:
                await page.wait_for_selector(sel, timeout=8000)
            except Exception as e:
                raise SessionExpired("Sahifada kirilganlik belgisi topilmadi — login qiling.") from e

    async def _save_state(self, ctx) -> None:
        # Cookie yangilangan bo'lsa saqlab qo'yamiz — sessiya uzoqroq yashaydi
        try:
            await ctx.storage_state(path=str(config.storage_state))
        except Exception:  # noqa: BLE001
            pass

    # ---------- ochiq metodlar ----------

    async def check_session(self) -> tuple[bool, str]:
        async with self._lock:
            ctx = None
            try:
                ctx = await self._context()
                page = await ctx.new_page()
                await page.goto(self.url(self.scenario()["session"]["check_url"]), wait_until="networkidle")
                await self._ensure_logged_in(page)
                await self._save_state(ctx)
                return True, f"Sessiya faol. Sahifa: {page.url}"
            except (SessionExpired, NotConfigured) as e:
                return False, str(e)
            except Exception as e:  # noqa: BLE001
                log.exception("check_session")
                return False, f"Xatolik: {e}"
            finally:
                if ctx:
                    await ctx.close()

    async def wallet_balance(self) -> tuple[bool, str, Path | None]:
        async with self._lock:
            ctx = None
            try:
                ctx = await self._context()
                page = await ctx.new_page()
                w = self.scenario()["wallet"]
                await page.goto(self.url(w["url"]), wait_until="networkidle")
                await self._ensure_logged_in(page)
                text = ""
                if w.get("balance_selector"):
                    try:
                        text = (await page.inner_text(w["balance_selector"], timeout=8000)).strip()
                    except Exception:  # noqa: BLE001
                        text = ""
                shot = await self._shot(page, "wallet")
                await self._save_state(ctx)
                return True, f"💰 Balans: {text}" if text else "💰 Hamyon sahifasi (skrinshot)", shot
            except SessionExpired as e:
                return False, f"⚠️ {e}", None
            except Exception as e:  # noqa: BLE001
                log.exception("wallet_balance")
                return False, f"Xatolik: {e}", None
            finally:
                if ctx:
                    await ctx.close()

    async def book(self, request: dict) -> BookResult:
        """Mijoz aytgan sanagacha har bir kunni tekshiradi va eng yaqin bo'sh kunga navbat oladi."""
        sc = self.scenario()
        booking = sc.get("booking", {})
        if not booking.get("configured"):
            raise NotConfigured(
                "Avto-band qilish ssenariysi hali sozlanmagan (qoldau_scenario.json → booking.configured)."
            )
        days = candidate_days(request, booking.get("search_each_day", True))
        if not days:
            return BookResult(False, f"Срок {request['date']} уже прошёл", None, no_slots=True)
        async with self._lock:
            ctx = await self._context()
            page = await ctx.new_page()
            page.set_default_timeout(booking.get("timeout_ms", 20000))
            try:
                for day in days:
                    vars_ = request_vars(request, day)
                    try:
                        for i, step in enumerate(booking["steps"], 1):
                            await self._run_step(page, step, vars_)
                            log.debug("Ariza %s, %s: %d-qadam (%s)", request["id"], vars_["date"], i, step.get("action"))
                    except NoSlots:
                        log.info("Ariza %s: %s — joy yo'q, keyingi kun", request["id"], vars_["date"])
                        continue
                    log.info("Ariza %s: %s kuniga navbat olindi", request["id"], vars_["date"])
                    shot = await self._shot(page, f"req{request['id']}_ok")
                    await self._save_state(ctx)
                    msg = _fmt(booking.get("success_template", "Очередь на {date}"), vars_)
                    return BookResult(True, msg, shot, booked_date=vars_["date"])
                shot = await self._shot(page, f"req{request['id']}_noslots")
                await self._save_state(ctx)
                first, last = days[0], days[-1]
                return BookResult(False, f"Нет свободных мест с {first:%d.%m.%Y} по {last:%d.%m.%Y}",
                                  shot, no_slots=True)
            except SessionExpired:
                raise
            except Exception as e:  # noqa: BLE001
                log.exception("book %s", request["id"])
                shot = await self._shot(page, f"req{request['id']}_fail")
                return BookResult(False, f"{type(e).__name__}: {e}"[:500], shot)
            finally:
                try:
                    await ctx.close()
                except Exception:  # noqa: BLE001 — bot to'xtatilayotgan bo'lishi mumkin
                    pass

    def availability_enabled(self) -> bool:
        try:
            return bool(self.scenario().get("availability", {}).get("configured"))
        except Exception:  # noqa: BLE001
            return False

    async def available_dates(self, checkpoint: str, direction: str) -> dict[date, int | None]:
        """Saytda qaysi kunlarda bo'sh joy borligini qaytaradi: {kun: bo'sh joylar soni (None — noma'lum)}.

        Ikki usul (qoldau_scenario.json → availability.mode):
          "api"   — saytning ichki API manziliga so'rov (tez);
          "steps" — har bir kun uchun sahifada qadamlar, "no_slots_if" bilan (sekinroq).
        """
        av = self.scenario().get("availability", {})
        if not av.get("configured"):
            raise NotConfigured("Bo'sh kunlarni ko'rsatish hali sozlanmagan (availability.configured).")
        start = date.today() + timedelta(days=config.min_days_ahead)
        days = [start + timedelta(days=i) for i in range(int(av.get("days", 30)))]
        base = {"id": "0", "date": days[0].strftime("%d.%m.%Y"), "checkpoint": checkpoint,
                "direction": direction, "plate": "", "driver_name": "", "vehicle_type": "truck"}
        result: dict[date, int | None] = {}
        async with self._lock:
            ctx = await self._context()
            page = await ctx.new_page()
            page.set_default_timeout(av.get("timeout_ms", 20000))
            try:
                if av.get("mode", "steps") == "api":
                    result = await self._availability_api(page, av, base, days)
                else:
                    for day in days:
                        vars_ = request_vars(base, day)
                        try:
                            for step in av["steps"]:
                                await self._run_step(page, step, vars_)
                        except NoSlots:
                            continue
                        result[day] = _to_count(vars_.get("free")) if "free" in vars_ else None
                await self._save_state(ctx)
            finally:
                try:
                    await ctx.close()
                except Exception:  # noqa: BLE001
                    pass
        return {d: n for d, n in result.items() if n is None or n > 0}

    async def _availability_api(self, page, av: dict, base: dict, days: list[date]) -> dict:
        api = av["api"]
        first = request_vars(base, days[0])
        if api.get("open_url"):  # cookie/token paydo bo'lishi uchun avval sahifani ochamiz
            await page.goto(self.url(_fmt(api["open_url"], first)), wait_until="networkidle")
            await self._ensure_logged_in(page)
        async def fetch(vars_: dict):
            vars_ = {**vars_, "date_from_iso": days[0].isoformat(), "date_to_iso": days[-1].isoformat(),
                     "date_from": days[0].strftime("%d.%m.%Y"), "date_to": days[-1].strftime("%d.%m.%Y")}
            url = self.url(_fmt(api["url"], vars_))
            if api.get("method", "GET").upper() == "POST":
                body = json.loads(_fmt(json.dumps(api.get("body", {}), ensure_ascii=False), vars_))
                resp = await page.request.post(url, data=body)
            else:
                resp = await page.request.get(url)
            if resp.status in (401, 403):
                raise SessionExpired("Sayt API: ruxsat yo'q (401/403) — qaytadan kiring.")
            return await resp.json()
        out: dict[date, int | None] = {}
        if api.get("per_day", False):
            for day in days:
                data = await fetch(request_vars(base, day))
                out[day] = _to_count(_json_get(data, api.get("free_path", "")))
        else:
            data = await fetch(first)
            for item in _json_get(data, api.get("items_path", "")) or []:
                raw = str(_json_get(item, api.get("date_field", "date")) or "")[:10]
                try:
                    d = (datetime.strptime(raw, "%d.%m.%Y") if "." in raw else datetime.fromisoformat(raw)).date()
                except ValueError:
                    continue
                if d in days:
                    out[d] = _to_count(_json_get(item, api.get("free_field", "free")))
        return out

    async def _run_step(self, page, step: dict, vars_: dict) -> None:
        a = step["action"]
        sel = _fmt(step.get("selector", ""), vars_)
        if step.get("only_if") and not vars_.get(step["only_if"]):
            return  # masalan tirkama bo'lmasa, tirkama maydonini o'tkazib yuborish
        if a == "goto":
            await page.goto(self.url(_fmt(step["url"], vars_)), wait_until="networkidle")
            await self._ensure_logged_in(page)
        elif a == "click":
            await page.locator(sel).first.click()
        elif a == "fill":
            loc = page.locator(sel).first
            await loc.fill("")
            await loc.fill(_fmt(step["value"], vars_))
        elif a == "type":  # maskali inputlar uchun (sekin terish)
            loc = page.locator(sel).first
            await loc.click()
            await loc.press_sequentially(_fmt(step["value"], vars_), delay=60)
        elif a == "select":
            kw = {"label": _fmt(step["label"], vars_)} if "label" in step else {"value": _fmt(step["value"], vars_)}
            await page.locator(sel).first.select_option(**kw)
        elif a == "press":
            await page.keyboard.press(step["key"])
        elif a == "wait":
            await page.wait_for_timeout(step.get("ms", 1000))
        elif a == "wait_for":
            await page.wait_for_selector(sel, state=step.get("state", "visible"))
        elif a == "expect":  # natija tekshiruvi: topilmasa xato
            await page.wait_for_selector(sel, timeout=step.get("timeout_ms", 15000))
        elif a in ("fail_if", "no_slots_if"):
            # "fail_if" — xato belgisi; "no_slots_if" — shu sanaga bo'sh joy yo'qligi belgisi
            if await page.locator(sel).count() > 0:
                text = (await page.locator(sel).first.inner_text()).strip()
                if a == "no_slots_if" or step.get("no_slots"):
                    raise NoSlots(_fmt(step.get("message", "Нет свободных мест на {date}"), vars_))
                raise RuntimeError(step.get("message", "Saytda xato") + f": {text}")
        elif a == "extract":
            vars_[step["as"]] = (await page.locator(sel).first.inner_text()).strip()
        else:
            raise ValueError(f"Noma'lum action: {a}")


qoldau = QoldauClient()
