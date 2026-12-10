"""Tickets: the data layer behind the report system.

Four tables from db.py plus a block list. Both Telegram sides go through these
functions (ticket_flow.py for users, ticket_admin.py for the admin panel), so a
ticket is written, read and counted in exactly one place.
"""
import datetime as dt
import logging

import db

log = logging.getLogger("craftmods.tickets")

STATUS = {
    "new": "🟡 قيد المراجعة",
    "review": "🟡 قيد المراجعة",
    "working": "🔵 جاري العمل عليها",
    "solved": "🟢 تم الحل",
    "rejected": "🔴 مرفوض",
}
STATUS_ORDER = ["new", "review", "working", "solved", "rejected"]

# The admin sees "new" as its own bucket; the user sees the four statuses the
# spec names, where a brand new ticket already reads as "under review".
ADMIN_STATUS = {
    "new": "🆕 جديد",
    "review": "🟡 قيد المراجعة",
    "working": "🔵 جاري العمل عليها",
    "solved": "🟢 تم الحل",
    "rejected": "🔴 مرفوض",
}
CLOSED = ("solved", "rejected")

KIND_KEY = {
    "bug": "tk_kind_bug",
    "link": "tk_kind_link",
    "mod": "tk_kind_mod",
    "harmful": "tk_kind_harmful",
    "feature": "tk_kind_feature",
    "question": "tk_kind_question",
    "note": "tk_kind_note",
}
KIND_ORDER = ["bug", "link", "mod", "harmful", "feature", "question", "note"]
KIND_EMOJI = {
    "bug": "🐛", "link": "📥", "mod": "🧩", "harmful": "⚠️",
    "feature": "💡", "question": "❓", "note": "✉️",
}


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ago(minutes):
    return (dt.datetime.now(dt.timezone.utc)
            - dt.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_date(iso):
    """A stored UTC stamp as a short local date for the admin and the user."""
    if not iso:
        return "-"
    try:
        raw = dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except Exception:
        return iso
    try:
        from zoneinfo import ZoneInfo
        raw = raw.astimezone(ZoneInfo("Africa/Cairo"))
    except Exception:
        raw = raw.astimezone(dt.timezone(dt.timedelta(hours=2)))
    return raw.strftime("%d/%m %H:%M")


async def create(user_id, kind, title, details, username="", full_name="", media=None):
    """Write the ticket row and its attachments. Returns the ticket number."""
    media = media or []
    last = None
    for _ in range(3):
        tid = await db.next_id("tickets")
        ts = now_iso()
        try:
            await db.execute(
                "INSERT INTO tickets (id,user_id,username,full_name,kind,title,details,status,"
                "created_at,updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)",
                tid, int(user_id), username or "", full_name or "", kind, title, details,
                "new", ts, ts)
        except Exception as e:
            last = e
            log.warning("[ticket] insert retry after %s", type(e).__name__)
            continue
        for item in media:
            await add_attachment(tid, item.get("media", "document"),
                                 item.get("file_id", ""), item.get("name", ""))
        await log_action(tid, "user:%s" % user_id, "created", kind)
        log.info("[ticket] created #%s kind=%s user=%s media=%d",
                 tid, kind, user_id, len(media))
        return tid
    raise last


async def add_message(ticket_id, author, body):
    mid = await db.next_id("ticket_messages")
    await db.execute(
        "INSERT INTO ticket_messages (id,ticket_id,author,body,created_at) VALUES ($1,$2,$3,$4,$5)",
        mid, int(ticket_id), author, body, now_iso())
    await db.execute("UPDATE tickets SET updated_at=$1 WHERE id=$2", now_iso(), int(ticket_id))
    return mid


async def add_attachment(ticket_id, media, file_id, file_name=""):
    aid = await db.next_id("ticket_attachments")
    await db.execute(
        "INSERT INTO ticket_attachments (id,ticket_id,message_id,kind,file_id,file_name,created_at)"
        " VALUES ($1,$2,$3,$4,$5,$6,$7)",
        aid, int(ticket_id), None, media, file_id, file_name or "", now_iso())
    return aid


async def log_action(ticket_id, actor, action, detail=""):
    lid = await db.next_id("ticket_logs")
    await db.execute(
        "INSERT INTO ticket_logs (id,ticket_id,actor,action,detail,created_at) VALUES ($1,$2,$3,$4,$5,$6)",
        lid, int(ticket_id), actor, action, detail or "", now_iso())
    return lid


async def get(ticket_id):
    return await db.fetchrow("SELECT * FROM tickets WHERE id=$1", int(ticket_id))


async def by_user(user_id, limit=10):
    return await db.fetch(
        "SELECT * FROM tickets WHERE user_id=$1 ORDER BY id DESC LIMIT $2",
        int(user_id), limit)


async def messages(ticket_id):
    return await db.fetch(
        "SELECT * FROM ticket_messages WHERE ticket_id=$1 ORDER BY id", int(ticket_id))


async def attachments(ticket_id):
    return await db.fetch(
        "SELECT * FROM ticket_attachments WHERE ticket_id=$1 ORDER BY id", int(ticket_id))


async def set_status(ticket_id, status, actor):
    await db.execute("UPDATE tickets SET status=$1, updated_at=$2 WHERE id=$3",
                     status, now_iso(), int(ticket_id))
    await log_action(ticket_id, actor, "status", status)
    log.info("[ticket] #%s status=%s by=%s", ticket_id, status, actor)


async def set_admin_reply(ticket_id, body):
    await db.execute("UPDATE tickets SET admin_reply=$1, updated_at=$2 WHERE id=$3",
                     body, now_iso(), int(ticket_id))


async def set_note(ticket_id, body, actor="admin"):
    await db.execute("UPDATE tickets SET internal_note=$1, updated_at=$2 WHERE id=$3",
                     body, now_iso(), int(ticket_id))
    await log_action(ticket_id, actor, "note", body[:80])


async def counts():
    rows = await db.fetch("SELECT status, COUNT(*) AS c FROM tickets GROUP BY status")
    return {r["status"]: int(r["c"]) for r in rows}


async def browse(status=None, kind=None, user_id=None, order="desc", page=0, per=10):
    """One page of tickets for the admin panel, plus the total for paging."""
    where, args = [], []
    if status:
        args.append(status)
        where.append("status=$%d" % len(args))
    if kind:
        args.append(kind)
        where.append("kind=$%d" % len(args))
    if user_id:
        args.append(int(user_id))
        where.append("user_id=$%d" % len(args))
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    total_row = await db.fetchrow("SELECT COUNT(*) AS c FROM tickets" + clause, *args)
    total = int(total_row["c"]) if total_row else 0
    direction = "DESC" if order == "desc" else "ASC"
    sql = ("SELECT * FROM tickets" + clause +
           " ORDER BY id " + direction +
           " LIMIT $%d OFFSET $%d" % (len(args) + 1, len(args) + 2))
    rows = await db.fetch(sql, *args, per, page * per)
    return rows, total


async def stats():
    by_status = await db.fetch("SELECT status, COUNT(*) AS c FROM tickets GROUP BY status")
    by_kind = await db.fetch("SELECT kind, COUNT(*) AS c FROM tickets GROUP BY kind")
    total_row = await db.fetchrow("SELECT COUNT(*) AS c FROM tickets")
    today_row = await db.fetchrow(
        "SELECT COUNT(*) AS c FROM tickets WHERE created_at >= $1",
        dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))
    blocked_row = await db.fetchrow("SELECT COUNT(*) AS c FROM ticket_blocks")
    return {
        "total": int(total_row["c"]) if total_row else 0,
        "today": int(today_row["c"]) if today_row else 0,
        "blocked": int(blocked_row["c"]) if blocked_row else 0,
        "status": {r["status"]: int(r["c"]) for r in by_status},
        "kind": {r["kind"]: int(r["c"]) for r in by_kind},
    }


