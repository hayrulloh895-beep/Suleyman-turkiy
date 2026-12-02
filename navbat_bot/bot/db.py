from datetime import datetime

import aiosqlite

from .config import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT,
    phone TEXT,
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
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_requests_status ON requests(status);
CREATE INDEX IF NOT EXISTS idx_requests_tg ON requests(tg_id);
"""

MIGRATIONS = {
    "price": "price INTEGER NOT NULL DEFAULT 0",
    "paid": "paid INTEGER NOT NULL DEFAULT 0",
    "payment_method": "payment_method TEXT",
    "payment_ref": "payment_ref TEXT",
}

# Ariza holatlari
STATUS_TEXT = {
    "unpaid": "💳 To'lov kutilmoqda",
    "payment_check": "🧾 To'lov tekshirilmoqda",
    "new": "🆕 Yangi",
    "processing": "⏳ Jarayonda",
    "manual": "👨‍💼 Operator ko'rib chiqmoqda",
    "done": "✅ Navbat olindi",
    "rejected": "❌ Rad etildi",
    "cancelled": "🚫 Bekor qilindi",
}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


async def init_db() -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.executescript(SCHEMA)
        # Eski bazaga yangi ustunlarni qo'shish (migratsiya)
        cur = await db.execute("PRAGMA table_info(requests)")
        cols = {r[1] for r in await cur.fetchall()}
        for col, ddl in MIGRATIONS.items():
            if col not in cols:
                await db.execute(f"ALTER TABLE requests ADD COLUMN {ddl}")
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
                   driver_name, phone, date, status, price, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data["tg_id"], data["checkpoint"], data["direction"], data["vehicle_type"],
                data["plate"], data.get("trailer"), data["driver_name"], data["phone"],
                data["date"], data.get("status", "new"), data.get("price", 0), now, now,
            ),
        )
        await db.execute("UPDATE users SET phone=? WHERE tg_id=?", (data["phone"], data["tg_id"]))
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


async def mark_paid(req_id: int, method: str, ref: str) -> bool:
    """To'lovni qayd etadi. Faqat to'lanmagan ariza uchun ishlaydi (ikki marta tasdiqlanmasligi uchun)."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            """UPDATE requests SET paid=1, payment_method=?, payment_ref=?, status='new', updated_at=?
               WHERE id=? AND paid=0 AND status IN ('unpaid', 'payment_check')""",
            (method, ref, _now(), req_id),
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
