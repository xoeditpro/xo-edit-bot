"""لوحة إدارة الاشتراكات: المشتركين، الطلبات، الموافقة، الرفض، التفعيل، السحب.

كل handler بيتأكد إن اللي بيكلمه هو الأدمن بنفسه، لأن أي callback ممكن يتبعت
تاني من أي حد شايف الرسالة.
"""
import html
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
import db
import premium
import premium_text as pt

log = logging.getLogger("craftmods.premiumadmin")
router = Router()

PAGE = 6


class AdminAsk(StatesGroup):
    activate = State()
    revoke = State()
    find = State()


def _kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _b(text, data, style=None):
    return InlineKeyboardButton(text=text, callback_data=data, style=style)


async def _ack(cq, *a, **kw):
    try:
        return await cq.answer(*a, **kw)
    except Exception:
        return None


def _deny():
    return "الأمر ده للأدمن بس."


def _when(ts):
    return premium._date(ts)


async def panel_text():
    subs = await premium.count_subscribers()
    pend = await premium.count_orders(premium.PENDING)
    stars, n = await premium.sales_total()
    return ("👑 <b>إدارة الاشتراكات</b>\n\n"
            f"أعضاء Premium: <b>{subs}</b>\n"
            f"طلبات تحت المراجعة: <b>{pend}</b>\n"
            f"مبيعات Stars: <b>{stars}</b> نجمة من {n} عملية\n\n"
            f"السعر الحالي: {config.PREMIUM_PRICE_STARS or 'غير محدد'} نجمة\n"
            f"التحويل اليدوي: {'مفتوح' if config.PREMIUM_MANUAL_ENABLED else 'مقفول'}")


def panel_kb():
    return _kb([
        [_b("📥 الطلبات تحت المراجعة", "pma:pend:0", style="primary")],
        [_b("👑 المشتركين", "pma:subs:0"), _b("🔍 بحث بـ ID", "pma:find")],
        [_b("✅ تفعيل يدوي", "pma:act", style="success"), _b("⛔ سحب العضوية", "pma:rev")],
        [_b("📤 تصدير تقرير", "pma:export"), _b("🧾 سجل العمليات", "pma:log:0")],
    ])


