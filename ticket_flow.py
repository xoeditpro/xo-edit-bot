"""The user side of the report system.

Menu button, the eight kinds, the FSM that collects details and up to three
attachments, a summary before sending, the confirmation with the ticket number,
and "بلاغاتي السابقة" with the four statuses. Nothing here trusts the client:
every step re-reads its own state, the limits are checked again at send time,
and a ticket belongs to the user id that opened it.
"""
import datetime as dt
import html
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import config
import i18n
import keyboards
import ticket_admin
import tickets

log = logging.getLogger("craftmods.ticketflow")
router = Router()


class Report(StatesGroup):
    details = State()
    attach = State()
    summary = State()


async def _ack(cq, *a, **kw):
    try:
        await cq.answer(*a, **kw)
    except Exception:
        pass


async def _show(cq, text, kb):
    """Put a page on the message the button belongs to, replacing media if needed."""
    msg = cq.message
    chat_id = msg.chat.id if msg else cq.from_user.id
    if msg and not (msg.photo or msg.document or msg.video or msg.animation or msg.audio):
        try:
            await msg.edit_text(text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e):
                return
        except Exception:
            pass
    try:
        if msg:
            await msg.delete()
    except Exception:
        pass
    await cq.bot.send_message(chat_id, text, reply_markup=kb)


def kind_label(chat_id, kind):
    return i18n.t(chat_id, tickets.KIND_KEY.get(kind, "tk_kind_note"))


def _secs_since(iso):
    if not iso:
        return 10 ** 9
    try:
        then = dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except Exception:
        return 10 ** 9
    return (dt.datetime.now(dt.timezone.utc) - then).total_seconds()


async def gate(user_id):
    """(key, kwargs) when the user may not open a new ticket right now."""
    if await tickets.is_blocked(user_id):
        return ("tk_blocked", {})
    last = await tickets.last_created(user_id)
    left = int(config.TICKET_COOLDOWN_SEC - _secs_since(last))
    if left > 0:
        return ("tk_cooldown", {"s": left})
    if await tickets.count_since(user_id, 60) >= config.TICKET_PER_HOUR:
        return ("tk_hourly", {})
    if await tickets.count_since(user_id, 60 * 24) >= config.TICKET_PER_DAY:
        return ("tk_daily", {})
    return None


async def open_menu(cq, state):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await state.clear()
    hit = await gate(cq.from_user.id)
    if hit:
        await _show(cq, i18n.t(chat_id, hit[0], **hit[1]), keyboards.back_to_menu(chat_id))
        return
    await _show(cq, i18n.t(chat_id, "tk_menu_title"), keyboards.ticket_kinds(chat_id))


