"""Ticket data layer and the owner-only durability probe.

This is the storage half of the report system: real rows in the four tables from
db.py. The Telegram flows (FSM, admin panel) sit on top of these functions, so
the durability proof below exercises exactly the code the product will use.
"""
import datetime as dt
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

import config
import db

log = logging.getLogger("craftmods.tickets")
router = Router()

STATUS = {
    "new": "🟡 قيد المراجعة",
    "review": "🟡 قيد المراجعة",
    "working": "🔵 جاري العمل عليها",
    "solved": "🟢 تم الحل",
    "rejected": "🔴 مرفوض",
}


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


async def create(user_id, kind, title, details, username="", full_name=""):
    tid = await db.next_id("tickets")
    now = _now()
    await db.execute(
        "INSERT INTO tickets (id,user_id,username,full_name,kind,title,details,status,created_at,updated_at)"
        " VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)",
        tid, user_id, username or "", full_name or "", kind, title, details, "new", now, now)
    await log_action(tid, f"user:{user_id}", "created", kind)
    log.info("[ticket] created #%s kind=%s user=%s", tid, kind, user_id)
    return tid


async def add_message(ticket_id, author, body):
    mid = await db.next_id("ticket_messages")
    await db.execute(
        "INSERT INTO ticket_messages (id,ticket_id,author,body,created_at) VALUES ($1,$2,$3,$4,$5)",
        mid, ticket_id, author, body, _now())
    await db.execute("UPDATE tickets SET updated_at=$1 WHERE id=$2", _now(), ticket_id)
    return mid


async def add_attachment(ticket_id, kind, file_id, file_name="", message_id=None):
    aid = await db.next_id("ticket_attachments")
    await db.execute(
        "INSERT INTO ticket_attachments (id,ticket_id,message_id,kind,file_id,file_name,created_at)"
        " VALUES ($1,$2,$3,$4,$5,$6,$7)",
        aid, ticket_id, message_id, kind, file_id, file_name or "", _now())
    return aid


async def log_action(ticket_id, actor, action, detail=""):
    lid = await db.next_id("ticket_logs")
    await db.execute(
        "INSERT INTO ticket_logs (id,ticket_id,actor,action,detail,created_at) VALUES ($1,$2,$3,$4,$5,$6)",
        lid, ticket_id, actor, action, detail or "", _now())
    return lid


async def get(ticket_id):
    return await db.fetchrow("SELECT * FROM tickets WHERE id=$1", int(ticket_id))


async def by_user(user_id, limit=10):
    return await db.fetch("SELECT * FROM tickets WHERE user_id=$1 ORDER BY id DESC LIMIT $2",
                          int(user_id), limit)


async def messages(ticket_id):
    return await db.fetch("SELECT * FROM ticket_messages WHERE ticket_id=$1 ORDER BY id", int(ticket_id))


async def set_status(ticket_id, status, actor):
    await db.execute("UPDATE tickets SET status=$1, updated_at=$2 WHERE id=$3",
                     status, _now(), int(ticket_id))
    await log_action(ticket_id, actor, "status", status)
    log.info("[ticket] #%s status=%s by=%s", ticket_id, status, actor)


async def counts():
    rows = await db.fetch("SELECT status, COUNT(*) AS c FROM tickets GROUP BY status")
    return {r["status"]: int(r["c"]) for r in rows}


@router.message(Command("dbprobe"))
async def dbprobe(message: Message):
    """Owner only: write a real ticket row so durability can be proven across a deploy."""
    if message.from_user.id != config.ADMIN_ID:
        await message.answer(i18n_admin())
        return
    tid = await create(message.from_user.id, "probe", "durability probe",
                       "كتبه البوت للتأكد أن البلاغات بتتحفظ بعد النشر", "probe", "probe")
    c = await counts()
    log.info("[db] probe wrote #%s backend=%s counts=%s", tid, db.backend(), c)
    await message.answer(f"probe #{tid} backend={db.backend()} counts={c}")


@router.message(Command("dbcheck"))
async def dbcheck(message: Message):
    """Owner only: read the probe rows back, from whatever store is live now."""
    if message.from_user.id != config.ADMIN_ID:
        await message.answer(i18n_admin())
        return
    rows = await db.fetch("SELECT id,kind,title,created_at FROM tickets ORDER BY id DESC LIMIT 5")
    c = await counts()
    log.info("[db] check backend=%s rows=%s counts=%s", db.backend(), len(rows), c)
    body = "\n".join(f"#{r['id']} {r['kind']} {r['title'][:40]} {r['created_at']}" for r in rows) or "empty"
    await message.answer(f"backend={db.backend()}\n{body}\ncounts={c}")


def i18n_admin():
    return "الأمر ده للإدارة بس."
