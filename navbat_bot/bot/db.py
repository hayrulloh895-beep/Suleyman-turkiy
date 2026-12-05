from datetime import datetime, timedelta

import aiosqlite

from .config import config
from .i18n import TEXTS

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT,
    phone TEXT,
    lang TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER NOT NULL,
    checkpoint TEXT NOT NULL,
    direction TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    plate TEXT NOT NULL,
    trailer TEXT,
    driver_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    result TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    price INTEGER NOT NULL DEFAULT 0,
    paid INTEGER NOT NULL DEFAULT 0,
    payment_method TEXT,
    payment_ref TEXT,
    paid_at TEXT,
    booked_date TEXT,
    date_mode TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS slot_watch (
    tg_id INTEGER NOT NULL,
    checkpoint TEXT NOT NULL,
    direction TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (tg_id, checkpoint, direction)
);
CREATE INDEX IF NOT EXISTS idx_requests_status ON requests(status);
CREATE INDEX IF NOT EXISTS idx_requests_tg ON requests(tg_id);
"""

# Eski bazaga qo'shiladigan ustunlar: {jadval: {ustun: ta'rif}}
MIGRATIONS = {
    "requests": {
        "price": "price INTEGER NOT NULL DEFAULT 0",
        "paid": "paid INTEGER NOT NULL DEFAULT 0",
        "payment_method": "payment_method TEXT",
        "payment_ref": "payment_ref TEXT",
        "paid_at": "paid_at TEXT",
        "booked_date": "booked_date TEXT",
        "date_mode": "date_mode TEXT",
    },
    "users": {
        "lang": "lang TEXT",
    },
}

# Ariza holatlari (ruscha nomlari i18n.py da: st_...)
STATUSES = ("unpaid", "payment_check", "new", "processing", "manual", "no_slots", "done", "rejected", "cancelled")
STATUS_TEXT = {st: TEXTS[f"st_{st}"] for st in STATUSES}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


async def init_db() -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.executescript(SCHEMA)
        # Eski bazaga yangi ustunlarni qo'shish (migratsiya)
        for table, columns in MIGRATIONS.items():
            cur = await db.execute(f"PRAGMA table_info({table})")
            existing = {r[1] for r in await cur.fetchall()}
            for col, ddl in columns.items():
                if col not in existing:
                    await db.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")
        await db.commit()


async def upsert_user(tg_id: int, username: str | None, full_name: str) -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            """INSERT INTO users (tg_id, username, full_name, created_at) VALUES (?, ?, ?, ?)
               ON CONFLICT(tg_id) DO UPDATE SET username=excluded.username, full_name=excluded.full_name""",
            (tg_id, username, full_name, _now()),
        )
        await db.commit()


async def create_request(data: dict) -> int:
    now = _now()
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            """INSERT INTO requests (tg_id, checkpoint, direction, vehicle_type, plate, trailer,
                   driver_name, phone, date, date_mode, status, price, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data["tg_id"], data["checkpoint"], data["direction"], data.get("vehicle_type", "truck"),
                data["plate"], data.get("trailer"), data["driver_name"], data.get("phone", ""),
                data["date"], data.get("date_mode"), data.get("status", "new"), data.get("price", 0), now, now,
            ),
        )
        await db.commit()
        return cur.lastrowid


async def get_request(req_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM requests WHERE id=?", (req_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def user_requests(tg_id: int, limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM requests WHERE tg_id=? ORDER BY id DESC LIMIT ?", (tg_id, limit)
        )
        return [dict(r) for r in await cur.fetchall()]


async def requests_by_status(*statuses: str, limit: int = 30) -> list[dict]:
    q = ",".join("?" * len(statuses))
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            f"SELECT * FROM requests WHERE status IN ({q}) ORDER BY id LIMIT ?", (*statuses, limit)
        )
        return [dict(r) for r in await cur.fetchall()]


async def set_status(req_id: int, status: str, result: str | None = None) -> None:
    async with aiosqlite.connect(config.db_path) as db:
        if result is None:
            await db.execute(
                "UPDATE requests SET status=?, updated_at=? WHERE id=?", (status, _now(), req_id)
            )
        else:
            await db.execute(
                "UPDATE requests SET status=?, result=?, updated_at=? WHERE id=?",
                (status, result, _now(), req_id),
            )
        await db.commit()


