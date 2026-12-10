"""Inline keyboards. Every button does something real."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import i18n

MENU_ORDER = ["mods", "modpacks", "resourcepacks", "shaders", "datapacks",
              "maps", "skins", "addons"]


def main_menu(chat_id):
    rows = []
    for key in MENU_ORDER:
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, f"sec_{key}"),
                                          callback_data=f"sec:{key}:0", style="primary")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "server_ready"),
                                      callback_data="srv:start", style="primary"),
                 InlineKeyboardButton(text=i18n.t(chat_id, "donate"),
                                      callback_data="donate", style="primary")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "search"),
                                      callback_data="search:menu", style="primary"),
                 InlineKeyboardButton(text="🌐 AR/EN", callback_data="lang:toggle")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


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


def items(chat_id, hits, section, page):
    rows = []
    for i, hit in enumerate(hits):
        rows.append([InlineKeyboardButton(
            text=f"{hit.get('title', '')[:48]}",
            callback_data=f"item:{hit['project_id']}:{section}:{page}")])
    return rows
