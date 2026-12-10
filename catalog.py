"""Section browsing, paging, item pages and search, all backed by Modrinth."""
import html
import logging
import time
import math
import os
import shutil
import uuid

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message

import asyncio

import arquery
import config
import fuzzy
import onboard
import prefs
import i18n
import translate
import keyboards
import mcpack
import modrinth
import premium
import premium_text as pt

log = logging.getLogger("craftmods.catalog")

router = Router()


async def _ack(cq, *a, **kw):
    """Answer the tap, but never let a stale one stop the page: on a cold start
    Telegram answers "query is too old" and the exception used to kill the
    handler before anything was drawn."""
    try:
        await cq.answer(*a, **kw)
    except Exception:
        pass

EMPTY = {"maps": "empty_maps", "skins": "empty_skins", "addons": "addons"}


class Search(StatesGroup):
    query = State()


def _pages(total, per):
    return max(1, math.ceil(total / per))


async def _show(cq, text, kb, preview=False):
    """Put a page on the message the button belongs to.

    Item pages with an icon are photos, and Telegram refuses to edit a photo
    into text ("there is no text in the message to edit"). That exception used
    to kill the handler before the spinner was even cleared, so رجوع looked
    dead. Here we delete the photo and send a fresh text page instead.
    """
    msg = cq.message
    if not (msg.photo or msg.document or msg.video or msg.animation or msg.audio):
        try:
            await msg.edit_text(text, reply_markup=kb, disable_web_page_preview=preview)
            return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e):
                return
    try:
        await msg.delete()
    except Exception:
        pass
    await cq.bot.send_message(msg.chat.id, text, reply_markup=kb,
                              disable_web_page_preview=preview)


async def _summaries(chat_id, hits):
    """Arabic short summaries for a page of hits, or blanks when unavailable."""
    if i18n.lang(chat_id) != "ar":
        return [""] * len(hits)
    try:
        return await translate.many([(h.get("project_id"), h.get("description") or "") for h in hits])
    except Exception:
        return [""] * len(hits)


@router.message(CommandStart())
async def start(message: Message):
    chat_id = message.chat.id
    p = prefs.get(chat_id)
    log.info("[start] chat=%s edition=%s version=%s", chat_id, p.get("edition"), p.get("version"))
    await message.answer(i18n.t(chat_id, "welcome"))
    if p.get("edition") == "bedrock":
        await message.answer(i18n.t(chat_id, "menu"), reply_markup=keyboards.main_menu(chat_id))
        return
    if not p.get("edition") or not p.get("version"):
        await onboard.begin(message, chat_id)
        return
    await message.answer(i18n.t(chat_id, "menu"), reply_markup=keyboards.main_menu(chat_id))


@router.message(Command("setdesc"))
async def setdesc(message: Message):
    """Owner-only: set the bot description and read it back from Telegram."""
    if message.from_user.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    body = (message.text or "").partition(" ")[2]
    if not body.strip():
        await message.answer("usage: /setdesc <text>")
        return
    ok = False
    try:
        ok = await message.bot.set_my_description(description=body)
        cur = await message.bot.get_my_description()
        log.info("[desc] set=%s readback=%r", ok, (cur.description or ""))
    except Exception as e:
        log.info("[desc] failed %s %s", type(e).__name__, e)
    await message.answer("✅" if ok else "❌")


@router.message(Command("setshort"))
async def setshort(message: Message):
    """Owner-only: set the bot short description (the profile line) and read both back."""
    if message.from_user.id != config.ADMIN_ID:
        await message.answer(i18n.t(message.chat.id, "admin_only"))
        return
    body = (message.text or "").partition(" ")[2]
    if not body.strip():
        await message.answer("usage: /setshort <text>")
        return
    ok = False
    try:
        ok = await message.bot.set_my_short_description(short_description=body)
        short = await message.bot.get_my_short_description()
        desc = await message.bot.get_my_description()
        log.info("[desc] short_set=%s short_readback=%r desc_readback=%r", ok,
                 short.short_description or "", desc.description or "")
    except Exception as e:
        log.info("[desc] short failed %s %s", type(e).__name__, e)
    await message.answer("✅" if ok else "❌")


@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(i18n.t(message.chat.id, "menu"), reply_markup=keyboards.main_menu(message.chat.id))


@router.callback_query(F.data == "menu")
async def back_to_menu(cq: CallbackQuery):
    await _ack(cq)
    chat_id = cq.message.chat.id
    await _show(cq, i18n.t(chat_id, "menu"), keyboards.main_menu(chat_id))