async def recent_same(user_id, kind, details, minutes=10):
    """The ticket this user already sent with the same words, if it is fresh."""
    row = await db.fetchrow(
        "SELECT id FROM tickets WHERE user_id=$1 AND kind=$2 AND details=$3 AND created_at>=$4"
        " ORDER BY id DESC LIMIT 1",
        int(user_id), kind, details, _ago(minutes))
    return int(row["id"]) if row else None


async def count_since(user_id, minutes):
    row = await db.fetchrow(
        "SELECT COUNT(*) AS c FROM tickets WHERE user_id=$1 AND created_at>=$2",
        int(user_id), _ago(minutes))
    return int(row["c"]) if row else 0


async def last_created(user_id):
    row = await db.fetchrow(
        "SELECT created_at FROM tickets WHERE user_id=$1 ORDER BY id DESC LIMIT 1",
        int(user_id))
    return row["created_at"] if row else None


async def last_reply(ticket_id):
    row = await db.fetchrow(
        "SELECT body, created_at FROM ticket_messages WHERE ticket_id=$1 AND author='admin'"
        " ORDER BY id DESC LIMIT 1", int(ticket_id))
    return row


async def is_blocked(user_id):
    row = await db.fetchrow("SELECT user_id FROM ticket_blocks WHERE user_id=$1", int(user_id))
    return bool(row)


async def block(user_id, reason="", actor="admin"):
    stamp = now_iso()
    # Distinct placeholders: the SQLite path turns each $n into its own ?, so a
    # reused $2 would ask for an argument that was never passed.
    await db.execute(
        "INSERT INTO ticket_blocks (user_id,reason,created_at,by_user) VALUES ($1,$2,$3,$4)"
        " ON CONFLICT (user_id) DO UPDATE SET reason=$5, created_at=$6",
        int(user_id), reason or "", stamp, actor, reason or "", stamp)
    log.info("[ticket] blocked user=%s", user_id)


async def unblock(user_id):
    await db.execute("DELETE FROM ticket_blocks WHERE user_id=$1", int(user_id))
    log.info("[ticket] unblocked user=%s", user_id)


async def blocked():
    return await db.fetch("SELECT * FROM ticket_blocks ORDER BY created_at DESC LIMIT 50")
