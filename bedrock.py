"""Bedrock path: CurseForge content, its own sections, never a Java jar."""
import html
import logging
import os
import tempfile

from aiogram import F, Router
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup

import config
import curseforge
import i18n
import premium
import premium_text as pt
import translate

log = logging.getLogger("craftmods.bedrock")
router = Router()

# Order shown in the Bedrock menu. These are the classes CurseForge actually has.
SECTIONS = ["addons", "maps", "skins", "texturepacks", "scripts"]


def _pages(total, size):
    pages = (total + size - 1) // size
    return max(1, min(pages, 1000))


async def _ack(cq, text=None):
    """Answer the tap first, but never let a stale tap stop the work."""
    try:
        return await (cq.answer(text) if text else cq.answer())
    except Exception:
        return None


async def _show(cq, text, kb, preview=False):
    try:
        await cq.message.edit_text(text, reply_markup=kb,
                                   disable_web_page_preview=not preview)
    except Exception:
        try:
            await cq.bot.send_message(cq.message.chat.id, text, reply_markup=kb,
                                      disable_web_page_preview=not preview)
        except Exception as e:
            log.info("[bsec] show failed %s", type(e).__name__)


async def _arabic(chat_id, items):
    """Arabic summary per item, or an empty string where we have none.

    The English summary is always there as the fallback, so a translation
    outage costs us the Arabic line, never the page.
    """
    blanks = [""] * len(items)
    if i18n.lang(chat_id) != "ar":
        return blanks
    try:
        return await translate.many([(it.get("id"), it.get("summary") or "")
                                     for it in items])
    except Exception as e:
        log.info("[bar] translate failed %s", type(e).__name__)
        return blanks


async def warm():
    """Fill the Arabic cache for the first page of every Bedrock section.

    Runs in the background once per process, so the pages people land on are
    already Arabic and cost no network call. Everything it learns is stored in
    the database, so the next cold start does nothing.
    """
    if not curseforge.enabled():
        return
    # One probe first: when both providers are refusing the service's IP, every
    # section would fail the same way, and a failed run also pauses translation
    # for everyone else for a few minutes. So we ask once and stay out of it.
    probe = await translate.to_arabic("Minecraft addon for Bedrock Edition")
    if not probe:
        log.info("[bwarm] skipped: no translation provider is answering")
        return
    for section in SECTIONS:
        try:
            rows, _ = await curseforge.search(section, offset=0, limit=config.PAGE)
            ars = await translate.many([(it.get("id"), it.get("summary") or "")
                                        for it in rows])
            log.info("[bwarm] %s %d/%d arabic", section, sum(1 for a in ars if a), len(ars))
        except Exception as e:
            log.info("[bwarm] %s failed %s", section, type(e).__name__)


@router.callback_query(F.data.startswith("bsec:"))
async def open_section(cq: CallbackQuery):
    _, section, page = cq.data.split(":")
    page = int(page)
    chat_id = cq.message.chat.id
    if not curseforge.enabled():
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, "bedrock_unavailable"),
                    keyboards_back(chat_id))
        return
    await _ack(cq, i18n.t(chat_id, "building"))
    size = config.PAGE
    rows, total = await curseforge.search(section, offset=page * size, limit=size)
    log.info("[blist] %s page=%s n=%s total=%s first=%s", section, page, len(rows), total,
             (rows[0].get("id") if rows else None))
    if not rows:
        await _show(cq, i18n.t(chat_id, "no_results"), keyboards_back(chat_id))
        return
    pages = _pages(total, size)
    ars = await _arabic(chat_id, rows)
    lines = [f"<b>{i18n.t(chat_id, 'sec_' + section)}</b>\n"]
    for i, item in enumerate(rows):
        lines.append(curseforge.item_line(item, page * size + i + 1, ars[i]))
    lines.append("\n" + i18n.t(chat_id, "page_of", page=page + 1, pages=f"{pages:,}",
                               total=f"{total:,}"))
    if any(not a for a in ars):
        lines.append(i18n.t(chat_id, "bedrock_en_note"))
    kb_rows = []
    for item in rows:
        name = (item.get("name") or "").strip()
        kb_rows.append([InlineKeyboardButton(text=("🔹 " + name)[:60],
                                             callback_data=f"bitem:{item['id']}")])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "prev"),
                                        callback_data=f"bsec:{section}:{page - 1}"))
    if page + 1 < pages:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "next"),
                                        callback_data=f"bsec:{section}:{page + 1}"))
    if nav:
        kb_rows.append(nav)
    kb_rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    await _show(cq, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows))