@router.callback_query(F.data == "lang:toggle")
async def toggle_lang(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    i18n.USER_LANG[chat_id] = "en" if i18n.lang(chat_id) == "ar" else "ar"
    await cq.answer(i18n.t(chat_id, "lang_switched"))
    await _show(cq, i18n.t(chat_id, "menu"), keyboards.main_menu(chat_id))


@router.callback_query(F.data.startswith("sec:"))
async def open_section(cq: CallbackQuery):
    _, section, page = cq.data.split(":")
    page = int(page)
    chat_id = cq.message.chat.id
    if section in EMPTY:
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, EMPTY[section]),
                    keyboards.list_page(chat_id, section, 0, 1))
        return
    if prefs.edition(chat_id) == "bedrock":
        await _ack(cq)
        await _show(cq, i18n.t(chat_id, "menu"), keyboards.main_menu(chat_id))
        return
    project_type = modrinth.SECTIONS[section]
    await _ack(cq, i18n.t(chat_id, "building"))
    size = config.PAGE
    ver = prefs.version(chat_id)
    hits, total = await modrinth.search(project_type, offset=page * size, limit=size,
                                        game_version=ver)
    log.info("[list] %s v=%s n=%s total=%s", section, ver, len(hits), total)
    if not hits and ver:
        # Nothing for this version: say so, then show everything instead of a
        # dead page.
        hits, total = await modrinth.search(project_type, offset=page * size, limit=size)
        if hits:
            await cq.message.answer(i18n.t(chat_id, "no_version_results", v=ver))
    if not hits:
        await _show(cq, i18n.t(chat_id, "no_results"),
                    keyboards.list_page(chat_id, section, 0, 1))
        return
    pages = _pages(total, size)
    lines = [f"<b>{i18n.t(chat_id, f'sec_{section}')}</b>\n"]
    ars = await _summaries(chat_id, hits)
    for i, hit in enumerate(hits):
        # Telegram rejects anything past 4,096 characters, so a long page keeps
        # every line short instead of dropping items.
        desc_chars = 160 if size <= 10 else max(40, 3400 // size - 50)
        lines.append(modrinth.item_line(hit, page * size + i + 1, ar=ars[i],
                                        desc_chars=desc_chars))
    # The total is always shown, thousands separated, so a complete section can
    # never look short. The page count is added only while it stays readable.
    total_fmt = f"{total:,}"
    if pages > 999:
        lines.append("\n" + i18n.t(chat_id, "page_of_short", page=page + 1, total=total_fmt))
    else:
        lines.append("\n" + i18n.t(chat_id, "page_of", page=page + 1, pages=f"{pages:,}", total=total_fmt))
    rows = keyboards.items(chat_id, hits, section, page)
    kb = keyboards.list_page(chat_id, section, page, pages)
    kb.inline_keyboard = rows + kb.inline_keyboard
    await _show(cq, "\n".join(lines), kb, preview=True)


async def _similar(proj, project_id, limit=4):
    """Projects in the same category and loader, most downloaded first, so a
    good find leads to its neighbours instead of a dead end."""
    try:
        ptype = proj.get("project_type") or "mod"
        cats = [c for c in (proj.get("categories") or [])[:2]]
        loads = [l for l in (proj.get("loaders") or [])[:1]]
        groups = [[f"project_type:{ptype}"]]
        if cats:
            groups.append([f"categories:{c}" for c in cats])
        if loads:
            groups.append([f"loaders:{l}" for l in loads])
        hits, _ = await modrinth.search_facets(groups, index="downloads", limit=limit + 1)
        if not hits and loads:
            hits, _ = await modrinth.search_facets(groups[:-1], index="downloads", limit=limit + 1)
        return [h for h in hits if h.get("project_id") != project_id][:limit]
    except Exception as e:
        log.info("[sim] failed %s: %s", type(e).__name__, str(e)[:60])
        return []


@router.callback_query(F.data.startswith("item:"))
async def open_item(cq: CallbackQuery):
    _, project_id, section, page = cq.data.split(":")
    chat_id = cq.message.chat.id
    # Answer first: the spinner must stop before any network work, or a cold
    # start makes the button look dead.
    t0 = time.time()
    await _ack(cq)
    ack_ms = (time.time() - t0) * 1000
    try:
        proj = await modrinth.project(project_id)
        if proj:
            vers, sim = await asyncio.gather(
                modrinth.versions(project_id, limit=3),
                _similar(proj, project_id))
        else:
            vers, sim = [], []
    except Exception as e:
        log.info("[item] fetch failed %s: %s", type(e).__name__, str(e)[:80])
        await cq.message.answer(i18n.t(chat_id, "fetch_failed"))
        return
    log.info("[item] ack=%.0fms fetch=%.0fms project=%s",
             ack_ms, (time.time() - t0) * 1000, project_id)
    if not proj:
        await cq.message.answer(i18n.t(chat_id, "no_results"))
        return
    # Everything from Modrinth is escaped: the messages are sent with HTML
    # parse mode, so a stray < or & in a title or description would make
    # Telegram reject the message instead of showing it.
    raw_desc = (proj.get('description') or '').strip()
    ar_desc = ""
    if i18n.lang(chat_id) == "ar":
        try:
            ar_desc = await translate.to_arabic(raw_desc, proj.get("id"))
        except Exception:
            ar_desc = ""
    lines = [f"<b>{html.escape((proj.get('title') or '').strip())}</b>",
             f"<i>{html.escape((ar_desc or raw_desc)[:220])}</i>", ""]
    if proj.get("categories"):
        lines.append("🏷 " + html.escape(", ".join(
            i18n.category(chat_id, c) for c in proj["categories"][:6])))
    lines.append(f"⬇️ {proj.get('downloads', 0):,}")
    for v in vers[:3]:
        gv = html.escape(", ".join(v.get("game_versions", [])[-3:]))
        ld = html.escape(", ".join(mcpack.LOADER_LABEL.get(x.lower(), x)
                                   for x in v.get("loaders", [])))
        lines.append(f"• {html.escape(str(v.get('version_number', '')))} — {gv} — {ld}")
    rows = []
    if vers:
        f = modrinth.primary_file(vers[0])
        if f:
            rows.append([keyboards.InlineKeyboardButton(
                text=i18n.t(chat_id, "send_file"),
                callback_data=f"dl:{project_id}:{section}:{page}", style="success")])
            rows.append([keyboards.InlineKeyboardButton(
                text=i18n.t(chat_id, "download"), url=f["url"])])
    if sim:
        lines.append("")
        lines.append(f"🔁 <b>{i18n.t(chat_id, 'similar')}</b>")
        titles = [(h.get("title") or "").strip() for h in sim]
        cut24 = [t[:24] for t in titles]
        # Two projects can share their first 24 characters; widen only those so
        # the buttons stay distinguishable.
        short = [t[:34] if cut24.count(c) > 1 else c for t, c in zip(titles, cut24)]
        pair = []
        for h, label in zip(sim, short):
            pair.append(keyboards.InlineKeyboardButton(
                text=label,
                callback_data=f"item:{h['project_id']}:{section}:{page}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
    rows.append([keyboards.InlineKeyboardButton(
        text=i18n.t(chat_id, "open_modrinth"),
        url=f"https://modrinth.com/{proj.get('project_type', 'mod')}/{proj.get('slug', '')}")])
    fav = await premium.fav_has(chat_id, "j", project_id)
    rows.append([keyboards.InlineKeyboardButton(
        text=pt.t(chat_id, "pm_fav_del" if fav else "pm_fav_add"),
        callback_data=f"pf:{'del' if fav else 'add'}:j:{project_id}:{section}")])
    rows.append([keyboards.InlineKeyboardButton(
        text=i18n.t(chat_id, "back"), callback_data=f"sec:{section}:{page}")])
    kb = keyboards.InlineKeyboardMarkup(inline_keyboard=rows)
    text = "\n".join(lines)
    icon = proj.get("icon_url")
    if icon:
        try:
            await cq.message.answer_photo(icon, caption=text[:1000], reply_markup=kb)
            try:
                await cq.message.delete()
            except Exception:
                pass
            return
        except Exception:
            pass
    await _show(cq, text, kb, preview=True)


@router.callback_query(F.data == "search:menu")
async def ask_search(cq: CallbackQuery, state: FSMContext):
    await state.set_state(Search.query)
    chat_id = cq.message.chat.id
    await _ack(cq)
    await _show(cq, i18n.t(chat_id, "ask_search"),
                keyboards.list_page(chat_id, "mods", 0, 1))


@router.message(Command("search"))
async def search_cmd(message: Message, state: FSMContext):
    parts = message.text.split(maxsplit=1)
    if len(parts) == 2:
        await run_search(message, parts[1])
    else:
        await state.set_state(Search.query)
        await message.answer(i18n.t(message.chat.id, "ask_search"))


@router.message(Search.query)
async def search_text(message: Message, state: FSMContext):
    await state.clear()
    await run_search(message, (message.text or "").strip())


async def run_search(message: Message, query):
    chat_id = message.chat.id
    if not query:
        return
    ptype = arquery.project_type(query)
    section = arquery.SECTION_NAME.get(ptype, "mods")
    english, translated = arquery.to_query(query)
    if arquery.is_browse(query):
        # "مودات" on its own means "show me mods", not a text to match.
        hits, total = await modrinth.search(ptype, limit=config.PAGE, sort="downloads")
        translated = False
    else:
        hits, total = await modrinth.search(ptype, query=english, limit=config.PAGE)
        if not hits and translated:
            hits, total = await modrinth.search(ptype, query=query, limit=config.PAGE)
    if not hits:
        # Modrinth matches tokens, not spellings: "vienMiner" finds nothing even
        # though VeinMiner exists. Fall back to the names we ship locally.
        cands = fuzzy.suggest(query)
        if not cands:
            await message.answer(i18n.t(chat_id, "no_results"))
            return
        log.info("[fz] miss %r -> %s (%d shown)", query[:40], cands[0]["title"], len(cands))
        sec = arquery.SECTION_NAME.get(cands[0].get("project_type") or "mod", "mods")
        ars = await _summaries(chat_id, cands)
        lines = [f"🤔 <b>{i18n.t(chat_id, 'maybe_you_mean')}</b>\n"]
        for i, c in enumerate(cands):
            lines.append(modrinth.item_line(c, i + 1, ar=ars[i] if i < len(ars) else "",
                                            desc_chars=120))
        rows = keyboards.items(chat_id, cands, sec, 0)
        rows.append([keyboards.InlineKeyboardButton(text=i18n.t(chat_id, "back"),
                                                    callback_data="menu")])
        await message.answer("\n".join(lines),
                             reply_markup=keyboards.InlineKeyboardMarkup(inline_keyboard=rows),
                             disable_web_page_preview=True)
        return
    head = f"🔍 <b>{html.escape(query)}</b> — {i18n.t(chat_id, 'results_n', total=f'{total:,}')}"
    if translated and english != query:
        head += "\n<i>" + i18n.t(chat_id, "search_en", q=html.escape(english)) + "</i>"
    lines = [head + "\n"]
    ars = await _summaries(chat_id, hits)
    for i, hit in enumerate(hits):
        lines.append(modrinth.item_line(hit, i + 1, ar=ars[i]))
    rows = keyboards.items(chat_id, hits, section, 0)
    rows.append([keyboards.InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    await message.answer("\n".join(lines),
                         reply_markup=keyboards.InlineKeyboardMarkup(inline_keyboard=rows),
                         disable_web_page_preview=True)


@router.callback_query(F.data.startswith("dl:"))
async def send_file(cq: CallbackQuery):
    """Send the real file for one mod, with the mod's own filename."""
    _, project_id, section, page = cq.data.split(":")
    chat_id = cq.message.chat.id
    t0 = time.time()
    await _ack(cq)
    ack_ms = (time.time() - t0) * 1000
    try:
        vers = await modrinth.versions(project_id, limit=1)
    except Exception as e:
        log.info("[dl] versions failed %s: %s", type(e).__name__, str(e)[:80])
        await cq.message.answer(i18n.t(chat_id, "fetch_failed"))
        return
    if not vers:
        await cq.message.answer(i18n.t(chat_id, "no_results"))
        return
    version = vers[0]
    f = modrinth.primary_file(version)
    if not f:
        await cq.message.answer(i18n.t(chat_id, "no_results"))
        return
    size = f.get("size") or 0
    if size > 45 * 1024 * 1024:
        await cq.message.answer(i18n.t(chat_id, "too_big", mb=round(size / 1e6)))
        return
    # One short Arabic line so the tap visibly did something, replaced when the
    # file lands instead of leaving a spinner or a dead button.
    progress = await cq.message.answer(i18n.t(chat_id, "sending_file"))
    name = f.get("filename") or os.path.basename(f["url"])
    workdir = os.path.join(config.DATA_DIR, f"dl-{uuid.uuid4().hex}")
    os.makedirs(workdir, exist_ok=True)
    dest = os.path.join(workdir, name)
    try:
        await modrinth.download_file(f["url"], dest)
        proj = await modrinth.project(project_id)
        title = html.escape(str((proj or {}).get("title", ""))[:120])
        gv = html.escape(", ".join(version.get("game_versions", [])[-3:]))
        vnum = html.escape(str(version.get("version_number", ""))[:60])
        caption = f"{title} · {vnum}\n{gv}\n{html.escape(name[:200])}"
        await cq.message.answer_document(FSInputFile(dest, filename=name), caption=caption)
        log.info("[dl] ack=%.0fms total=%.0fms file=%s bytes=%s",
                 ack_ms, (time.time() - t0) * 1000, name, size)
        try:
            await progress.delete()
        except Exception:
            pass
    except Exception as e:
        log.info("[dl] failed %s: %s", type(e).__name__, str(e)[:80])
        try:
            await progress.edit_text(i18n.t(chat_id, "send_failed"))
        except Exception:
            await cq.message.answer(i18n.t(chat_id, "send_failed"))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