@router.callback_query(F.data == "pma:panel")
async def panel(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    await _ack(cq)
    text = await panel_text()
    try:
        await cq.message.edit_text(text, reply_markup=panel_kb())
    except Exception:
        try:
            await cq.message.answer(text, reply_markup=panel_kb())
        except Exception as e:
            log.info("[pma] panel send failed %s", type(e).__name__)


@router.callback_query(F.data.startswith("pma:pend:"))
async def pending(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    page = int(cq.data.split(":")[2] or 0)
    rows = await premium.orders(premium.PENDING, limit=PAGE, offset=page * PAGE)
    total = await premium.count_orders(premium.PENDING)
    await _ack(cq)
    if not rows:
        text = "📥 مفيش طلبات تحت المراجعة."
        kb = _kb([[_b("رجوع", "pma:panel")]])
    else:
        lines = [f"📥 <b>طلبات تحت المراجعة</b> ({total})", ""]
        for r in rows:
            lines.append(
                f"<b>#{html.escape(str(r.get('order_id')))}</b> · المستخدم "
                f"<code>{r.get('user_id')}</code>\n"
                f"المرجع: {html.escape(str(r.get('transaction_reference') or ''))}\n"
                f"التاريخ: {_when(r.get('created_at'))} · {r.get('payment_method')}\n")
        text = "\n".join(lines)
        kb_rows = []
        for r in rows:
            oid = str(r.get("order_id"))
            kb_rows.append([_b(f"✅ قبول {oid}", f"pma:ok:{oid}", style="success"),
                            _b(f"❌ رفض {oid}", f"pma:no:{oid}")])
        if page > 0:
            kb_rows.append([_b("السابق", f"pma:pend:{page - 1}")])
        if (page + 1) * PAGE < total:
            kb_rows.append([_b("التالي", f"pma:pend:{page + 1}")])
        kb_rows.append([_b("رجوع", "pma:panel")])
        kb = _kb(kb_rows)
    try:
        await cq.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    except Exception as e:
        log.info("[pma] pend edit failed %s", type(e).__name__)


@router.callback_query(F.data.startswith("pma:ok:"))
async def approve(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    oid = cq.data.split(":", 2)[2]
    order = await premium.order_get(oid)
    if not order:
        await _ack(cq, "الطلب مش موجود.", show_alert=True)
        return
    if order.get("payment_status") == premium.APPROVED:
        await _ack(cq, "الطلب ده مقبول بالفعل.", show_alert=True)
        return
    await premium.order_set(oid, premium.APPROVED, cq.from_user.id)
    row = await premium.activate(order.get("user_id"), method="manual",
                                 amount=order.get("amount") or 0,
                                 currency=order.get("currency") or "EGP",
                                 admin_id=cq.from_user.id, reason=f"order {oid}")
    mid = (row or {}).get("membership_id") or "-"
    await _ack(cq, f"تم التفعيل: {mid}")
    try:
        await cq.bot.send_message(
            int(order.get("user_id")),
            f"🎉 تم تفعيل Premium مدى الحياة!\nرقم العضوية: <code>{html.escape(mid)}</code>")
    except Exception as e:
        log.info("[pma] user notify failed %s", type(e).__name__)
    text = await panel_text()
    try:
        await cq.message.edit_text(text, reply_markup=panel_kb())
    except Exception:
        pass


@router.callback_query(F.data.startswith("pma:no:"))
async def reject(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    oid = cq.data.split(":", 2)[2]
    order = await premium.order_get(oid)
    if not order:
        await _ack(cq, "الطلب مش موجود.", show_alert=True)
        return
    await premium.order_set(oid, premium.REJECTED, cq.from_user.id)
    await premium.log_change(order.get("user_id"), f"reject_order:{oid}", cq.from_user.id)
    await _ack(cq, "تم الرفض.")
    try:
        await cq.bot.send_message(int(order.get("user_id")),
                                  f"❌ طلب الاشتراك #{oid} اترفض. لو في مشكلة كلم الدعم "
                                  "من /paysupport.")
    except Exception as e:
        log.info("[pma] user notify failed %s", type(e).__name__)
    text = await panel_text()
    try:
        await cq.message.edit_text(text, reply_markup=panel_kb())
    except Exception:
        pass


@router.callback_query(F.data.startswith("pma:subs:"))
async def subs(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    page = int(cq.data.split(":")[2] or 0)
    rows = await premium.subscribers(limit=PAGE, offset=page * PAGE)
    total = await premium.count_subscribers()
    await _ack(cq)
    if not rows:
        text, kb = "👑 مفيش مشتركين لسه.", _kb([[_b("رجوع", "pma:panel")]])
    else:
        lines = [f"👑 <b>المشتركين</b> ({total})", ""]
        for r in rows:
            lines.append(f"<code>{r.get('user_id')}</code> · {r.get('membership_id')} · "
                         f"من {_when(r.get('purchase_date'))}")
        text = "\n".join(lines)
        kb_rows = []
        if page > 0:
            kb_rows.append([_b("السابق", f"pma:subs:{page - 1}")])
        if (page + 1) * PAGE < total:
            kb_rows.append([_b("التالي", f"pma:subs:{page + 1}")])
        kb_rows.append([_b("رجوع", "pma:panel")])
        kb = _kb(kb_rows)
    try:
        await cq.message.edit_text(text, reply_markup=kb)
    except Exception as e:
        log.info("[pma] subs edit failed %s", type(e).__name__)


@router.callback_query(F.data.startswith("pma:log:"))
async def logs(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    rows = await premium.all_logs(limit=15)
    await _ack(cq)
    if not rows:
        text = "🧾 مفيش عمليات مسجلة."
    else:
        lines = ["🧾 <b>آخر عمليات العضوية</b>", ""]
        for r in rows:
            lines.append(f"{_when(r.get('created_at'))} · <code>{r.get('user_id')}</code> · "
                         f"{html.escape(str(r.get('action')))}"
                         + (f" · {html.escape(str(r.get('reason')))}" if r.get("reason") else ""))
        text = "\n".join(lines)
    try:
        await cq.message.edit_text(text, reply_markup=_kb([[_b("رجوع", "pma:panel")]]))
    except Exception as e:
        log.info("[pma] log edit failed %s", type(e).__name__)


@router.callback_query(F.data == "pma:act")
async def ask_activate(cq: CallbackQuery, state: FSMContext):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    await _ack(cq)
    await state.set_state(AdminAsk.activate)
    await cq.message.answer("ابعت Telegram ID اللي عايز تفعّله.")


@router.callback_query(F.data == "pma:rev")
async def ask_revoke(cq: CallbackQuery, state: FSMContext):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    await _ack(cq)
    await state.set_state(AdminAsk.revoke)
    await cq.message.answer("ابعت Telegram ID والسبب، بالشكل: <code>ID السبب</code>")


@router.callback_query(F.data == "pma:find")
async def ask_find(cq: CallbackQuery, state: FSMContext):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    await _ack(cq)
    await state.set_state(AdminAsk.find)
    await cq.message.answer("ابعت Telegram ID للبحث.")


@router.message(AdminAsk.activate)
async def do_activate(message: Message, state: FSMContext):
    if not premium.is_admin(message.from_user.id):
        await message.answer(_deny())
        return
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("لازم رقم Telegram ID.")
        return
    row = await premium.activate(int(raw), method="admin",
                                 admin_id=message.from_user.id, reason="manual by admin")
    await state.clear()
    if not row:
        await message.answer("التفعيل فشل، شوف اللوج.")
        return
    await message.answer(f"✅ اتفعّل: <code>{row['membership_id']}</code> للمستخدم {raw}")
    try:
        await message.bot.send_message(int(raw),
                                       "🎉 تم تفعيل Premium مدى الحياة على حسابك من الإدارة.")
    except Exception as e:
        log.info("[pma] notify failed %s", type(e).__name__)


@router.message(AdminAsk.revoke)
async def do_revoke(message: Message, state: FSMContext):
    if not premium.is_admin(message.from_user.id):
        await message.answer(_deny())
        return
    parts = (message.text or "").split(maxsplit=1)
    if not parts or not parts[0].isdigit():
        await message.answer("ابعت: <code>ID السبب</code>")
        return
    reason = parts[1] if len(parts) > 1 else ""
    if len(reason) < 4:
        await message.answer("لازم سبب واضح (4 حروف على الأقل).")
        return
    ok = await premium.revoke(int(parts[0]), message.from_user.id, reason)
    await state.clear()
    await message.answer("⛔ اتسحبت العضوية." if ok else "فشل السحب.")
    if ok:
        try:
            await message.bot.send_message(int(parts[0]),
                                           "⛔ عضويتك اتسحبت. للاستفسار: /paysupport")
        except Exception:
            pass


@router.message(AdminAsk.find)
async def do_find(message: Message, state: FSMContext):
    if not premium.is_admin(message.from_user.id):
        await message.answer(_deny())
        return
    raw = (message.text or "").strip()
    await state.clear()
    if not raw.isdigit():
        await message.answer("لازم رقم Telegram ID.")
        return
    m = await premium.member(int(raw))
    if not m:
        await message.answer(f"مفيش عضوية للمستخدم {raw}.")
        return
    favs = await premium.fav_count(int(raw))
    await message.answer(
        f"👤 <code>{raw}</code>\nالنوع: {m.get('membership_type')}\n"
        f"الحالة: {m.get('membership_status')}\nرقم العضوية: {m.get('membership_id')}\n"
        f"تاريخ الشراء: {_when(m.get('purchase_date'))}\nالمفضلة: {favs}")


@router.callback_query(F.data == "pma:export")
async def export(cq: CallbackQuery):
    if not premium.is_admin(cq.from_user.id):
        await _ack(cq, _deny(), show_alert=True)
        return
    await _ack(cq)
    subs_rows = await premium.subscribers(limit=1000, offset=0)
    orders_rows = await premium.all_orders(limit=1000)
    lines = ["kind,id,user_id,status,amount,currency,reference,date"]
    for r in subs_rows:
        lines.append(f"member,{r.get('membership_id')},{r.get('user_id')},"
                     f"{r.get('membership_status')},,," + f",{_when(r.get('purchase_date'))}")
    for r in orders_rows:
        lines.append(f"order,{r.get('order_id')},{r.get('user_id')},{r.get('payment_status')},"
                     f"{r.get('amount')},{r.get('currency')},"
                     f"{(r.get('transaction_reference') or '')},{_when(r.get('created_at'))}")
    data = ("\n".join(lines) + "\n").encode("utf-8")
    try:
        await cq.message.answer_document(
            BufferedInputFile(data, filename="premium-report.csv"),
            caption=f"📤 تقرير الاشتراكات: {len(subs_rows)} مشترك · {len(orders_rows)} عملية")
    except Exception as e:
        log.info("[pma] export failed %s", type(e).__name__)


@router.message(Command("premrefund"))
async def premrefund(message: Message):
    """استرجاع دفعة Stars لعضوية، وبيتسحب معاها العضوية.

    الاستخدام: /premrefund <charge_id> [user_id]
    الـ user_id اختياري لو الدفعة مسجلة في payment_orders.
    """
    if not premium.is_admin(message.from_user.id):
        await message.answer(_deny())
        return
    parts = (message.text or "").split()
    if len(parts) < 2:
        await message.answer("الاستخدام: /premrefund &lt;charge_id&gt; [user_id]")
        return
    charge = parts[1].strip()
    try:
        order = await db.fetchrow(
            "SELECT * FROM payment_orders WHERE transaction_reference = $1", charge)
    except Exception:
        order = None
    raw_uid = parts[2].strip() if len(parts) > 2 else str((order or {}).get("user_id") or "")
    if not raw_uid.isdigit():
        await message.answer("مش لاقي المستخدم بتاع الدفعة دي، ابعت الأمر ومعاه الـ user_id.")
        return
    user_id = int(raw_uid)
    try:
        ok = await message.bot.refund_star_payment(
            user_id=user_id, telegram_payment_charge_id=charge)
    except Exception as e:
        log.info("[pma] refund failed %s: %s", type(e).__name__, str(e)[:120])
        await message.answer(f"❌ الاسترجاع فشل: {type(e).__name__}: {str(e)[:140]}")
        return
    if not ok:
        await message.answer("تيليجرام رفض الاسترجاع، الدفعة غالبًا مش مؤهلة.")
        return
    if order and order.get("order_id"):
        await premium.order_set(order["order_id"], "refunded", message.from_user.id,
                                note=f"refund {charge}")
    await premium.revoke(user_id, message.from_user.id, f"refund {charge}")
    log.info("[pma] refunded charge=%s user=%s", charge, user_id)
    await message.answer(f"✅ اترجعت الدفعة {charge} للمستخدم {user_id}\n"
                         "واتسحبت العضوية واتسجلت العملية.")
    try:
        await message.bot.send_message(
            user_id, "تم استرجاع الدفعة بتاعتك، والعضوية اتقفلت.\n"
                     "لو حصل خطأ كلم الدعم من /paysupport.")
    except Exception as e:
        log.info("[pma] refund notify failed %s", type(e).__name__)
