"""The admin side of the report system.

One message per new ticket with the six actions from the spec, a reply flow that
reaches the user inside the bot, the block list, and the "📩 إدارة البلاغات"
panel: every list, search by ticket number and by Telegram id, filtering by kind,
sorting by date, internal notes and stats. Every handler re-checks the admin id,
because a callback can be replayed by anyone holding the message.
"""
import html
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import config
import db
import i18n
import keyboards
import ticket_flow
import tickets

log = logging.getLogger("craftmods.ticketadmin")
router = Router()

VIEWS = {
    "all": None,
    "new": "new",
    "review": "review",
    "working": "working",
    "solved": "solved",
    "rejected": "rejected",
}
VIEW_KEY = {
    "all": "adm_v_all",
    "new": "adm_v_new",
    "review": "adm_v_review",
    "working": "adm_v_working",
    "solved": "adm_v_solved",
    "rejected": "adm_v_rejected",
}
_order = {"v": "desc"}


class AdminReply(StatesGroup):
    waiting = State()


class AdminNote(StatesGroup):
    waiting = State()


class AdminSearch(StatesGroup):
    by_id = State()
    by_user = State()


def is_admin(user_id):
    try:
        return int(user_id) == int(config.ADMIN_ID)
    except Exception:
        return False


async def _ack(cq, *a, **kw):
    try:
        await cq.answer(*a, **kw)
    except Exception:
        pass


async def _show(cq, text, kb):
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


def _kind(chat_id, kind):
    return i18n.t(chat_id, tickets.KIND_KEY.get(kind, "tk_kind_note"))


def _who(row):
    name = row["full_name"] or "-"
    user = ("@" + row["username"]) if row["username"] else "-"
    return name, user


def _ticket_text(chat_id, row, atts=None, replies=None):
    name, user = _who(row)
    body = i18n.t(
        chat_id, "adm_ticket",
        tid=row["id"], name=html.escape(name), user=html.escape(user), uid=row["user_id"],
        kind=_kind(chat_id, row["kind"]),
        status=tickets.ADMIN_STATUS.get(row["status"], row["status"]),
        title=html.escape(row["title"] or ""), details=html.escape(row["details"] or ""),
        date=tickets.local_date(row["created_at"]),
        updated=tickets.local_date(row["updated_at"]),
        n=len(atts or []))
    if row["internal_note"]:
        body += "\n\n" + i18n.t(chat_id, "adm_note_line",
                                  note=html.escape(row["internal_note"] or ""))
    if replies:
        lines = "\n".join("• %s (%s)" % (html.escape(m["body"]),
                                         tickets.local_date(m["created_at"]))
                          for m in replies)
        body += "\n\n" + i18n.t(chat_id, "adm_replies_line", body=lines)
    return body


async def notify_new(bot, tid):
    """Send the ticket to the admin with the six action buttons, then its media."""
    row = await tickets.get(tid)
    if not row:
        return
    atts = await tickets.attachments(tid)
    await bot.send_message(config.ADMIN_ID, _ticket_text(config.ADMIN_ID, row, atts),
                           reply_markup=keyboards.admin_ticket(config.ADMIN_ID, row))
    for i, a in enumerate(atts, 1):
        caption = i18n.t(config.ADMIN_ID, "adm_attach_caption",
                         i=i, n=len(atts), name=html.escape(a["file_name"] or ""))
        try:
            if a["kind"] == "photo":
                await bot.send_photo(config.ADMIN_ID, a["file_id"], caption=caption)
            elif a["kind"] == "video":
                await bot.send_video(config.ADMIN_ID, a["file_id"], caption=caption)
            elif a["kind"] == "animation":
                await bot.send_animation(config.ADMIN_ID, a["file_id"], caption=caption)
            else:
                await bot.send_document(config.ADMIN_ID, a["file_id"], caption=caption)
        except Exception as e:
            log.warning("[ticket] attach %s send failed for #%s: %s", a["kind"], tid, e)
            await bot.send_message(config.ADMIN_ID,
                                   i18n.t(config.ADMIN_ID, "adm_attach_failed",
                                          i=i, name=html.escape(a["file_name"] or a["kind"])))
    log.info("[ticket] admin notified #%s media=%d", tid, len(atts))


async def notify_user_status(bot, tid, status):
    row = await tickets.get(tid)
    if not row:
        return
    try:
        await bot.send_message(int(row["user_id"]),
                               i18n.t(int(row["user_id"]), "tk_status_changed",
                                      tid=tid, status=tickets.STATUS.get(status, status)),
                               reply_markup=keyboards.back_to_menu(int(row["user_id"])))
    except Exception as e:
        log.warning("[ticket] user notify failed for #%s: %s", tid, e)


