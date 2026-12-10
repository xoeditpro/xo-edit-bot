"""Inline keyboards. Every button does something real."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import i18n
import prefs

MENU_ORDER = ["mods", "modpacks", "resourcepacks", "shaders", "datapacks",
              "maps", "skins", "addons"]


BEDROCK_ROWS = [("addons", "addons"), ("maps", "maps"), ("skins", "skins"),
               ("texturepacks", "texturepacks"), ("scripts", "scripts")]


def main_menu(chat_id):
    if prefs.edition(chat_id) == "bedrock":
        rows = []
        for i, (section, key) in enumerate(BEDROCK_ROWS):
            rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "sec_" + key),
                                              callback_data=f"bsec:{section}:0",
                                              style="primary" if i % 2 == 0 else "success")])
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "server_ready"),
                                          callback_data="server", style="primary"),
                     InlineKeyboardButton(text=i18n.t(chat_id, "donate"),
                                          callback_data="donate", style="primary")])
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "search"),
                                          callback_data="search:menu", style="primary"),
                     InlineKeyboardButton(text="🌐 AR/EN", callback_data="lang:toggle")])
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "my_choice"),
                                          callback_data="onb:start")])
        return InlineKeyboardMarkup(inline_keyboard=rows)
    return _java_menu(chat_id)


def _java_menu(chat_id):
    rows = []
    # Telegram allows three button colours; alternating blue and green keeps the
    # menu from reading as one flat block. Red stays for cancel and delete only.
    for i, key in enumerate(MENU_ORDER):
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, f"sec_{key}"),
                                          callback_data=f"sec:{key}:0",
                                          style="primary" if i % 2 == 0 else "success")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "server_ready"),
                                      callback_data="srv:start", style="primary"),
                 InlineKeyboardButton(text=i18n.t(chat_id, "donate"),
                                      callback_data="donate", style="primary")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "search"),
                                      callback_data="search:menu", style="primary"),
                 InlineKeyboardButton(text="🌐 AR/EN", callback_data="lang:toggle")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "my_choice"), callback_data="onb:start")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def editions(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "ed_java"), callback_data="onb:java",
                              style="primary")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "ed_bedrock"), callback_data="onb:bedrock",
                              style="success")],
    ])


def versions(chat_id, vers):
    rows = [[InlineKeyboardButton(text=v, callback_data=f"onb:v:{v}")] for v in vers]
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def bedrock_soon(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "ed_java"), callback_data="onb:java",
                              style="primary")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")],
    ])


def list_page(chat_id, section, page, pages):
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "prev"),
                                        callback_data=f"sec:{section}:{page - 1}"))
    if page + 1 < pages:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "next"),
                                        callback_data=f"sec:{section}:{page + 1}"))
    rows = [[InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")]]
    if section == "modpacks":
        rows.insert(0, [InlineKeyboardButton(text=i18n.t(chat_id, "build_pack"), callback_data="pack:start")])
    if nav:
        rows.insert(0, nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


# One plain emoji per section, so a list stays scannable. Plain emoji render
# for everyone; custom emoji ids would need Premium or a Fragment username.
SECTION_EMOJI = {
    "mods": "⛏️",
    "resourcepacks": "🧰",
    "shaders": "✨",
    "datapacks": "🗺️",
    "modpacks": "📦",
    "addons": "🐉",
    "skins": "🧍",
    "maps": "🧭",
}


def items(chat_id, hits, section, page):
    """Item buttons carry one emoji and a title shortened to keep the width the
    same as before the emoji was added."""
    emoji = SECTION_EMOJI.get(section, "")
    prefix = f"{emoji} " if emoji else ""
    rows = []
    for hit in hits:
        rows.append([InlineKeyboardButton(
            text=f"{prefix}{hit.get('title', '')[:40]}",
            callback_data=f"item:{hit['project_id']}:{section}:{page}")])
    return rows