@router.callback_query(F.data == "tkm:open")
async def cb_open(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    await open_menu(cq, state)


@router.callback_query(F.data.startswith("tkm:new:"))
async def cb_new(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    kind = cq.data.split(":", 2)[2]
    if kind not in tickets.KIND_ORDER:
        await _show(cq, i18n.t(chat_id, "tk_menu_title"), keyboards.ticket_kinds(chat_id))
        return
    hit = await gate(cq.from_user.id)
    if hit:
        await state.clear()
        await _show(cq, i18n.t(chat_id, hit[0], **hit[1]), keyboards.back_to_menu(chat_id))
        return
    await state.set_state(Report.details)
    await state.update_data(kind=kind, details="", media=[], title="")
    log.info("[ticket] flow start user=%s kind=%s", cq.from_user.id, kind)
    await _show(cq, i18n.t(chat_id, "tk_ask_details", kind=kind_label(chat_id, kind),
                           min=config.TICKET_MIN_CHARS, max=config.TICKET_MAX_CHARS),
                keyboards.ticket_cancel(chat_id))


@router.message(Report.details, F.text)
async def got_details(message: Message, state: FSMContext):
    chat_id = message.chat.id
    text = (message.text or "").strip()
    if len(text) < config.TICKET_MIN_CHARS:
        await message.answer(i18n.t(chat_id, "tk_details_short", min=config.TICKET_MIN_CHARS),
                             reply_markup=keyboards.ticket_cancel(chat_id))
        return
    if len(text) > config.TICKET_MAX_CHARS:
        await message.answer(i18n.t(chat_id, "tk_details_long", max=config.TICKET_MAX_CHARS),
                             reply_markup=keyboards.ticket_cancel(chat_id))
        return
    await state.update_data(details=text)
    await state.set_state(Report.attach)
    await message.answer(
        i18n.t(chat_id, "tk_details_saved", n=config.TICKET_MAX_ATTACH),
        reply_markup=keyboards.ticket_attach(chat_id, 0))


@router.message(Report.details)
async def details_not_text(message: Message, state: FSMContext):
    await message.answer(i18n.t(message.chat.id, "tk_details_need_text"),
                         reply_markup=keyboards.ticket_cancel(message.chat.id))


def _media_of(message):
    """(kind, file_id, name, seconds, bytes) for one incoming attachment."""
    if message.photo:
        return ("photo", message.photo[-1].file_id, "", 0, message.photo[-1].file_size or 0)
    if message.document:
        return ("document", message.document.file_id, message.document.file_name or "", 0,
                message.document.file_size or 0)
    if message.video:
        return ("video", message.video.file_id, message.video.file_name or "",
                message.video.duration or 0, message.video.file_size or 0)
    if message.video_note:
        return ("video", message.video_note.file_id, "", message.video_note.duration or 0,
                message.video_note.file_size or 0)
    if message.animation:
        return ("animation", message.animation.file_id, message.animation.file_name or "",
                message.animation.duration or 0, message.animation.file_size or 0)
    return None


@router.message(Report.attach, F.photo | F.document | F.video | F.video_note | F.animation)
async def got_attach(message: Message, state: FSMContext):
    chat_id = message.chat.id
    data = await state.get_data()
    media = list(data.get("media") or [])
    item = _media_of(message)
    if not item:
        await message.answer(i18n.t(chat_id, "tk_attach_bad"),
                             reply_markup=keyboards.ticket_attach(chat_id, len(media)))
        return
    kind, file_id, name, seconds, size = item
    if len(media) >= config.TICKET_MAX_ATTACH:
        await message.answer(i18n.t(chat_id, "tk_attach_max", n=config.TICKET_MAX_ATTACH),
                             reply_markup=keyboards.ticket_attach(chat_id, len(media)))
        return
    if seconds and seconds > config.TICKET_VIDEO_MAX_SEC:
        await message.answer(
            i18n.t(chat_id, "tk_attach_video_long", s=seconds, max=config.TICKET_VIDEO_MAX_SEC),
            reply_markup=keyboards.ticket_attach(chat_id, len(media)))
        return
    if size and size > config.TICKET_FILE_MAX_MB * 1024 * 1024:
        await message.answer(
            i18n.t(chat_id, "tk_attach_big", mb=round(size / 1048576, 1),
                   max=config.TICKET_FILE_MAX_MB),
            reply_markup=keyboards.ticket_attach(chat_id, len(media)))
        return
    media.append({"media": kind, "file_id": file_id, "name": name})
    await state.update_data(media=media)
    log.info("[ticket] attach user=%s kind=%s n=%d", message.from_user.id, kind, len(media))
    await message.answer(i18n.t(chat_id, "tk_attach_added", i=len(media),
                                n=config.TICKET_MAX_ATTACH),
                         reply_markup=keyboards.ticket_attach(chat_id, len(media)))


@router.message(Report.attach)
async def attach_other(message: Message, state: FSMContext):
    chat_id = message.chat.id
    data = await state.get_data()
    await message.answer(i18n.t(chat_id, "tk_attach_bad"),
                         reply_markup=keyboards.ticket_attach(chat_id, len(data.get("media") or [])))


def _title(details):
    """A short headline for the admin list. Stored raw; escaped when rendered."""
    line = (details or "").strip().splitlines()[0] if details else ""
    return (line[:60] + "…") if len(line) > 60 else line


def _summary_text(chat_id, data):
    return i18n.t(chat_id, "tk_summary",
                  kind=kind_label(chat_id, data.get("kind", "note")),
                  details=html.escape(data.get("details", "")),
                  n=len(data.get("media") or []),
                  date=tickets.local_date(tickets.now_iso()))


@router.callback_query(F.data == "tkm:done")
async def cb_done(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    data = await state.get_data()
    if not data.get("details"):
        await state.clear()
        await _show(cq, i18n.t(chat_id, "tk_expired"), keyboards.back_to_menu(chat_id))
        return
    await state.set_state(Report.summary)
    await _show(cq, _summary_text(chat_id, data), keyboards.ticket_summary(chat_id))


@router.callback_query(F.data == "tkm:edit")
async def cb_edit(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    data = await state.get_data()
    await state.set_state(Report.details)
    await _show(cq, i18n.t(chat_id, "tk_ask_details",
                           kind=kind_label(chat_id, data.get("kind", "note")),
                           min=config.TICKET_MIN_CHARS, max=config.TICKET_MAX_CHARS),
                keyboards.ticket_cancel(chat_id))


@router.callback_query(F.data == "tkm:cancel")
async def cb_cancel(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await state.clear()
    log.info("[ticket] flow cancelled user=%s", cq.from_user.id)
    await _show(cq, i18n.t(chat_id, "tk_cancelled"), keyboards.back_to_menu(chat_id))


@router.callback_query(F.data == "tkm:send")
async def cb_send(cq: CallbackQuery, state: FSMContext):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    user = cq.from_user
    data = await state.get_data()
    # Clear first: a second tap on the same button must not write a second ticket.
    await state.clear()
    details = (data.get("details") or "").strip()
    kind = data.get("kind") or "note"
    media = data.get("media") or []
    if not details:
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, "tk_expired"), keyboards.back_to_menu(chat_id))
        return
    hit = await gate(user.id)
    if hit:
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, hit[0], **hit[1]), keyboards.back_to_menu(chat_id))
        return
    same = await tickets.recent_same(user.id, kind, details, 10)
    if same:
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, "tk_dup", tid=same), keyboards.back_to_menu(chat_id))
        return
    try:
        tid = await tickets.create(
            user.id, kind, _title(details), details,
            username=user.username or "", full_name=user.full_name or "", media=media)
    except Exception as e:
        log.exception("[ticket] create failed %s", e)
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, "tk_send_failed"), keyboards.back_to_menu(chat_id))
        return
    await _ack(cq, i18n.t(chat_id, "tk_sent_ack", tid=tid))
    # The admin hears about the ticket before the confirmation is drawn: a failed
    # page edit must never be the reason a real report goes unseen.
    try:
        await ticket_admin.notify_new(cq.bot, tid)
    except Exception as e:
        log.exception("[ticket] admin notify failed for #%s: %s", tid, e)
    try:
        await _show(cq, i18n.t(chat_id, "tk_sent", tid=tid), keyboards.ticket_sent(chat_id))
    except Exception as e:
        log.warning("[ticket] confirmation page failed for #%s: %s", tid, e)
        try:
            await cq.bot.send_message(chat_id, i18n.t(chat_id, "tk_sent", tid=tid),
                                      reply_markup=keyboards.ticket_sent(chat_id))
        except Exception:
            pass
    log.info("[ticket] sent #%s user=%s kind=%s media=%d", tid, user.id, kind, len(media))


