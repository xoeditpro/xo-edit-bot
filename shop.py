"""Telegram Stars: the only way to sell a digital product inside a bot.

Flow: /server -> pick version, loader, style -> a summary with a buy button
(hidden while SALES_ENABLED is off) -> sendInvoice in XTR with an empty
provider_token -> pre_checkout_query answered immediately -> the bundle is
built only after successful_payment, and the charge id is kept so a refund is
possible with refundStarPayment.
"""
import asyncio
import json
import logging
import os
import time
import uuid

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           LabeledPrice, Message, PreCheckoutQuery)

import bot as engine
import config
import mcpack
import server_pack
import i18n
import premium_ui

router = Router()
log = logging.getLogger("craftmods.shop")

PAYLOAD_PREFIX = "srv"
DONATE_PREFIX = "don"
# Telegram has no tips on XTR invoices, so each amount is its own invoice.
DONATE_AMOUNTS = (1, 10, 50, 100, 1000)
ORDERS_PATH = os.path.join(config.DATA_DIR, "orders.json")

TERMS = (
    "<b>الشروط والأحكام</b>\n\n"
    "• اللي بتبيعه الحاجة دي منتج رقمي: ملف سيرفر جاهز بيتبعتلك في الشات بعد الدفع فوراً.\n"
    "• الدفع بيتم بنجوم تيليجرام (Telegram Stars) عن طريق تيليجرام نفسه، وإحنا مش بنشوف كارتك ولا بياناتك.\n"
    "• المحتوى مبني من مودات Modrinth المجانية، وبيوصلك بملفاته الأصلية زي ما هي.\n"
    "• مفيش ضمان إن المودات هتشتغل مع أي إضافات تانية بره اللي في الباك.\n"
    "• لو الملف مش وصلك أو فيه مشكلة، كلّم الدعم من /paysupport وهنحل الموضوع.\n"
    "• الاسترجاع بيتم عن طريق تيليجرام بناءً على طلبك، وحسب سياسة النجوم بتاعتهم.\n"
    "• إحنا مش بنحتفظ بغير رقم العملية (charge id) عشان نقدر نساعدك في الاسترجاع.\n"
)

PAYSUPPORT = (
    "<b>الدعم</b>\n\n"
    "لو في أي مشكلة في الدفع أو في الملف:\n"
    "1) ابعتلنا رقم العملية اللي ظاهر في رسالة الدفع.\n"
    "2) اكتب وصف بسيط للمشكلة.\n\n"
    "الرد بيتم في أقرب وقت، وعادةً في نفس اليوم."
)


async def _ack(cq, *a, **kw):
    """Answer the tap, but never let a stale callback query stop the flow: an
    old button tap answers with "query is too old" and the invoice would never
    be sent."""
    try:
        await cq.answer(*a, **kw)
    except Exception as e:
        log.info("[tap] answer failed: %s", type(e).__name__)


def _kb(rows):
    """Rows are (text, callback_data) or (text, callback_data, style). Style is
    Telegram's own button colour: primary blue, success green, danger red."""
    out = []
    for row in rows:
        line = []
        for btn in row:
            text, cb = btn[0], btn[1]
            style = btn[2] if len(btn) > 2 else None
            line.append(InlineKeyboardButton(text=text, callback_data=cb, style=style))
        out.append(line)
    return InlineKeyboardMarkup(inline_keyboard=out)


def _order_note(order):
    """Local cache of every payment event. Render's disk is ephemeral, so this
    file is a convenience copy, never the only record: the owner gets the same
    line in Telegram and Telegram's own ledger keeps the charge id."""
    try:
        os.makedirs(os.path.dirname(ORDERS_PATH), exist_ok=True)
        with open(ORDERS_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(order, ensure_ascii=False) + "\n")
    except Exception as e:
        log.warning("could not append order: %s", e)


def _records():
    """Every recorded event, oldest first. Unreadable file means no records."""
    out = []
    try:
        with open(ORDERS_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except FileNotFoundError:
        pass
    except Exception as e:
        log.warning("could not read orders: %s", e)
    return out


def _state():
    """charge_id -> merged state, so delivery and refund status survive restarts
    as long as the cache does."""
    state = {}
    for r in _records():
        charge = r.get("charge_id")
        if not charge:
            continue
        cur = state.setdefault(charge, {})
        cur.update({k: v for k, v in r.items() if v not in (None, "")})
    return state


async def _tell_owner(bot, text):
    """Copy the record to the owner's chat: Telegram's servers keep it even when
    this instance's disk is wiped."""
    try:
        await bot.send_message(config.ADMIN_ID, text)
    except Exception as e:
        log.warning("could not copy record to owner: %s", e)


@router.message(Command("terms"))
async def terms(message: Message):
    await message.answer(TERMS)


@router.message(Command("paysupport"))
async def paysupport(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="💬 كلّم الدعم", url=f"tg://user?id={config.ADMIN_ID}")]])
    await message.answer(PAYSUPPORT, reply_markup=kb)


