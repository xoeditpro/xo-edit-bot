"""First run: edition, then version, then the library filtered to that choice."""
import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

import curseforge
import i18n
import keyboards
import modrinth
import prefs

log = logging.getLogger("craftmods.onboard")
router = Router()

# Newest Java releases Modrinth actually knows about, fetched once per process.
_versions = []


async def java_versions(limit=8):
    global _versions
    if not _versions:
        try:
            _versions = await modrinth.game_versions()
        except Exception as e:
            log.info("[onb] versions failed %s", type(e).__name__)
            _versions = []
    return _versions[:limit]


async def begin(message: Message, chat_id):
    log.info("[onb] ask edition chat=%s", chat_id)
    await message.answer(i18n.t(chat_id, "choose_edition"),
                         reply_markup=keyboards.editions(chat_id))


async def _show(cq, text, kb):
    try:
        await cq.message.edit_text(text, reply_markup=kb)
    except Exception:
        await cq.bot.send_message(cq.message.chat.id, text, reply_markup=kb)


@router.callback_query(F.data == "onb:start")
async def pick_edition(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    try:
        await cq.answer()
    except Exception:
        pass
    p = prefs.get(chat_id)
    head = ""
    if p.get("edition"):
        ed = i18n.t(chat_id, "ed_bedrock" if p["edition"] == "bedrock" else "ed_java")
        head = i18n.t(chat_id, "current_choice", ed=ed, v=p.get("version") or "")
    await _show(cq, head + i18n.t(chat_id, "choose_edition"),
                keyboards.editions(chat_id))


@router.callback_query(F.data == "onb:java")
async def pick_java(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    try:
        await cq.answer()
    except Exception:
        pass
    await prefs.set_choice(chat_id, edition="java")
    log.info("[onb] edition=java chat=%s", chat_id)
    vers = await java_versions()
    log.info("[onb] versions offered chat=%s n=%s newest=%s", chat_id, len(vers),
             vers[0] if vers else "-")
    if not vers:
        await _show(cq, i18n.t(chat_id, "fetch_failed"), keyboards.editions(chat_id))
        return
    await _show(cq, i18n.t(chat_id, "choose_version"), keyboards.versions(chat_id, vers))


@router.callback_query(F.data == "onb:bedrock")
async def pick_bedrock(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    try:
        await cq.answer()
    except Exception:
        pass
    await prefs.set_choice(chat_id, edition="bedrock")
    if not curseforge.enabled():
        # Only a genuinely missing key can keep Bedrock closed, and it says so.
        log.info("[onb] edition=bedrock chat=%s but CF_API_KEY is not set", chat_id)
        await _show(cq, i18n.t(chat_id, "bedrock_unavailable"), keyboards.editions(chat_id))
        return
    log.info("[onb] edition=bedrock chat=%s -> bedrock menu", chat_id)
    await _show(cq, i18n.t(chat_id, "bedrock_menu"), keyboards.main_menu(chat_id))


@router.callback_query(F.data.startswith("onb:v:"))
async def pick_version(cq: CallbackQuery):
    chat_id = cq.message.chat.id
    version = cq.data.split(":", 2)[2]
    try:
        await cq.answer(i18n.t(chat_id, "version_set", v=version))
    except Exception:
        pass
    await prefs.set_choice(chat_id, edition="java", version=version)
    log.info("[onb] version=%s chat=%s", version, chat_id)
    await _show(cq, i18n.t(chat_id, "menu"), keyboards.main_menu(chat_id))