async def notify_user_reply(bot, tid, body):
    row = await tickets.get(tid)
    if not row:
        return
    try:
        await bot.send_message(int(row["user_id"]),
                               i18n.t(int(row["user_id"]), "tk_new_reply", tid=tid,
                                      body=html.escape(body)),
                               reply_markup=keyboards.ticket_sent(int(row["user_id"])))
    except Exception as e:
        log.warning("[ticket] reply notify failed for #%s: %s", tid, e)


# ---------------------------------------------------------------- admin panel

async def panel_text(chat_id):
    s = await tickets.stats()
    lines = [i18n.t(chat_id, "adm_panel_title"),
             "",
             i18n.t(chat_id, "adm_panel_counts",
                    total=s["total"], today=s["today"], blocked=s["blocked"]),
             ""]
    for st in tickets.STATUS_ORDER:
        lines.append("%s: %s" % (tickets.ADMIN_STATUS[st], s["status"].get(st, 0)))
    if s["kind"]:
        lines.append("")
        for k in tickets.KIND_ORDER:
            if s["kind"].get(k):
                lines.append("%s: %s" % (_kind(chat_id, k), s["kind"][k]))
    lines.append("")
    lines.append(i18n.t(chat_id, "adm_backend", backend=db.backend()))
    return "\n".join(lines)


async def show_panel(cq, state=None):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    if state:
        await state.clear()
    await _show(cq, await panel_text(chat_id), keyboards.admin_panel(chat_id))


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    await state.clear()
    s = await tickets.stats()
    lines = [i18n.t(message.chat.id, "adm_panel_title"), "",
             i18n.t(message.chat.id, "adm_panel_counts",
                    total=s["total"], today=s["today"], blocked=s["blocked"]), ""]
    for st in tickets.STATUS_ORDER:
        lines.append("%s: %s" % (tickets.ADMIN_STATUS[st], s["status"].get(st, 0)))
    await message.answer("\n".join(lines),
                         reply_markup=keyboards.admin_panel(message.chat.id))


