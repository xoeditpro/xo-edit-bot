"""واجهة Premium للمستخدم: المقارنة، السعر، الدفع، الاستعادة، والملف الشخصي.

الدفع الأساسي Telegram Stars (فاتورة مرة واحدة). التحويل اليدوي موجود كمسار
تانٍي مقفول افتراضيًا، وبيحتاج نص تعليمات من الإعدادات عشان يظهر.
"""
import html
import logging
import uuid

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           LabeledPrice, Message)

import config
import i18n
import prefs
import premium
import premium_text as pt

log = logging.getLogger("craftmods.premiumui")
router = Router()
router.callback_query.middleware(premium.MembershipMiddleware())

PAYLOAD_PREFIX = "prem"


class ManualRef(StatesGroup):
    waiting = State()


def _kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _b(text, data, style=None):
    return InlineKeyboardButton(text=text, callback_data=data, style=style)


async def _ack(cq, *a, **kw):
    try:
        return await cq.answer(*a, **kw)
    except Exception:
        return None


async def _edit_or_send(cq, text, kb, tag):
    """عدّل الرسالة، ولو التعديل فشل ابعت شاشة جديدة عشان المستخدم يشوفها."""
    try:
        await cq.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
        return True
    except Exception as e:
        msg = str(e)
        if "message is not modified" in msg:
            return True
        log.info("[pm] %s edit failed: %s", tag, msg[:160])
        try:
            await cq.bot.send_message(cq.message.chat.id, text, reply_markup=kb,
                                      disable_web_page_preview=True)
            return True
        except Exception as e2:
            log.info("[pm] %s send failed %s", tag, type(e2).__name__)
            return False


def _manual_open():
    """التحويل اليدوي بيتفتح بس لو المفتاح مفتوح والتعليمات موجودة."""
    return bool(config.PREMIUM_MANUAL_ENABLED and config.PREMIUM_MANUAL_NOTE.strip())


def home_text(chat_id, member):
    if member and member.get("membership_status") == premium.ACTIVE \
            and member.get("membership_type") == premium.PREMIUM:
        head = pt.t(chat_id, "pm_active") + "\n" + pt.t(
            chat_id, "pm_active_since", date=premium._date(member.get("purchase_date")),
            mid=html.escape(str(member.get("membership_id") or "")))
    else:
        head = pt.t(chat_id, "pm_not_active")
    price = (pt.t(chat_id, "pm_price", stars=config.PREMIUM_PRICE_STARS)
             if config.PREMIUM_PRICE_STARS > 0 else pt.t(chat_id, "pm_price_unset"))
    return "\n\n".join([
        pt.t(chat_id, "pm_title"),
        head,
        pt.t(chat_id, "pm_intro"),
        pt.t(chat_id, "pm_compare", free_fav=premium.FREE_FAVORITES,
             prem_fav=config.PREMIUM_FAVORITES),
        price,
        pt.t(chat_id, "pm_free_note"),
        pt.t(chat_id, "pm_terms"),
    ])


def home_kb(chat_id, member):
    active = bool(member and member.get("membership_status") == premium.ACTIVE
                  and member.get("membership_type") == premium.PREMIUM)
    rows = []
    if not active:
        rows.append([_b(pt.t(chat_id, "pm_buy"), "pm:buy", style="success")])
        rows.append([_b(pt.t(chat_id, "pm_verify"), "pm:verify"),
                     _b(pt.t(chat_id, "pm_restore"), "pm:restore")])
        if _manual_open():
            rows.append([_b(pt.t(chat_id, "pm_manual"), "pm:manual")])
    rows.append([_b(pt.t(chat_id, "pm_profile"), "pm:profile"),
                 _b(pt.t(chat_id, "pm_fav"), "pm:fav")])
    rows.append([_b(pt.t(chat_id, "pm_back"), "menu")])
    return _kb(rows)


@router.callback_query(F.data == "pm:home")
async def home(cq: CallbackQuery, is_premium: bool = False, member=None):
    await _ack(cq)
    m = member if member is not None else await premium.member(cq.from_user.id)
    text = home_text(cq.message.chat.id, m)
    kb = home_kb(cq.message.chat.id, m)
    await _edit_or_send(cq, text, kb, "home")


def _buy_open(chat_id):
    """الشراء متاح لصاحب البوت فقط لحد ما البيع يتفتح للكل."""
    try:
        return bool(config.PREMIUM_SALES_ENABLED or int(chat_id) == int(config.ADMIN_ID))
    except Exception:
        return bool(config.PREMIUM_SALES_ENABLED)