DONATE_TEXT = ("<b>ادعم البوت ❤️</b>\n\n"
               "البوت مجاني، والدعم هو اللي بيخليه شغال ومتطوّر.\n"
               "الدعم اختياري تمامًا، ومفيش مقابله منتج أو خدمة، ومش مرتبط بأي طلب.\n\n"
               "اختار المبلغ اللي يناسبك:")


DONATE_LOCKED = ("الدعم لسه مقفول مؤقتًا 🙏\n"
                 "بنختبر أول عملية دفع كاملة الأول، وبعدها هيتفتح للجميع.")


def _donate_open(chat_id):
    """Donations stay closed until one real payment is proven end to end; the
    owner's account is the only one allowed through, same as the buy button."""
    return config.SALES_ENABLED or int(chat_id) == config.ADMIN_ID


@router.callback_query(F.data == "donate")
async def donate(cq: CallbackQuery):
    await _ack(cq)
    if not _donate_open(cq.message.chat.id):
        log.info("[donate] blocked user=%s (no proven payment yet)", cq.message.chat.id)
        await cq.answer(DONATE_LOCKED, show_alert=True)
        return
    rows = [[(f"⭐ {a} نجمة", f"don:{a}")] for a in DONATE_AMOUNTS]
    rows.append([("🔙 رجوع", "menu")])
    await cq.message.edit_text(DONATE_TEXT, reply_markup=_kb(rows))


@router.callback_query(F.data.startswith("don:"))
async def donate_amount(cq: CallbackQuery):
    try:
        amount = int(cq.data.split(":")[1])
    except (IndexError, ValueError):
        await cq.answer("مبلغ غير معروف", show_alert=True)
        return
    if amount not in DONATE_AMOUNTS:
        await _ack(cq, "مبلغ غير معروف", show_alert=True)
        return
    if not _donate_open(cq.message.chat.id):
        log.info("[donate] blocked user=%s amount=%s", cq.message.chat.id, amount)
        await _ack(cq, DONATE_LOCKED, show_alert=True)
        return
    await _ack(cq)
    await cq.bot.send_invoice(
        chat_id=cq.message.chat.id,
        title="دعم CraftMods",
        description=f"دعم البوت بـ {amount} نجمة. الدعم اختياري ومفيش مقابله منتج.",
        payload=f"{DONATE_PREFIX}:{amount}:{uuid.uuid4().hex[:12]}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"دعم {amount} نجمة", amount=amount)],
    )


SERVER_HEAD = "سيرفر جاهز 🖥\nاختار نسخة ماينكرافت:"


def _version_rows():
    rows = [[(f"{v}", f"sv:{v}")] for v in engine.VERSIONS[:4]]
    rows.append([("✍️ نسخة تانية", "sv:other")])
    return rows


@router.message(Command("server"))
async def server_start(message: Message):
    await message.answer(SERVER_HEAD, reply_markup=_kb(_version_rows()))


@router.callback_query(F.data == "srv:start")
async def server_from_menu(cq: CallbackQuery):
    await cq.answer()
    await cq.message.edit_text(SERVER_HEAD, reply_markup=_kb(_version_rows()))


@router.callback_query(F.data.startswith("sv:"))
async def server_version(cq: CallbackQuery):
    version = cq.data[3:]
    if version == "other":
        await cq.answer("اختار نسخة من اللي فوق", show_alert=True)
        return
    rows = [[(label, f"sl:{version}:{key}")] for key, label in engine.LOADERS
            if key != "neoforge" or engine._ver_tuple(version) >= (1, 20, 1)]
    await cq.answer()
    await cq.message.edit_text(f"سيرفر جاهز لنسخة {version} 🖥\nاختار اللودر:",
                               reply_markup=_kb(rows))


