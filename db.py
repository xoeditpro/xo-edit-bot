"""One data layer, two backends: Postgres when DATABASE_URL is set, SQLite otherwise.

Render's free instance has no persistent disk, so SQLite there loses every row on
each deploy. That is tolerable for a menu preference and not tolerable for a user
report, so Postgres is the intended backend and the SQLite path is only a local
and emergency fallback. When it falls back the process logs a loud warning at
startup and the admin sees it.

SQL is written with $1, $2 placeholders (Postgres style) and translated to ? for
SQLite, so the ticket modules never branch on the backend.
"""
import asyncio
import logging
import os
import re
import sqlite3
import threading

log = logging.getLogger("craftmods.db")

_pool = None
_sqlite = None
_lock = threading.Lock()
_backend = "unset"


def backend():
    return _backend


def url():
    return (os.getenv("DATABASE_URL") or "").strip()


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS tickets (
        id BIGINT PRIMARY KEY,
        user_id BIGINT NOT NULL,
        username TEXT,
        full_name TEXT,
        kind TEXT NOT NULL,
        title TEXT NOT NULL,
        details TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        admin_reply TEXT,
        internal_note TEXT,
        blocked INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS ticket_messages (
        id BIGINT PRIMARY KEY,
        ticket_id BIGINT NOT NULL,
        author TEXT NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS ticket_attachments (
        id BIGINT PRIMARY KEY,
        ticket_id BIGINT NOT NULL,
        message_id BIGINT,
        kind TEXT NOT NULL,
        file_id TEXT NOT NULL,
        file_name TEXT,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS ticket_logs (
        id BIGINT PRIMARY KEY,
        ticket_id BIGINT NOT NULL,
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        detail TEXT,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS tickets_user ON tickets (user_id)",
    "CREATE INDEX IF NOT EXISTS tickets_status ON tickets (status)",
    "CREATE INDEX IF NOT EXISTS tm_ticket ON ticket_messages (ticket_id)",
    "CREATE INDEX IF NOT EXISTS ta_ticket ON ticket_attachments (ticket_id)",
    """CREATE TABLE IF NOT EXISTS user_prefs (
        chat_id BIGINT PRIMARY KEY,
        edition TEXT,
        version TEXT,
        lang TEXT,
        updated_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ar_text (
        k TEXT PRIMARY KEY,
        ar TEXT NOT NULL,
        ts TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ticket_blocks (
        user_id BIGINT PRIMARY KEY,
        reason TEXT,
        created_at TEXT NOT NULL,
        by_user TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS tl_ticket ON ticket_logs (ticket_id)",
    """CREATE TABLE IF NOT EXISTS users_memberships (
        user_id BIGINT PRIMARY KEY,
        membership_type TEXT NOT NULL,
        membership_status TEXT NOT NULL,
        purchase_date TEXT,
        membership_id TEXT,
        amount INTEGER,
        currency TEXT,
        updated_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS payment_orders (
        order_id TEXT PRIMARY KEY,
        user_id BIGINT NOT NULL,
        amount INTEGER,
        currency TEXT,
        payment_method TEXT,
        transaction_reference TEXT,
        payment_status TEXT NOT NULL,
        created_at TEXT,
        reviewed_by TEXT,
        reviewed_at TEXT,
        note TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS po_ref ON payment_orders (transaction_reference)",
    "CREATE INDEX IF NOT EXISTS po_status ON payment_orders (payment_status)",
    """CREATE TABLE IF NOT EXISTS membership_logs (
        id TEXT PRIMARY KEY,
        user_id BIGINT,
        action TEXT,
        admin_id TEXT,
        reason TEXT,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS user_favorites (
        chat_id BIGINT NOT NULL,
        kind TEXT NOT NULL,
        item_id TEXT NOT NULL,
        title TEXT,
        extra TEXT,
        created_at TEXT,
        PRIMARY KEY (chat_id, kind, item_id)
    )""",
]

_pg_schema = [s.replace("BIGINT PRIMARY KEY", "BIGSERIAL PRIMARY KEY") for s in SCHEMA]


def _to_qmark(sql):
    return re.sub(r"\$(\d+)", "?", sql)


async def connect():
    """Open the configured backend and make sure the schema exists."""
    global _pool, _sqlite, _backend
    dsn = url()
    if dsn:
        try:
            import asyncpg
            _pool = await asyncpg.create_pool(dsn, min_size=1, max_size=4, timeout=20)
            async with _pool.acquire() as con:
                for stmt in _pg_schema:
                    await con.execute(stmt)
            _backend = "postgres"
            log.info("[db] postgres ready")
            return _backend
        except Exception as e:
            log.error("[db] POSTGRES FAILED (%s) - falling back to SQLite, data WILL be lost on the next deploy", e)
            _pool = None
    _backend = "sqlite"
    path = os.path.join(os.environ.get("DATA_DIR", "/tmp/craftmods"), "tickets.db")
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def _open():
        con = sqlite3.connect(path, check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA journal_mode=WAL")
        for stmt in SCHEMA:
            con.execute(stmt)
        con.commit()
        return con

    _sqlite = await asyncio.to_thread(_open)
    log.warning("[db] SQLITE FALLBACK at %s - tickets are lost on every deploy; set DATABASE_URL", path)
    return _backend


async def close():
    global _pool, _sqlite
    if _pool:
        await _pool.close()
        _pool = None
    if _sqlite:
        await asyncio.to_thread(_sqlite.close)
        _sqlite = None


async def execute(sql, *args):
    if _pool:
        async with _pool.acquire() as con:
            return await con.execute(sql, *args)
    def _run():
        with _lock:
            cur = _sqlite.execute(_to_qmark(sql), args)
            _sqlite.commit()
            return cur.rowcount
    return await asyncio.to_thread(_run)


async def fetch(sql, *args):
    if _pool:
        async with _pool.acquire() as con:
            rows = await con.fetch(sql, *args)
            return [dict(r) for r in rows]
    def _run():
        with _lock:
            cur = _sqlite.execute(_to_qmark(sql), args)
            return [dict(r) for r in cur.fetchall()]
    return await asyncio.to_thread(_run)


async def fetchrow(sql, *args):
    rows = await fetch(sql, *args)
    return rows[0] if rows else None


async def next_id(table):
    """One id space per table that works on both backends."""
    row = await fetchrow(f"SELECT COALESCE(MAX(id), 1000) + 1 AS nid FROM {table}")
    return int(row["nid"]) if row else 1001
