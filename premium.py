"""عضوية Premium الدائمة: البيانات، الصلاحيات، والمفضلة.

كل حاجة هنا بتتحقق من قاعدة البيانات، مش من الأزرار. يعني لو حد بعت callback
قديم أو زوّر طلب، الشرط بيتراجع تاني قبل أي تنفيذ.
"""
import logging
import secrets
import time
from datetime import datetime

from aiogram import BaseMiddleware

import config
import db

log = logging.getLogger("craftmods.premium")

PREMIUM = "premium"
FREE = "free"
ACTIVE = "active"
REVOKED = "revoked"

# حالات طلب الدفع
PENDING = "pending"
APPROVED = "approved"
REJECTED = "rejected"


def _now():
    return int(time.time())


def _date(ts):
    try:
        return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d")
    except Exception:
        return "-"


def new_membership_id():
    return "CM-" + secrets.token_hex(4).upper()


def new_order_id():
    return "PO-" + secrets.token_hex(4).upper()


# ----------------------------------------------------------------- الصلاحيات

async def member(user_id):
    """صف العضوية، أو None لو مفيش."""
    try:
        return await db.fetchrow("SELECT * FROM users_memberships WHERE user_id = $1",
                                 int(user_id))
    except Exception as e:
        log.info("[pm] member read failed %s", type(e).__name__)
        return None


async def is_premium(user_id):
    row = await member(user_id)
    return bool(row and row.get("membership_type") == PREMIUM
                and row.get("membership_status") == ACTIVE)


def is_admin(user_id):
    try:
        return int(user_id) == int(config.ADMIN_ID)
    except Exception:
        return False


async def log_change(user_id, action, admin_id=None, reason=None):
    try:
        await db.execute(
            "INSERT INTO membership_logs (id, user_id, action, admin_id, reason, created_at) "
            "VALUES ($1, $2, $3, $4, $5, $6)",
            "ML-" + secrets.token_hex(5).upper(), int(user_id), str(action),
            str(admin_id or ""), str(reason or "")[:400], str(_now()))
    except Exception as e:
        log.info("[pm] log failed %s", type(e).__name__)


async def activate(user_id, method="stars", amount=0, currency="XTR", admin_id=None, reason=None):
    """تفعيل دائم. لو العضوية موجودة بتتحدّث، ومفيش تكرار للتفعيل."""
    user_id = int(user_id)
    row = await member(user_id)
    mid = (row or {}).get("membership_id") or new_membership_id()
    purchased = (row or {}).get("purchase_date") or str(_now())
    try:
        await db.execute(
            "INSERT INTO users_memberships (user_id, membership_type, membership_status, "
            "purchase_date, membership_id, amount, currency, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8) "
            "ON CONFLICT (user_id) DO UPDATE SET membership_type = excluded.membership_type, "
            "membership_status = excluded.membership_status, purchase_date = excluded.purchase_date, "
            "membership_id = excluded.membership_id, amount = excluded.amount, "
            "currency = excluded.currency, updated_at = excluded.updated_at",
            user_id, PREMIUM, ACTIVE, purchased, mid, int(amount or 0), currency, str(_now()))
    except Exception as e:
        log.info("[pm] activate failed %s", type(e).__name__)
        return None
    await log_change(user_id, f"activate:{method}", admin_id, reason)
    log.info("[pm] activated user=%s method=%s amount=%s mid=%s", user_id, method, amount, mid)
    return {"user_id": user_id, "membership_id": mid, "purchase_date": purchased,
            "membership_type": PREMIUM, "membership_status": ACTIVE}


async def revoke(user_id, admin_id, reason):
    user_id = int(user_id)
    try:
        await db.execute(
            "UPDATE users_memberships SET membership_status = $1, updated_at = $2 "
            "WHERE user_id = $3", REVOKED, str(_now()), user_id)
    except Exception as e:
        log.info("[pm] revoke failed %s", type(e).__name__)
        return False
    await log_change(user_id, "revoke", admin_id, reason)
    log.info("[pm] revoked user=%s by=%s reason=%s", user_id, admin_id, (reason or "")[:60])
    return True


# --------------------------------------------------------------- طلبات الدفع

async def order_by_ref(reference):
    try:
        return await db.fetchrow(
            "SELECT * FROM payment_orders WHERE transaction_reference = $1", str(reference))
    except Exception:
        return None


async def order_create(user_id, reference, amount=0, currency="EGP", method="manual"):
    oid = new_order_id()
    try:
        await db.execute(
            "INSERT INTO payment_orders (order_id, user_id, amount, currency, payment_method, "
            "transaction_reference, payment_status, created_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
            oid, int(user_id), int(amount or 0), currency, method, str(reference),
            PENDING, str(_now()))
    except Exception as e:
        log.info("[pm] order create failed %s", type(e).__name__)
        return None
    log.info("[pm] order %s user=%s ref=%s", oid, user_id, str(reference)[:40])
    return oid


async def order_get(oid):
    return await db.fetchrow("SELECT * FROM payment_orders WHERE order_id = $1", str(oid))