@router.callback_query(F.data.startswith("sl:"))
async def server_loader(cq: CallbackQuery):
    _, version, loader = cq.data.split(":")
    rows, row = [], []
    for s in engine.STYLE_ORDER:
        row.append((f"{engine.STYLE_EMOJI[s]} {mcpack.STYLES[s]['ar']}", f"sk:{version}:{loader}:{s}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    await cq.answer()
    await cq.message.edit_text(f"سيرفر جاهز {version} · {mcpack.LOADER_LABEL.get(loader, loader)}\n"
                               "اختار نوع السيرفر:", reply_markup=_kb(rows))


@router.callback_query(F.data.startswith("sk:"))
async def server_style(cq: CallbackQuery):
    _, version, loader, style = cq.data.split(":")
    style_ar = mcpack.STYLES[style]["ar"]
    price = config.SERVER_PRICE_STARS
    text = (f"<b>سيرفر جاهز · {style_ar}</b>\n"
            f"ماينكرافت {version} · {mcpack.LOADER_LABEL.get(loader, loader)}\n\n"
            "الملف اللي بيوصلك:\n"
            "• مودات الباك كاملة بملفاتها\n"
            "• server.properties مضبوط\n"
            "• eula.txt و start.bat و start.sh\n"
            "• ملف نصي فيه اللودر والنسخة المطلوبة\n"
            "• دليل تشغيل عربي قصير\n")
    text += f"\nالسعر: {price} نجمة ⭐"
    rows = [[(f"⭐ اشتري بـ {price} نجمة", f"buy:{version}:{loader}:{style}", "success")],
            [("🔙 رجوع", "srv:back")]]
    await cq.answer()
    await cq.message.edit_text(text, reply_markup=_kb(rows))


@router.callback_query(F.data == "srv:back")
async def server_back(cq: CallbackQuery):
    await cq.answer()
    await cq.message.edit_text(SERVER_HEAD, reply_markup=_kb(_version_rows()))


@router.callback_query(F.data.startswith("buy:"))
async def buy(cq: CallbackQuery):
    # Sales stay off for everyone except the owner, who is the one testing the
    # real Stars payment end to end. Flip SALES_ENABLED to open it for all.
    if config.SERVER_PRICE_STARS <= 0 or not (
            config.SALES_ENABLED or cq.message.chat.id == config.ADMIN_ID):
        await cq.answer("البيع هيفتح خلال دقايق 🙏", show_alert=True)
        return
    _, version, loader, style = cq.data.split(":")
    style_ar = mcpack.STYLES[style]["ar"]
    payload = f"{PAYLOAD_PREFIX}:{version}:{loader}:{style}:{uuid.uuid4().hex[:12]}"
    await _ack(cq)
    await cq.bot.send_invoice(
        chat_id=cq.message.chat.id,
        title=f"سيرفر جاهز · {style_ar}",
        description=f"باك سيرفر ماينكرافت {version} على {mcpack.LOADER_LABEL.get(loader, loader)} "
                    "بملفاته جاهزة للتشغيل",
        payload=payload,
        provider_token="",          # required to be empty for Telegram Stars
        currency="XTR",
        prices=[LabeledPrice(label="سيرفر جاهز", amount=config.SERVER_PRICE_STARS)],
    )


@router.pre_checkout_query()
async def pre_checkout(pq: PreCheckoutQuery):
    """Telegram gives us 10 seconds. Answer at once; build nothing here."""
    # العضوية الدائمة لها مسارها، وبنمررها من هنا لأن الراوتر ده هو اللي شايف
    # كل pre_checkout_query.
    if (pq.invoice_payload or "").startswith("prem:"):
        await premium_ui.pre_checkout(pq)
        return
    if (pq.invoice_payload or "").startswith(DONATE_PREFIX + ":"):
        if not _donate_open(pq.from_user.id):
            log.info("[donate] blocked checkout user=%s", pq.from_user.id)
            await pq.answer(ok=False, error_message="الدعم لسه مقفول مؤقتًا")
            return
        await pq.answer(ok=True)
        return
    if not (config.SALES_ENABLED or pq.from_user.id == config.ADMIN_ID):
        await pq.answer(ok=False, error_message="البيع لسه مقفول")
        return
    if not (pq.invoice_payload or "").startswith(PAYLOAD_PREFIX + ":"):
        await pq.answer(ok=False, error_message="الطلب ده مش من عندنا")
        return
    await pq.answer(ok=True)


@router.message(F.successful_payment)
async def paid(message: Message):
    sp = message.successful_payment
    parts = (sp.invoice_payload or "").split(":")
    charge = sp.telegram_payment_charge_id
    if (sp.invoice_payload or "").startswith("prem:"):
        await premium_ui.on_paid(message)
        return
    if (sp.invoice_payload or "").startswith(DONATE_PREFIX + ":"):
        await _record_donation(message, sp, charge)
        return
    order = {"at": int(time.time()), "user_id": message.chat.id, "charge_id": charge,
             "payload": sp.invoice_payload, "stars": sp.total_amount, "currency": sp.currency}
    _order_note(order)
    log.info("[pay] user=%s stars=%s charge=%s payload=%s",
             message.chat.id, sp.total_amount, charge, sp.invoice_payload)
    await _tell_owner(message.bot,
                      f"💳 دفع جديد\nالمستخدم: {message.chat.id}\nالنجوم: {sp.total_amount}\n"
                      f"رقم العملية: {charge}\nالطلب: {sp.invoice_payload}")
    if len(parts) < 5:
        await message.answer("وصل الدفع ✅ بس الطلب مش واضح. كلّم الدعم من /paysupport")
        return
    _, version, loader, style = parts[:4]
    await message.answer(f"وصل الدفع ✅ ({sp.total_amount} نجمة)\n"
                         "بجهز السيرفر دلوقتي، هياخد دقيقة أو دقيقتين ⏳")
    asyncio.create_task(asyncio.to_thread(_deliver, message.chat.id, version, loader, style, charge))


def _mark(charge, event, **extra):
    _order_note(dict({"event": event, "charge_id": charge, "at": int(time.time())}, **extra))


async def _record_donation(message, sp, charge):
    """A donation has nothing to deliver: record it, thank the person, done."""
    order = {"at": int(time.time()), "kind": "donation", "user_id": message.chat.id,
             "charge_id": charge, "payload": sp.invoice_payload,
             "stars": sp.total_amount, "currency": sp.currency}
    _order_note(order)
    log.info("[pay] donation user=%s stars=%s charge=%s",
             message.chat.id, sp.total_amount, charge)
    await _tell_owner(message.bot,
                      f"❤️ دعم جديد\nالمستخدم: {message.chat.id}\nالنجوم: {sp.total_amount}\n"
                      f"رقم العملية: {charge}")
    await message.answer(f"شكرًا جدًا ❤️\nوصل دعمك: {sp.total_amount} نجمة.\n"
                         f"رقم العملية: <code>{charge}</code>")


def _deliver(chat_id, version, loader, style, charge):
    workdir = os.path.join(config.DATA_DIR, f"srv-{chat_id}-{int(time.time())}")
    try:
        style_ar = mcpack.STYLES[style]["ar"]
        path, mods = server_pack.build(version, loader, style, style_ar, workdir)
        engine.say(chat_id, f"السيرفر جاهز ✅\n{len(mods)} مود · ماينكرافت {version} · "
                            f"{mcpack.LOADER_LABEL.get(loader, loader)}\n"
                            "فك الضغط واتبع README-AR.txt")
        engine.send_jar(chat_id, path, "سيرفر جاهز 🖥 " + style_ar)
        _mark(charge, "delivered", delivered=True, file=os.path.basename(path))
        log.info("[pay] delivered charge=%s file=%s", charge, os.path.basename(path))
    except mcpack.PackError as e:
        _mark(charge, "failed", reason=str(e)[:200])
        log.info("[pay] build failed charge=%s: %s", charge, e)
        engine.say(chat_id, "حصلت مشكلة في تجهيز السيرفر 😞\nالدفع محفوظ باسمك، كلّم الدعم من /paysupport "
                            "وهنرجعلك النجوم أو نجهزه تاني.")
    except Exception as e:
        _mark(charge, "failed", reason=f"{type(e).__name__}: {e}"[:200])
        log.exception("[pay] deliver failed charge=%s", charge)
        engine.say(chat_id, "حصلت مشكلة وأنا بجهز السيرفر 😞\nكلّم الدعم من /paysupport")
    finally:
        import shutil
        shutil.rmtree(workdir, ignore_errors=True)


@router.message(Command("refund"))
async def refund(message: Message):
    if message.chat.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    parts = (message.text or "").split()
    if len(parts) < 3:
        await message.answer("الاستخدام: /refund <user_id> <charge_id>")
        return
    user_id, charge = parts[1], parts[2]
    try:
        ok = await message.bot.refund_star_payment(user_id=int(user_id),
                                                   telegram_payment_charge_id=charge)
        await message.answer(f"الاسترجاع اتنفذ ✅ ({'ok' if ok else 'no'})\n{user_id} · {charge}")
        _mark(charge, "refunded", refunded=True, user_id=user_id, ok=bool(ok))
        log.info("[pay] refund %s %s -> %s", user_id, charge, ok)
    except Exception as e:
        await message.answer(f"الاسترجاع فشل: {type(e).__name__}: {e}")


@router.message(Command("invoice_test"))
async def invoice_test(message: Message):
    """Admin only: prove an XTR invoice can be created. Sends nothing to anyone."""
    if message.chat.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    amount = config.SERVER_PRICE_STARS or 1
    try:
        link = await message.bot.create_invoice_link(
            title="اختبار سيرفر جاهز", description="اختبار إنشاء فاتورة نجوم",
            payload=f"{PAYLOAD_PREFIX}:1.21.4:fabric:optimization:test",
            provider_token="", currency="XTR",
            prices=[LabeledPrice(label="اختبار", amount=amount)])
        log.info("[pay] XTR invoice link created ok, len=%d", len(str(link or "")))
        await message.answer(f"إنشاء فاتورة XTR شغال ✅\nالعملة: XTR · المبلغ: {amount}\n"
                             f"طول الرابط: {len(str(link or ''))} حرف")
    except Exception as e:
        log.info("[pay] XTR invoice link FAILED: %s: %s", type(e).__name__, e)
        await message.answer(f"إنشاء فاتورة XTR فشل ❌\n{type(e).__name__}: {e}")

@router.message(Command("orders"))
async def orders(message: Message):
    """Admin: Telegram's own Star ledger next to our cache, so a lost disk shows."""
    if message.chat.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    try:
        res = await message.bot.get_star_transactions(limit=100)
    except Exception as e:
        await message.answer(f"مش قادر أقرأ سجل النجوم: {type(e).__name__}: {e}")
        return
    txs = getattr(res, "transactions", res) or []
    if not isinstance(txs, (list, tuple)):
        txs = []
    state = _state()
    lines = ["<b>سجل نجوم تيليجرام</b>", f"عدد العمليات: {len(txs)}"]
    missing = 0
    for t in txs[:25]:
        tid = str(getattr(t, "id", ""))
        amount = getattr(t, "amount", 0)
        src = getattr(t, "source", None)
        who = getattr(getattr(src, "user", None), "id", "") or getattr(src, "type", "")
        known = "✅" if tid in state else "⚠️ مش في السجل المحلي"
        if tid not in state:
            missing += 1
        lines.append(f"{tid[:22]} · {amount} ⭐ · {who} · {known}")
    if missing:
        lines.append(f"<i>{missing} عملية من غير سجل محلي — رقم العملية نفسه محفوظ عند تيليجرام، "
                     "وبيه ينفع الاسترجاع.</i>")
    lines.append("<i>/undelivered للطلبات اللي ما اتسلمتش · /redeliver للاعادة</i>")
    await message.answer("\n".join(lines))


@router.message(Command("undelivered"))
async def undelivered(message: Message):
    if message.chat.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    state = _state()
    rows = [c for c, v in state.items() if v.get("payload") and not v.get("delivered") and not v.get("refunded")]
    if not rows:
        await message.answer("مفيش طلبات مدفوعة من غير تسليم ✅")
        return
    text = "طلبات مدفوعة من غير تسليم:\n" + "\n".join(
        f"{c} · {state[c].get('user_id', '')} · {state[c].get('payload', '')}" for c in rows[:20])
    await message.answer(text + "\n\nللاعادة: /redeliver <charge_id>")


@router.message(Command("redeliver"))
async def redeliver(message: Message):
    """Admin: rebuild and resend a paid order keyed by its charge id."""
    if message.chat.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    parts = (message.text or "").split()
    if len(parts) < 2:
        await message.answer("الاستخدام: /redeliver <charge_id>")
        return
    charge = parts[1]
    state = _state().get(charge)
    payload = (state or {}).get("payload", "")
    seg = payload.split(":") if payload else []
    if len(seg) < 4:
        await message.answer("مفيش طلب بالرقم ده في السجل المحلي.\n"
                             "رقم العملية موجود عند تيليجرام (/orders)، بس محتاج بيانات الطلب:"
                             "\n/redeliver <charge_id> <user_id> <version> <loader> <style>")
        return
    chat_id = int((state or {}).get("user_id") or 0)
    if chat_id:
        await message.answer(f"بجهز الطلب تاني وأبعته لـ {chat_id} ⏳")
        asyncio.create_task(asyncio.to_thread(_deliver, chat_id, seg[1], seg[2], seg[3], charge))
    else:
        await message.answer("السجل مفيهوش رقم المستخدم، جرب: /redeliver <charge_id> <user_id> <version> <loader> <style>")