async def change_date(req_id: int, new_date: str, date_mode: str | None = None) -> bool:
    """Bo'sh joy topilmagan ariza sanasini o'zgartiradi va qayta navbatga qo'yadi."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            """UPDATE requests SET date=?, date_mode=?, status='new', result=NULL, booked_date=NULL,
                   attempts=0, updated_at=?
               WHERE id=? AND status='no_slots'""",
            (new_date, date_mode, _now(), req_id),
        )
        await db.commit()
        return cur.rowcount == 1


async def reset_processing() -> int:
    """Bot qidiruv o'rtasida to'xtatilgan bo'lsa — "В обработке" arizalarni qayta navbatga qaytaradi."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("UPDATE requests SET status='new', updated_at=? WHERE status='processing'", (_now(),))
        await db.commit()
        return cur.rowcount


async def set_booked(req_id: int, booked_date: str, result: str) -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE requests SET status='done', booked_date=?, result=?, updated_at=? WHERE id=?",
            (booked_date, result, _now(), req_id),
        )
        await db.commit()


async def stale_no_slots(minutes: int, limit: int = 5) -> list[dict]:
    """Qayta qidirish vaqti kelgan "joy yo'q" arizalar (eng eskisi birinchi)."""
    cutoff = (datetime.now() - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM requests WHERE status='no_slots' AND updated_at < ? ORDER BY updated_at LIMIT ?",
            (cutoff, limit),
        )
        return [dict(r) for r in await cur.fetchall()]


async def mark_paid(req_id: int, method: str, ref: str) -> bool:
    """To'lovni qayd etadi. Faqat to'lanmagan ariza uchun ishlaydi (ikki marta tasdiqlanmasligi uchun)."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            """UPDATE requests SET paid=1, payment_method=?, payment_ref=?, status='new',
                   paid_at=?, updated_at=?
               WHERE id=? AND paid=0 AND status IN ('unpaid', 'payment_check')""",
            (method, ref, _now(), _now(), req_id),
        )
        await db.commit()
        return cur.rowcount == 1


async def inc_attempts(req_id: int) -> int:
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute("UPDATE requests SET attempts=attempts+1 WHERE id=?", (req_id,))
        await db.commit()
        cur = await db.execute("SELECT attempts FROM requests WHERE id=?", (req_id,))
        return (await cur.fetchone())[0]


async def all_user_ids() -> list[int]:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("SELECT tg_id FROM users")
        return [r[0] for r in await cur.fetchall()]


async def stats() -> dict:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("SELECT status, COUNT(*) FROM requests GROUP BY status")
        by_status = {s: c for s, c in await cur.fetchall()}
        cur = await db.execute("SELECT COUNT(*) FROM users")
        users = (await cur.fetchone())[0]
        cur = await db.execute("SELECT COUNT(*), COALESCE(SUM(price), 0) FROM requests WHERE paid=1")
        paid_count, revenue = await cur.fetchone()
    return {"users": users, "by_status": by_status, "paid_count": paid_count, "revenue": revenue}


async def payments(limit: int | None = None) -> list[dict]:
    """To'langan arizalar, eng yangisi birinchi."""
    q = "SELECT * FROM requests WHERE paid=1 ORDER BY COALESCE(paid_at, updated_at) DESC"
    params: tuple = ()
    if limit:
        q += " LIMIT ?"
        params = (limit,)
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(q, params)
        return [dict(r) for r in await cur.fetchall()]


async def revenue_summary() -> dict:
    """Tushum: bugun / shu oy / jami, va qaytarilishi kerak bo'lgan summa."""
    today = datetime.now().strftime("%Y-%m-%d")
    month = datetime.now().strftime("%Y-%m")
    paid_day = "substr(COALESCE(paid_at, updated_at), 1, 10)"
    async with aiosqlite.connect(config.db_path) as db:
        async def one(where: str, params: tuple = ()) -> tuple[int, int]:
            cur = await db.execute(
                f"SELECT COUNT(*), COALESCE(SUM(price), 0) FROM requests WHERE paid=1 AND {where}", params
            )
            return tuple(await cur.fetchone())

        return {
            "today": await one(f"{paid_day} = ?", (today,)),
            "month": await one(f"substr({paid_day}, 1, 7) = ?", (month,)),
            "total": await one("1=1"),
            "refund": await one("status IN ('rejected', 'cancelled')"),
        }