async def order_set(oid, status, admin_id=None, note=""):
    try:
        await db.execute(
            "UPDATE payment_orders SET payment_status = $1, reviewed_by = $2, "
            "reviewed_at = $3, note = $4 WHERE order_id = $5",
            status, str(admin_id or ""), str(_now()), str(note or "")[:400], str(oid))
        return True
    except Exception as e:
        log.info("[pm] order set failed %s", type(e).__name__)
        return False


async def orders(status=PENDING, limit=6, offset=0):
    return await db.fetch(
        "SELECT * FROM payment_orders WHERE payment_status = $1 "
        "ORDER BY created_at DESC LIMIT $2 OFFSET $3", status, int(limit), int(offset))


async def count_orders(status=PENDING):
    row = await db.fetchrow(
        "SELECT COUNT(*) AS n FROM payment_orders WHERE payment_status = $1", status)
    return int((row or {}).get("n") or 0)


async def charge_seen(charge):
    """هل الدفعة دي اتفعلت قبل كده؟ منع التفعيل مرتين لنفس الدفع."""
    if not charge:
        return False
    row = await db.fetchrow(
        "SELECT order_id FROM payment_orders WHERE transaction_reference = $1", str(charge))
    return bool(row)


async def record_charge(user_id, charge, amount, currency="XTR"):
    """تسجيل دفعة Stars كمقبولة، عشان ما تتفعلش مرتين."""
    try:
        await db.execute(
            "INSERT INTO payment_orders (order_id, user_id, amount, currency, payment_method, "
            "transaction_reference, payment_status, created_at, reviewed_by, reviewed_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)",
            new_order_id(), int(user_id), int(amount or 0), currency, "stars",
            str(charge), APPROVED, str(_now()), "stars", str(_now()))
        return True
    except Exception as e:
        log.info("[pm] record charge failed %s", type(e).__name__)
        return False


# ------------------------------------------------------------- لوحة الإدارة

async def subscribers(limit=6, offset=0):
    return await db.fetch(
        "SELECT * FROM users_memberships WHERE membership_type = $1 AND membership_status = $2 "
        "ORDER BY purchase_date DESC LIMIT $3 OFFSET $4", PREMIUM, ACTIVE, int(limit), int(offset))


async def count_subscribers():
    row = await db.fetchrow(
        "SELECT COUNT(*) AS n FROM users_memberships WHERE membership_type = $1 "
        "AND membership_status = $2", PREMIUM, ACTIVE)
    return int((row or {}).get("n") or 0)


async def sales_total():
    row = await db.fetchrow(
        "SELECT COALESCE(SUM(amount), 0) AS stars, COUNT(*) AS n FROM payment_orders "
        "WHERE payment_status = $1 AND payment_method = $2", APPROVED, "stars")
    return int((row or {}).get("stars") or 0), int((row or {}).get("n") or 0)


async def all_orders(limit=200):
    return await db.fetch(
        "SELECT * FROM payment_orders ORDER BY created_at DESC LIMIT $1", int(limit))


async def all_logs(limit=200):
    return await db.fetch(
        "SELECT * FROM membership_logs ORDER BY created_at DESC LIMIT $1", int(limit))


# ------------------------------------------------------------------ المفضلة

FREE_FAVORITES = 5


def fav_limit(premium):
    return config.PREMIUM_FAVORITES if premium else FREE_FAVORITES


async def fav_count(chat_id):
    row = await db.fetchrow("SELECT COUNT(*) AS n FROM user_favorites WHERE chat_id = $1",
                            int(chat_id))
    return int((row or {}).get("n") or 0)


async def fav_list(chat_id, limit=50):
    return await db.fetch(
        "SELECT * FROM user_favorites WHERE chat_id = $1 ORDER BY created_at DESC LIMIT $2",
        int(chat_id), int(limit))


async def fav_has(chat_id, kind, item_id):
    row = await db.fetchrow(
        "SELECT 1 AS x FROM user_favorites WHERE chat_id = $1 AND kind = $2 AND item_id = $3",
        int(chat_id), str(kind), str(item_id))
    return bool(row)


async def fav_add(chat_id, kind, item_id, title, extra=""):
    try:
        await db.execute(
            "INSERT INTO user_favorites (chat_id, kind, item_id, title, extra, created_at) "
            "VALUES ($1, $2, $3, $4, $5, $6)",
            int(chat_id), str(kind), str(item_id), str(title)[:200], str(extra or ""), str(_now()))
        return True
    except Exception as e:
        log.info("[pm] fav add failed %s", type(e).__name__)
        return False


async def fav_del(chat_id, kind, item_id):
    try:
        await db.execute(
            "DELETE FROM user_favorites WHERE chat_id = $1 AND kind = $2 AND item_id = $3",
            int(chat_id), str(kind), str(item_id))
        return True
    except Exception as e:
        log.info("[pm] fav del failed %s", type(e).__name__)
        return False


# --------------------------------------------------------------- Middleware

class MembershipMiddleware(BaseMiddleware):
    """بيقرأ حالة العضوية مرة واحدة قبل أي handler في راوتر Premium.

    كل مميزة Premium بتتحقق هنا وفي الـ handler كمان، عشان إخفاء الأزرار لوحده
    مش حماية.
    """

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        uid = getattr(user, "id", None)
        if uid:
            data["is_premium"] = await is_premium(uid)
            data["member"] = await member(uid)
        else:
            data["is_premium"] = False
            data["member"] = None
        return await handler(event, data)
