"""Section browsing, paging, item pages and search, all backed by Modrinth."""
import math
import os
import shutil
import uuid

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message

import config
import i18n
import keyboards
import modrinth

router = Router()

EMPTY = {"maps": "empty_maps", "skins": "empty_skins", "addons": "addons"}


class Search(StatesGroup):
    query = State()


def _pages(total, per):
    return max(1, math.ceil(total / per))


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(i18n.t(message.chat.id, "welcome"))
    await message.answer(i18n.t(message.chat.id, "menu"), reply_markup=keyboards.main_menu(message.chat.id))


@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(i18n.t(message.chat.id, "menu"), reply_markup=keyboards.main_menu(message.chat.id))


@router.callback_query(F.data == "menu")
async def back_to_menu(cq: CallbackQuery):
    await cq.message.edit_text(i18n.t(cq.message.chat.id, "menu"),
                               reply_markup=keyboards.main_menu(cq.message.chat.id))
    await cq.answer()


@router.callback_query(F.data == "lang:toggle")
async def toggle_lang(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    i18n.USER_LANG[chat_id] = "en" if i18n.lang(chat_id) == "ar" else "ar"
    await cq.message.edit_text(i18n.t(chat_id, "menu"), reply_markup=keyboards.main_menu(chat_id))
    await cq.answer(i18n.t(chat_id, "lang_switched"))


@router.callback_query(F.data.startswith("sec:"))
async def open_section(cq: CallbackQuery):
    _, section, page = cq.data.split(":")
    page = int(page)
    chat_id = cq.message.chat.id
    if section in EMPTY:
        await cq.message.edit_text(i18n.t(chat_id, EMPTY[section]),
                                   reply_markup=keyboards.list_page(chat_id, section, 0, 1))
        await cq.answer()
        return
    project_type = modrinth.SECTIONS[section]
    await cq.answer(i18n.t(chat_id, "building"))
    hits, total = await modrinth.search(project_type, offset=page * 6, limit=6)
    if not hits:
        await cq.message.edit_text(i18n.t(chat_id, "no_results"),
                                   reply_markup=keyboards.list_page(chat_id, section, 0, 1))
        return
    pages = _pages(total, 6)
    lines = [f"<b>{i18n.t(chat_id, f'sec_{section}')}</b>\n"]
    for i, hit in enumerate(hits):
        lines.append(modrinth.item_line(hit, page * 6 + i + 1))
    lines.append("\n" + i18n.t(chat_id, "page_of", page=page + 1, pages=pages, total=total))
    rows = keyboards.items(chat_id, hits, section, page)
    kb = keyboards.list_page(chat_id, section, page, pages)
    kb.inline_keyboard = rows + kb.inline_keyboard
    await cq.message.edit_text("\n".join(lines), reply_markup=kb, disable_web_page_preview=True)


@router.callback_query(F.data.startswith("item:"))
async def open_item(cq: CallbackQuery):
    _, project_id, section, page = cq.data.split(":")
    chat_id = cq.message.chat.id
    proj = await modrinth.project(project_id)
    if not proj:
        await cq.answer(i18n.t(chat_id, "no_results"), show_alert=True)
        return
    vers = await modrinth.versions(project_id, limit=3)
    lines = [f"<b>{proj.get('title', '')}</b>",
             f"<i>{(proj.get('description') or '')[:220]}</i>", ""]
    if proj.get("categories"):
        lines.append("🏷 " + ", ".join(proj["categories"][:6]))
    lines.append(f"⬇️ {proj.get('downloads', 0):,}")
    for v in vers[:3]:
        gv = ", ".join(v.get("game_versions", [])[-3:])
        ld = ", ".join(v.get("loaders", []))
        lines.append(f"• {v.get('version_number', '')} — {gv} — {ld}")
    rows = []
    if vers:
        f = modrinth.primary_file(vers[0])
        if f:
            rows.append([keyboards.InlineKeyboardButton(
                text=i18n.t(chat_id, "send_file"),
                callback_data=f"dl:{project_id}:{section}:{page}")])
            rows.append([keyboards.InlineKeyboardButton(
                text=i18n.t(chat_id, "download"), url=f["url"])])
    rows.append([keyboards.InlineKeyboardButton(
        text=i18n.t(chat_id, "open_modrinth"),
        url=f"https://modrinth.com/{proj.get('project_type', 'mod')}/{proj.get('slug', '')}")])
    rows.append([keyboards.InlineKeyboardButton(
        text=i18n.t(chat_id, "back"), callback_data=f"sec:{section}:{page}")])
    kb = keyboards.InlineKeyboardMarkup(inline_keyboard=rows)
    text = "\n".join(lines)
    icon = proj.get("icon_url")
    if icon:
        try:
            await cq.message.answer_photo(icon, caption=text[:1000], reply_markup=kb)
            await cq.message.delete()
        except Exception:
            await cq.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    else:
        await cq.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    await cq.answer()


@router.callback_query(F.data == "search:menu")
async def ask_search(cq: CallbackQuery, state: FSMContext):
    await state.set_state(Search.query)
    await cq.message.edit_text(i18n.t(cq.message.chat.id, "ask_search"),
                               reply_markup=keyboards.list_page(cq.message.chat.id, "mods", 0, 1))
    await cq.answer()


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
    hits, total = await modrinth.search("mod", query=query, limit=6)
    if not hits:
        await message.answer(i18n.t(chat_id, "no_results"))
        return
    lines = [f"🔍 <b>{query}</b> — {total} {i18n.t(chat_id, 'page_of', page=1, pages=1, total=total)}\n"]
    for i, hit in enumerate(hits):
        lines.append(modrinth.item_line(hit, i + 1))
    rows = keyboards.items(chat_id, hits, "mods", 0)
    rows.append([keyboards.InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    await message.answer("\n".join(lines),
                         reply_markup=keyboards.InlineKeyboardMarkup(inline_keyboard=rows),
                         disable_web_page_preview=True)


@router.callback_query(F.data.startswith("dl:"))
async def send_file(cq: CallbackQuery):
    """Send the real file for one mod, with the mod's own filename."""
    _, project_id, section, page = cq.data.split(":")
    chat_id = cq.message.chat.id
    vers = await modrinth.versions(project_id, limit=1)
    if not vers:
        await cq.answer(i18n.t(chat_id, "no_results"), show_alert=True)
        return
    version = vers[0]
    f = modrinth.primary_file(version)
    if not f:
        await cq.answer(i18n.t(chat_id, "no_results"), show_alert=True)
        return
    size = f.get("size") or 0
    if size > 45 * 1024 * 1024:
        await cq.answer(i18n.t(chat_id, "too_big", mb=round(size / 1e6)), show_alert=True)
        return
    await cq.answer(i18n.t(chat_id, "sending_file"))
    name = f.get("filename") or os.path.basename(f["url"])
    workdir = os.path.join(config.DATA_DIR, f"dl-{uuid.uuid4().hex}")
    os.makedirs(workdir, exist_ok=True)
    dest = os.path.join(workdir, name)
    try:
        await modrinth.download_file(f["url"], dest)
        proj = await modrinth.project(project_id)
        title = (proj or {}).get("title", "")
        gv = ", ".join(version.get("game_versions", [])[-3:])
        caption = f"{title} · {version.get('version_number', '')}\n{gv}\n{name}"
        await cq.message.answer_document(FSInputFile(dest, filename=name), caption=caption[:900])
    except Exception:
        await cq.message.answer(i18n.t(chat_id, "send_failed"))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