@router.callback_query(F.data == "adm:panel")
async def cb_panel(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    await show_panel(cq, state)


@router.callback_query(F.data == "adm:stats")
async def cb_stats(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    s = await tickets.stats()
    lines = [i18n.t(chat_id, "adm_stats_title"), "",
             i18n.t(chat_id, "adm_panel_counts",
                    total=s["total"], today=s["today"], blocked=s["blocked"]), ""]
    for st in tickets.STATUS_ORDER:
        lines.append("%s: %s" % (tickets.ADMIN_STATUS[st], s["status"].get(st, 0)))
    lines.append("")
    for k in tickets.KIND_ORDER:
        lines.append("%s: %s" % (_kind(chat_id, k), s["kind"].get(k, 0)))
    await _show(cq, "\n".join(lines), keyboards.admin_back(chat_id))


async def _render_list(cq, view, page):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    kind = None
    status = None
    if view.startswith("k") and view[1:] in tickets.KIND_ORDER:
        kind = view[1:]
    elif view in VIEWS:
        status = VIEWS[view]
    user_id = None
    if view.startswith("u"):
        try:
            user_id = int(view[1:])
        except Exception:
            user_id = None
    rows, total = await tickets.browse(status=status, kind=kind, user_id=user_id,
                                       order=_order["v"], page=page, per=config.TICKET_PAGE)
    title = i18n.t(chat_id, VIEW_KEY.get(view, "adm_v_all"))
    if kind:
        title = _kind(chat_id, kind)
    if user_id:
        title = i18n.t(chat_id, "adm_v_user", uid=user_id)
    if not rows:
        await _show(cq, i18n.t(chat_id, "adm_list_empty", title=title),
                    keyboards.admin_back(chat_id))
        return
    head = i18n.t(chat_id, "adm_list_head", title=title, n=total, page=page + 1,
                  pages=max(1, (total + config.TICKET_PAGE - 1) // config.TICKET_PAGE),
                  order=i18n.t(chat_id, "adm_order_" + _order["v"]))
    await _show(cq, head, keyboards.admin_list(chat_id, rows, view, page, total))


@router.callback_query(F.data.startswith("adm:list:"))
async def cb_list(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    parts = cq.data.split(":")
    if len(parts) < 4:
        return
    view, page = parts[2], parts[3]
    try:
        page = int(page)
    except Exception:
        page = 0
    await _render_list(cq, view, page)


@router.callback_query(F.data.startswith("adm:order:"))
async def cb_order(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    parts = cq.data.split(":")
    view = parts[2] if len(parts) > 2 else "all"
    page = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
    _order["v"] = "asc" if _order["v"] == "desc" else "desc"
    await _render_list(cq, view, page)


@router.callback_query(F.data == "adm:kindmenu")
async def cb_kindmenu(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await _show(cq, i18n.t(chat_id, "adm_kindmenu"),
                keyboards.admin_kinds(chat_id))


@router.callback_query(F.data == "adm:blocked")
async def cb_blocked(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    await _render_blocked(cq)


async def _render_blocked(cq):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    rows = await tickets.blocked()
    if not rows:
        await _show(cq, i18n.t(chat_id, "adm_blocked_empty"), keyboards.admin_back(chat_id))
        return
    lines = [i18n.t(chat_id, "adm_blocked_title"), ""]
    for r in rows:
        lines.append("🚫 %s · %s · %s" % (r["user_id"], tickets.local_date(r["created_at"]),
                                          (r["reason"] or "")[:40]))
    await _show(cq, "\n".join(lines), keyboards.admin_blocked(chat_id, rows))


@router.callback_query(F.data.startswith("adm:unblock:"))
async def cb_unblock(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    try:
        uid = int(cq.data.split(":")[2])
    except Exception:
        await _ack(cq)
        return
    await tickets.unblock(uid)
    await _ack(cq, i18n.t(cq.from_user.id, "adm_unblocked", uid=uid))
    await _render_blocked(cq)


# ---------------------------------------------------------------- ticket view

async def _show_ticket(cq, tid):
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    row = await tickets.get(tid)
    if not row:
        await _show(cq, i18n.t(chat_id, "adm_no_ticket", tid=tid), keyboards.admin_back(chat_id))
        return
    atts = await tickets.attachments(tid)
    replies = await tickets.messages(tid)
    await _show(cq, _ticket_text(chat_id, row, atts, replies),
                keyboards.admin_ticket(chat_id, row))


@router.callback_query(F.data.startswith("tka:view:"))
async def cb_view(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    try:
        tid = int(cq.data.split(":")[2])
    except Exception:
        return
    await _show_ticket(cq, tid)


@router.callback_query(F.data.startswith("adm:view:"))
async def cb_view2(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    try:
        tid = int(cq.data.split(":")[2])
    except Exception:
        return
    await _show_ticket(cq, tid)


@router.callback_query(F.data.startswith("tka:st:"))
async def cb_status(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    parts = cq.data.split(":")
    if len(parts) < 4:
        await _ack(cq)
        return
    try:
        tid = int(parts[2])
    except Exception:
        await _ack(cq)
        return
    status = parts[3]
    if status not in tickets.STATUS_ORDER:
        await _ack(cq)
        return
    row = await tickets.get(tid)
    if not row:
        await _ack(cq, i18n.t(cq.from_user.id, "adm_no_ticket", tid=tid))
        return
    await tickets.set_status(tid, status, "admin:%s" % cq.from_user.id)
    await _ack(cq, i18n.t(cq.from_user.id, "adm_status_set",
                          tid=tid, status=tickets.ADMIN_STATUS[status]))
    await notify_user_status(cq.bot, tid, status)
    try:
        await cq.message.reply(i18n.t(cq.from_user.id, "adm_status_set",
                                      tid=tid, status=tickets.ADMIN_STATUS[status]))
    except Exception:
        pass


@router.callback_query(F.data.startswith("tka:reply:"))
async def cb_reply(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    try:
        tid = int(cq.data.split(":")[2])
    except Exception:
        return
    await state.set_state(AdminReply.waiting)
    await state.update_data(tid=tid)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await cq.bot.send_message(chat_id, i18n.t(chat_id, "adm_reply_ask", tid=tid),
                              reply_markup=keyboards.admin_cancel(chat_id))


@router.message(AdminReply.waiting, F.text)
async def got_reply(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    await state.clear()
    tid = data.get("tid")
    body = (message.text or "").strip()
    if not tid or not body:
        await message.answer(i18n.t(message.chat.id, "adm_reply_empty"))
        return
    row = await tickets.get(tid)
    if not row:
        await message.answer(i18n.t(message.chat.id, "adm_no_ticket", tid=tid))
        return
    await tickets.add_message(tid, "admin", body)
    await tickets.set_admin_reply(tid, body)
    await notify_user_reply(message.bot, tid, body)
    await message.answer(i18n.t(message.chat.id, "adm_reply_sent", tid=tid),
                         reply_markup=keyboards.admin_after_reply(message.chat.id, tid))


@router.callback_query(F.data.startswith("tka:note:"))
async def cb_note(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    try:
        tid = int(cq.data.split(":")[2])
    except Exception:
        return
    await state.set_state(AdminNote.waiting)
    await state.update_data(tid=tid)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await cq.bot.send_message(chat_id, i18n.t(chat_id, "adm_note_ask", tid=tid),
                              reply_markup=keyboards.admin_cancel(chat_id))


@router.message(AdminNote.waiting, F.text)
async def got_note(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    await state.clear()
    tid = data.get("tid")
    body = (message.text or "").strip()
    if not tid or not body:
        await message.answer(i18n.t(message.chat.id, "adm_note_empty"))
        return
    await tickets.set_note(tid, body, "admin:%s" % message.from_user.id)
    await message.answer(i18n.t(message.chat.id, "adm_note_saved", tid=tid))


@router.callback_query(F.data.startswith("tka:block:"))
async def cb_block(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    try:
        tid = int(cq.data.split(":")[2])
    except Exception:
        await _ack(cq)
        return
    row = await tickets.get(tid)
    if not row:
        await _ack(cq, i18n.t(cq.from_user.id, "adm_no_ticket", tid=tid))
        return
    uid = int(row["user_id"])
    if uid == int(config.ADMIN_ID):
        await _ack(cq, i18n.t(cq.from_user.id, "adm_block_self"))
        return
    await tickets.block(uid, "spam from ticket #%s" % tid, "admin:%s" % cq.from_user.id)
    await _ack(cq, i18n.t(cq.from_user.id, "adm_blocked", uid=uid))
    try:
        await cq.bot.send_message(uid, i18n.t(uid, "tk_blocked"))
    except Exception:
        pass
    try:
        await cq.message.reply(i18n.t(cq.from_user.id, "adm_blocked", uid=uid))
    except Exception:
        pass


@router.callback_query(F.data == "adm:cancel")
async def cb_cancel(cq: CallbackQuery, state: FSMContext):
    await _ack(cq)
    await state.clear()
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await _show(cq, i18n.t(chat_id, "adm_cancelled"), keyboards.admin_back(chat_id))


# ---------------------------------------------------------------- admin search

@router.callback_query(F.data == "adm:searchid")
async def cb_search_id(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    await state.set_state(AdminSearch.by_id)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await cq.bot.send_message(chat_id, i18n.t(chat_id, "adm_search_id_ask"),
                              reply_markup=keyboards.admin_cancel(chat_id))


@router.callback_query(F.data == "adm:searchuser")
async def cb_search_user(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await _ack(cq)
        return
    await _ack(cq)
    await state.set_state(AdminSearch.by_user)
    chat_id = cq.message.chat.id if cq.message else cq.from_user.id
    await cq.bot.send_message(chat_id, i18n.t(chat_id, "adm_search_user_ask"),
                              reply_markup=keyboards.admin_cancel(chat_id))


@router.message(AdminSearch.by_id, F.text)
async def got_search_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    raw = (message.text or "").strip().lstrip("#").strip()
    await state.clear()
    if not raw.isdigit():
        await message.answer(i18n.t(message.chat.id, "adm_search_bad"))
        return
    row = await tickets.get(int(raw))
    if not row:
        await message.answer(i18n.t(message.chat.id, "adm_no_ticket", tid=raw),
                             reply_markup=keyboards.admin_back(message.chat.id))
        return
    atts = await tickets.attachments(int(raw))
    replies = await tickets.messages(int(raw))
    await message.answer(_ticket_text(message.chat.id, row, atts, replies),
                         reply_markup=keyboards.admin_ticket(message.chat.id, row))


@router.message(AdminSearch.by_user, F.text)
async def got_search_user(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    raw = (message.text or "").strip()
    await state.clear()
    if not raw.isdigit():
        await message.answer(i18n.t(message.chat.id, "adm_search_bad"))
        return
    rows, total = await tickets.browse(user_id=int(raw), order="desc", page=0,
                                       per=config.TICKET_PAGE)
    if not rows:
        await message.answer(i18n.t(message.chat.id, "adm_list_empty",
                                    title=i18n.t(message.chat.id, "adm_v_user", uid=raw)),
                             reply_markup=keyboards.admin_back(message.chat.id))
        return
    head = i18n.t(message.chat.id, "adm_list_head",
                  title=i18n.t(message.chat.id, "adm_v_user", uid=raw),
                  n=total, page=1,
                  pages=max(1, (total + config.TICKET_PAGE - 1) // config.TICKET_PAGE),
                  order=i18n.t(message.chat.id, "adm_order_desc"))
    await message.answer(head, reply_markup=keyboards.admin_list(message.chat.id, rows,
                                                                 "u%s" % raw, 0, total))
