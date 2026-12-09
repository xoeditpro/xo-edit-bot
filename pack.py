"""The modpack builder, kept from the working bot and reachable inside Modpacks."""
import asyncio

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

import bot as engine          # the proven pack engine (Modrinth + jar upload)
import i18n

router = Router()


def _kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=b["text"], callback_data=b["callback_data"]) for b in row]
        for row in rows])


@router.callback_query(F.data == "pack:start")
async def ask_platform(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    await cq.message.edit_text(
        i18n.t(chat_id, "ask_platform"),
        reply_markup=_kb([[{"text": i18n.t(chat_id, "java"), "callback_data": "p:java"}],
                          [{"text": i18n.t(chat_id, "bedrock"), "callback_data": "p:bedrock"}]]))
    await cq.answer()


@router.callback_query(F.data == "p:bedrock")
async def bedrock(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    bot_state = engine.STATE.pop(chat_id, None)
    assert bot_state is None or True
    await cq.message.edit_text(i18n.t(chat_id, "bedrock_soon"),
                               reply_markup=_kb([[{"text": i18n.t(chat_id, "java"), "callback_data": "p:java"}]]))
    await cq.answer()


@router.callback_query(F.data == "p:java")
async def java(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    engine.STATE[chat_id] = {"step": "version"}
    await cq.message.edit_text(i18n.t(chat_id, "ask_version"), reply_markup=_kb(engine.kb_versions()))
    await cq.answer()


@router.callback_query(F.data.startswith("v:"))
async def pick_version(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    value = cq.data[2:]
    if value == "other":
        engine.STATE[chat_id] = {"step": "version_text"}
        await cq.message.edit_text("اكتب رقم النسخة (مثال: 1.20.1):")
        await cq.answer()
        return
    engine.STATE[chat_id] = {"step": "loader", "version": value}
    await cq.message.edit_text(i18n.t(chat_id, "ask_loader", v=value),
                               reply_markup=_kb(engine.kb_loaders(value)))
    await cq.answer()


@router.callback_query(F.data.startswith("l:"))
async def pick_loader(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    state = engine.STATE.get(chat_id) or {}
    if not state.get("version"):
        await cq.answer("نبدأ من الأول", show_alert=True)
        return
    engine.STATE[chat_id] = {"step": "style", "version": state["version"], "loader": cq.data[2:]}
    await cq.message.edit_text(i18n.t(chat_id, "ask_style"), reply_markup=_kb(engine.kb_styles()))
    await cq.answer()


@router.callback_query(F.data.startswith("k:"))
async def pick_style(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    state = engine.STATE.get(chat_id) or {}
    if not state.get("version") or not state.get("loader"):
        await cq.answer("نبدأ من الأول", show_alert=True)
        return
    style = cq.data[2:]
    engine.STATE[chat_id] = {"step": "building", "version": state["version"],
                             "loader": state["loader"], "style": style}
    await cq.message.edit_text("⏳ بجهز الباك...")
    await cq.answer()
    # the engine speaks the Bot API directly and uploads the jars itself
    asyncio.create_task(asyncio.to_thread(
        engine.build_and_send, chat_id, state["version"], state["loader"], style))