@router.callback_query(F.data == "pm:buy")
async def buy(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    if await premium.is_premium(cq.from_user.id):
        await _ack(cq, pt.t(chat_id, "pm_already"), show_alert=True)
        return
    if config.PREMIUM_PRICE_STARS <= 0 or not _buy_open(chat_id):
        await _ack(cq, pt.t(chat_id, "pm_closed"), show_alert=True)
        return
    await _ack(cq)
    payload = f"{PAYLOAD_PREFIX}:lifetime:{uuid.uuid4().hex[:12]}"
    try:
        await cq.bot.send_invoice(
            chat_id=chat_id,
            title="CraftMods Premium — مدى الحياة",
            description="عضوية Premium دائمة: مفضلة أكبر، شارة، وأولوية في الاقتراحات. "
                        "دفعة واحدة، مفيش تجديد.",
            payload=payload,
            provider_token="",        # لازم فاضي مع Telegram Stars
            currency="XTR",
            prices=[LabeledPrice(label="Premium Lifetime", amount=config.PREMIUM_PRICE_STARS)],
        )
        log.info("[pm] invoice sent user=%s stars=%s", chat_id, config.PREMIUM_PRICE_STARS)
    except Exception as e:
        log.info("[pm] invoice failed %s: %s", type(e).__name__, str(e)[:120])
        try:
            await cq.message.answer(pt.t(chat_id, "pm_closed"))
        except Exception:
            pass


@router.callback_query(F.data == "pm:verify")
async def verify(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    if await premium.is_premium(cq.from_user.id):
        m = await premium.member(cq.from_user.id)
        await _ack(cq, pt.t(chat_id, "pm_restore_ok",
                            mid=str((m or {}).get("membership_id") or "")), show_alert=True)
        return
    pend = await premium.count_orders(premium.PENDING)
    await _ack(cq, "مفيش دفعة متأكدة لسه." if not pend else
               "طلبك تحت المراجعة، هتلاقي رد هنا.", show_alert=True)


@router.callback_query(F.data == "pm:restore")
async def restore(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    m = await premium.member(cq.from_user.id)
    if m and m.get("membership_status") == premium.ACTIVE \
            and m.get("membership_type") == premium.PREMIUM:
        await _ack(cq, pt.t(chat_id, "pm_restore_ok",
                            mid=str(m.get("membership_id") or "")), show_alert=True)
    else:
        await _ack(cq, pt.t(chat_id, "pm_restore_none"), show_alert=True)


@router.callback_query(F.data == "pm:profile")
async def profile(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    prem = await premium.is_premium(cq.from_user.id)
    favs = await premium.fav_count(chat_id)
    text = "\n".join([
        pt.t(chat_id, "pm_profile_title"),
        pt.t(chat_id, "pm_profile_body",
             kind=pt.t(chat_id, "pm_kind_premium" if prem else "pm_kind_free"),
             fav=favs, max=premium.fav_limit(prem),
             ed=prefs.edition(chat_id) or "-", uid=chat_id),
        "",
        pt.t(chat_id, "pm_terms"),
    ])
    await _ack(cq)
    rows = [[_b(pt.t(chat_id, "pm_fav"), "pm:fav")],
            [_b(pt.t(chat_id, "pm_menu"), "pm:home")],
            [_b(pt.t(chat_id, "pm_back"), "menu")]]
    await _edit_or_send(cq, text, _kb(rows), "profile")


@router.callback_query(F.data.startswith("pm:gate"))
async def gate(cq: CallbackQuery):
    """الشاشة اللي بتظهر للمستخدم المجاني لما يحاول يستخدم مميزة Premium."""
    chat_id = cq.message.chat.id
    why = pt.t(chat_id, "pm_gate_fav", free=premium.FREE_FAVORITES,
               prem=config.PREMIUM_FAVORITES)
    text = pt.t(chat_id, "pm_gate", why=why)
    await _ack(cq)
    rows = [[_b(pt.t(chat_id, "pm_gate_see"), "pm:home", style="primary")],
            [_b(pt.t(chat_id, "pm_gate_buy"), "pm:buy", style="success")],
            [_b(pt.t(chat_id, "pm_back"), "menu")]]
    await _edit_or_send(cq, text, _kb(rows), "gate")


# --------------------------------------------------------------- تحويل يدوي

@router.callback_query(F.data == "pm:manual")
async def manual(cq: CallbackQuery, state: FSMContext):
    chat_id = cq.message.chat.id
    if not _manual_open():
        await _ack(cq, pt.t(chat_id, "pm_manual_off"), show_alert=True)
        return
    await _ack(cq)
    text = "\n\n".join([pt.t(chat_id, "pm_manual"), config.PREMIUM_MANUAL_NOTE.strip(),
                        pt.t(chat_id, "pm_manual_note")])
    await state.set_state(ManualRef.waiting)
    rows = [[_b(pt.t(chat_id, "pm_back"), "pm:home")]]
    try:
        await cq.message.edit_text(text, reply_markup=_kb(rows))
    except Exception:
        await cq.message.answer(text, reply_markup=_kb(rows))


@router.message(ManualRef.waiting)
async def manual_ref(message: Message, state: FSMContext):
    chat_id = message.chat.id
    ref = (message.text or "").strip()
    if len(ref) < 4:
        await message.answer(pt.t(chat_id, "pm_ref_short"))
        return
    if await premium.order_by_ref(ref):
        await message.answer(pt.t(chat_id, "pm_dup_ref"))
        return
    oid = await premium.order_create(chat_id, ref, amount=config.PREMIUM_PRICE_STARS,
                                    currency="XTR", method="manual")
    await state.clear()
    if not oid:
        await message.answer(pt.t(chat_id, "pm_closed"))
        return
    await message.answer(pt.t(chat_id, "pm_order_made", oid=oid), reply_markup=_kb(
        [[_b(pt.t(chat_id, "pm_menu"), "pm:home")]]))
    try:
        await message.bot.send_message(
            config.ADMIN_ID,
            f"🏦 طلب اشتراك يدوي #{oid}\nالمستخدم: {chat_id}\nالمرجع: {html.escape(ref)}\n"
            f"راجعه من 👑 إدارة الاشتراكات",
            reply_markup=_kb([[_b("👑 إدارة الاشتراكات", "pma:panel")]]))
    except Exception as e:
        log.info("[pm] admin notify failed %s", type(e).__name__)


# ------------------------------------------------------------ الدفع بـ Stars

async def pre_checkout(pq):
    """تيليجرام بيدي 10 ثواني. بنرد على طول، ومفيش أي شغل هنا."""
    if not (pq.invoice_payload or "").startswith(PAYLOAD_PREFIX + ":"):
        await pq.answer(ok=False, error_message="الطلب ده مش من عندنا")
        return
    if await premium.is_premium(pq.from_user.id):
        await pq.answer(ok=False, error_message="عندك عضوية بالفعل")
        return
    if not _buy_open(pq.from_user.id):
        await pq.answer(ok=False, error_message="البيع لسه مقفول")
        return
    await pq.answer(ok=True)


async def _paid_failed(message, sp, why=""):
    """الفلوس وصلت والتفعيل فشل: تنبيه منفصل للأدمن برقم العملية، ورسالة للمستخدم.

    من غير البتاع ده، الدفعة بتتسجل والعميل بيفضل مجاني والأدمن ما يعرفش.
    """
    chat_id = message.chat.id
    charge = sp.telegram_payment_charge_id
    amount = sp.total_amount
    log.info("[pm] stars paid ACTIVATION FAILED user=%s stars=%s charge=%s why=%s",
             chat_id, amount, charge, why or "activate_returned_none")
    try:
        recorded = await premium.record_charge(chat_id, charge, amount, sp.currency)
        log.info("[pm] failed charge recorded=%s charge=%s", recorded, charge)
    except Exception as e:
        log.info("[pm] failed charge record error %s charge=%s", type(e).__name__, charge)
    try:
        await message.bot.send_message(
            config.ADMIN_ID,
            "⚠️ <b>دفعة Stars وصلت والتفعيل فشل</b>\n"
            f"المستخدم: <code>{chat_id}</code>\n"
            f"النجوم: {amount}\n"
            f"رقم العملية: <code>{html.escape(str(charge))}</code>\n"
            "افتح 👑 إدارة الاشتراكات وفعّل العضوية يدوي.",
            reply_markup=_kb([[_b("👑 إدارة الاشتراكات", "pma:panel")]]))
    except Exception as e:
        log.info("[pm] admin notify failed %s", type(e).__name__)
    try:
        await message.answer(pt.t(chat_id, "pm_paid_problem"))
    except Exception as e:
        log.info("[pm] user notice failed %s", type(e).__name__)


async def on_paid(message):
    """بيتنادى بعد نجاح الدفع فقط، ومش بيتفعل مرتين لنفس الدفعة."""
    sp = message.successful_payment
    try:
        await _on_paid(message, sp)
    except Exception as e:
        # أي عطل مش متوقع بعد ما الفلوس اتحصّلت لازم يوصل للأدمن مش يتوه في اللوج بس
        await _paid_failed(message, sp, why=type(e).__name__)


async def _on_paid(message, sp):
    chat_id = message.chat.id
    charge = sp.telegram_payment_charge_id
    if await premium.charge_seen(charge):
        await message.answer(pt.t(chat_id, "pm_paid_dup"))
        return
    amount = sp.total_amount
    row = await premium.activate(chat_id, method="stars", amount=amount,
                                currency=sp.currency)
    if not row:
        await _paid_failed(message, sp)
        return
    await premium.record_charge(chat_id, charge, amount, sp.currency)
    mid = row.get("membership_id") or "-"
    log.info("[pm] stars paid user=%s stars=%s charge=%s mid=%s",
             chat_id, amount, charge, mid)
    try:
        await message.bot.send_message(
            config.ADMIN_ID,
            f"💳 عضوية Premium جديدة\nالمستخدم: {chat_id}\nالنجوم: {amount}\n"
            f"رقم العملية: {charge}\nرقم العضوية: {mid}")
    except Exception as e:
        log.info("[pm] admin notify failed %s", type(e).__name__)
    await message.answer(pt.t(chat_id, "pm_paid_ok", mid=html.escape(mid)),
                         reply_markup=_kb([[_b(pt.t(chat_id, "pm_menu"), "pm:home")]]))


# ------------------------------------------------------------------ المفضلة

@router.callback_query(F.data.startswith("pf:"))
async def favorite_toggle(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    parts = cq.data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    kind = parts[2] if len(parts) > 2 else ""
    item_id = parts[3] if len(parts) > 3 else ""
    extra = parts[4] if len(parts) > 4 else ""
    if not kind or not item_id:
        await _ack(cq)
        return
    prem = await premium.is_premium(cq.from_user.id)
    limit = premium.fav_limit(prem)
    if action == "del":
        await premium.fav_del(chat_id, kind, item_id)
        await _ack(cq, pt.t(chat_id, "pm_fav_removed"))
        return
    if await premium.fav_has(chat_id, kind, item_id):
        await _ack(cq, pt.t(chat_id, "pm_fav_dup"))
        return
    n = await premium.fav_count(chat_id)
    if n >= limit:
        # الحد اتعدى: شاشة Premium، ومفيش إضافة
        await _ack(cq, pt.t(chat_id, "pm_fav_full", max=limit), show_alert=True)
        if not prem:
            try:
                await cq.bot.send_message(chat_id, pt.t(
                    chat_id, "pm_gate",
                    why=pt.t(chat_id, "pm_gate_fav", free=premium.FREE_FAVORITES,
                             prem=config.PREMIUM_FAVORITES)),
                    reply_markup=_kb([
                        [_b(pt.t(chat_id, "pm_gate_see"), "pm:home", style="primary")],
                        [_b(pt.t(chat_id, "pm_gate_buy"), "pm:buy", style="success")]]))
            except Exception:
                pass
        return
    title = await _title_for(kind, item_id)
    ok = await premium.fav_add(chat_id, kind, item_id, title, extra)
    if ok:
        await _ack(cq, pt.t(chat_id, "pm_fav_added", n=n + 1, max=limit))
    else:
        await _ack(cq)


async def _title_for(kind, item_id):
    """اسم العنصر وقت الإضافة، عشان قائمة المفضلة تتعرض من غير شبكة."""
    try:
        if kind == "b":
            import curseforge
            item = await curseforge.project(item_id)
            return (item or {}).get("name") or f"#{item_id}"
        import modrinth
        proj = await modrinth.project(item_id)
        return (proj or {}).get("title") or f"#{item_id}"
    except Exception:
        return f"#{item_id}"


def fav_open_data(row):
    """زرار فتح العنصر من المفضلة."""
    if row.get("kind") == "b":
        return f"bitem:{row.get('item_id')}"
    section = row.get("extra") or "mods"
    return f"item:{row.get('item_id')}:{section}:0"


@router.callback_query(F.data == "pm:fav")
async def fav_list(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    prem = await premium.is_premium(cq.from_user.id)
    limit = premium.fav_limit(prem)
    rows_db = await premium.fav_list(chat_id)
    await _ack(cq)
    if not rows_db:
        text = pt.t(chat_id, "pm_fav_title", n=0, max=limit) + "\n\n" + pt.t(chat_id, "pm_fav_empty")
    else:
        text = pt.t(chat_id, "pm_fav_title", n=len(rows_db), max=limit) + "\n\n"
        lines = []
        for i, r in enumerate(rows_db, 1):
            lines.append(f"{i}. {html.escape(str(r.get('title') or ''))}")
        text += "\n".join(lines)
    kb_rows = []
    for r in rows_db[:10]:
        kb_rows.append([_b(("⭐ " + str(r.get("title") or ""))[:40], fav_open_data(r))])
    if not prem:
        kb_rows.append([_b(pt.t(chat_id, "pm_gate_see"), "pm:gate", style="primary")])
    kb_rows.append([_b(pt.t(chat_id, "pm_back"), "pm:home")])
    await _edit_or_send(cq, text, _kb(kb_rows), "fav")