PAID_AT = "COALESCE(paid_at, updated_at)"


async def monthly_stats(months: int = 12) -> list[dict]:
    """Oylar bo'yicha statistika (eng yangi oy birinchi).

    requests — yaratilgan arizalar, clients — ariza bergan noyob mijozlar,
    done — navbat olingan, paid/income — shu oyda tasdiqlangan to'lovlar,
    refund — rad etilgan/bekor qilingan, lekin to'langan (qaytarilishi kerak),
    new_users — botga birinchi marta kirganlar.
    """
    out: dict[str, dict] = {}

    def row(m: str) -> dict:
        return out.setdefault(m, {"month": m, "requests": 0, "clients": 0, "done": 0, "paid": 0,
                                  "income": 0, "refund": 0, "new_users": 0})

    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            """SELECT substr(created_at, 1, 7) m, COUNT(*), COUNT(DISTINCT tg_id),
                      SUM(status = 'done')
               FROM requests GROUP BY m"""
        )
        for m, n, clients, done in await cur.fetchall():
            row(m).update(requests=n, clients=clients, done=done or 0)
        cur = await db.execute(
            f"""SELECT substr({PAID_AT}, 1, 7) m, COUNT(*), COALESCE(SUM(price), 0),
                       COALESCE(SUM(CASE WHEN status IN ('rejected', 'cancelled') THEN price END), 0)
                FROM requests WHERE paid = 1 GROUP BY m"""
        )
        for m, n, income, refund in await cur.fetchall():
            row(m).update(paid=n, income=income, refund=refund)
        cur = await db.execute(
            "SELECT substr(created_at, 1, 7) m, COUNT(*) FROM users WHERE created_at IS NOT NULL GROUP BY m"
        )
        for m, n in await cur.fetchall():
            row(m)["new_users"] = n
    row(datetime.now().strftime("%Y-%m"))  # joriy oy doim ko'rinsin
    return sorted((v for k, v in out.items() if k), key=lambda x: x["month"], reverse=True)[:months]


async def day_summary(day: str) -> dict:
    """Bir kunlik qisqa hisobot (day = 'YYYY-MM-DD')."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "SELECT COUNT(*), COUNT(DISTINCT tg_id) FROM requests WHERE substr(created_at, 1, 10) = ?", (day,)
        )
        requests, clients = await cur.fetchone()
        cur = await db.execute(
            f"SELECT COUNT(*), COALESCE(SUM(price), 0) FROM requests WHERE paid = 1 AND substr({PAID_AT}, 1, 10) = ?",
            (day,),
        )
        paid, income = await cur.fetchone()
        cur = await db.execute(
            "SELECT COUNT(*) FROM requests WHERE status = 'done' AND substr(updated_at, 1, 10) = ?", (day,)
        )
        done = (await cur.fetchone())[0]
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE substr(created_at, 1, 10) = ?", (day,))
        new_users = (await cur.fetchone())[0]
    return {"day": day, "requests": requests, "clients": clients, "paid": paid, "income": income,
            "done": done, "new_users": new_users}


async def add_watch(tg_id: int, checkpoint: str, direction: str) -> None:
    """Mijoz "bo'sh kun chiqsa xabar bering" dedi."""
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "INSERT OR REPLACE INTO slot_watch (tg_id, checkpoint, direction, created_at) VALUES (?, ?, ?, ?)",
            (tg_id, checkpoint, direction, _now()),
        )
        await db.commit()


async def pop_watchers(checkpoint: str, direction: str) -> list[int]:
    """Kutayotgan mijozlarni qaytaradi va ro'yxatdan o'chiradi (bir martalik xabar)."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "SELECT tg_id FROM slot_watch WHERE checkpoint=? AND direction=?", (checkpoint, direction))
        ids = [r[0] for r in await cur.fetchall()]
        await db.execute("DELETE FROM slot_watch WHERE checkpoint=? AND direction=?", (checkpoint, direction))
        await db.commit()
        return ids