def keyboards_back(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")]])


@router.callback_query(F.data.startswith("bitem:"))
async def open_item(cq: CallbackQuery):
    mod_id = cq.data.split(":", 1)[1]
    chat_id = cq.message.chat.id
    await _ack(cq, i18n.t(chat_id, "building"))
    item = await curseforge.project(mod_id)
    if not item:
        await _show(cq, i18n.t(chat_id, "fetch_failed"), keyboards_back(chat_id))
        return
    f = curseforge.file_for(item)
    name = html.escape((item.get("name") or "").strip())
    raw_summary = (item.get("summary") or "").strip()[:600]
    ar_summary = ""
    if i18n.lang(chat_id) == "ar" and raw_summary:
        try:
            ar_summary = await translate.to_arabic(raw_summary, item.get("id"))
        except Exception as e:
            log.info("[bitem] translate failed %s", type(e).__name__)
    summary = html.escape(ar_summary or raw_summary)
    lines = [f"<b>{name}</b>\n", f"<i>{summary}</i>\n"]
    if not ar_summary:
        lines.append(i18n.t(chat_id, "bedrock_en_note"))
    rows = []
    if f:
        mb = round((f.get("fileLength") or 0) / 1048576, 1)
        lines.append(i18n.t(chat_id, "file_line", name=html.escape(f["fileName"]), mb=mb))
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "send_file"),
                                          callback_data=f"bfile:{item['id']}")])
    else:
        lines.append(i18n.t(chat_id, "no_file"))
    url = item.get("links", {}).get("websiteUrl")
    if url:
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "open_curseforge"), url=url)])
    fav = await premium.fav_has(chat_id, "b", mod_id)
    rows.append([InlineKeyboardButton(
        text=pt.t(chat_id, "pm_fav_del" if fav else "pm_fav_add"),
        callback_data=f"pf:{'del' if fav else 'add'}:b:{mod_id}")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"),
                                      callback_data=f"bsec:{_section_of(item)}:0")])
    log.info("[bitem] id=%s file=%s", mod_id, (f or {}).get("fileName"))
    await _show(cq, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows))


def _section_of(item):
    cid = item.get("classId")
    for name, c in curseforge.BEDROCK_CLASSES.items():
        if c == cid:
            return name
    return "addons"


@router.callback_query(F.data.startswith("bfile:"))
async def send_file(cq: CallbackQuery):
    mod_id = cq.data.split(":", 1)[1]
    chat_id = cq.message.chat.id
    await _ack(cq, i18n.t(chat_id, "sending_file"))
    item = await curseforge.project(mod_id)
    f = curseforge.file_for(item or {})
    if not f:
        await cq.message.answer(i18n.t(chat_id, "no_file"))
        return
    name = f["fileName"]
    size_mb = (f.get("fileLength") or 0) / 1048576
    if size_mb > 49:
        await cq.message.answer(i18n.t(chat_id, "too_big", mb=round(size_mb, 1)))
        return
    dest = os.path.join(tempfile.gettempdir(), name)
    got = 0
    try:
        await curseforge.download_file(f["downloadUrl"], dest)
        got = os.path.getsize(dest) if os.path.exists(dest) else 0
        log.info("[bfile] downloaded %s %s bytes", name, got)
        await cq.bot.send_document(chat_id, FSInputFile(dest, filename=name),
                                   caption=i18n.t(chat_id, "file_caption",
                                                  name=html.escape(name)))
        log.info("[bfile] sent %s %s MB", name, round(size_mb, 1))
    except Exception as e:
        # A download failure and a delivery failure are different problems, so the
        # log says which one it was: downloaded bytes stay 0 when the fetch broke.
        log.info("[bfile] failed %s %s downloaded=%s", name, type(e).__name__, got)
        try:
            await cq.message.answer(i18n.t(chat_id, "send_failed"))
        except Exception:
            pass
    finally:
        try:
            os.remove(dest)
        except Exception:
            pass