@router.callback_query(F.data == "tkm:mine")
async def cb_mine(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    await state.clear()
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    rows = await tickets.by_user(cq.from_user.id, 10)
    if not rows:
        await _show(cq, i18n.t(chat_id, "tk_mine_empty"), keyboards.back_to_menu(chat_id))
        return
    await _show(cq, i18n.t(chat_id, "tk_mine_title", n=len(rows)),
                keyboards.my_tickets(chat_id, rows))


@router.callback_query(F.data.startswith("tkmine:"))
async def cb_mine_open(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    try:
        tid = int(cq.data.split(":", 1)[1])
    except Exception:
        return
    row = await tickets.get(tid)
    if not row or int(row["user_id"]) != int(cq.from_user.id):
        # Never show one user another user's ticket.
        await _show(cq, i18n.t(chat_id, "tk_not_found"), keyboards.back_to_menu(chat_id))
        return
    replies = [m for m in await tickets.messages(tid) if m["author"] == "admin"]
    atts = await tickets.attachments(tid)
    body = "\n".join("• %s (%s)" % (html.escape(m["body"]), tickets.local_date(m["created_at"]))
                     for m in replies) if replies else i18n.t(chat_id, "tk_no_replies")
    text = i18n.t(chat_id, "tk_detail",
                  tid=row["id"], kind=kind_label(chat_id, row["kind"]),
                  status=tickets.STATUS.get(row["status"], row["status"]),
                  date=tickets.local_date(row["created_at"]),
                  updated=tickets.local_date(row["updated_at"]),
                  details=html.escape(row["details"]), replies=body, n=len(atts))
    await _show(cq, text, keyboards.back_to_menu(chat_id))
