"""Inline keyboards. Every button does something real."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config
import i18n
import premium_text as pt
import prefs
import tickets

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
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "tk_menu_button"),
                                          callback_data="tkm:open")])
        rows.append([InlineKeyboardButton(text=pt.t(chat_id, "pm_menu"),
                                          callback_data="pm:home", style="success")])
        rows.append([InlineKeyboardButton(text=pt.t(chat_id, "pm_fav"),
                                          callback_data="pm:fav")])
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "my_choice"),
                                          callback_data="onb:start")])
        if int(chat_id) == int(config.ADMIN_ID):
            rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "adm_panel_button"),
                                              callback_data="adm:panel")])
            rows.append([InlineKeyboardButton(text="👑 إدارة الاشتراكات",
                                              callback_data="pma:panel")])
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
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "tk_menu_button"),
                                      callback_data="tkm:open")])
    rows.append([InlineKeyboardButton(text=pt.t(chat_id, "pm_menu"),
                                      callback_data="pm:home", style="success")])
    rows.append([InlineKeyboardButton(text=pt.t(chat_id, "pm_fav"), callback_data="pm:fav")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "my_choice"), callback_data="onb:start")])
    if int(chat_id) == int(config.ADMIN_ID):
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "adm_panel_button"),
                                          callback_data="adm:panel")])
        rows.append([InlineKeyboardButton(text="👑 إدارة الاشتراكات", callback_data="pma:panel")])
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


# ------------------------------------------------------------------ tickets
# User side. Every callback is short: Telegram caps callback_data at 64 bytes.

def back_to_menu(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")]])


def ticket_kinds(chat_id):
    rows = []
    for i, kind in enumerate(tickets.KIND_ORDER):
        rows.append([InlineKeyboardButton(
            text=i18n.t(chat_id, tickets.KIND_KEY[kind]),
            callback_data="tkm:new:%s" % kind,
            style="primary" if i % 2 == 0 else "success")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "tk_mine"), callback_data="tkm:mine")])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def ticket_cancel(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_cancel"), callback_data="tkm:cancel",
                              style="danger")]])


def ticket_attach(chat_id, n):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_continue"), callback_data="tkm:done",
                              style="success")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_cancel"), callback_data="tkm:cancel",
                              style="danger")],
    ])


def ticket_summary(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_send"), callback_data="tkm:send",
                              style="success")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_edit"), callback_data="tkm:edit")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_cancel"), callback_data="tkm:cancel",
                              style="danger")],
    ])


def ticket_sent(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_mine"), callback_data="tkm:mine",
                              style="primary")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")],
    ])


def my_tickets(chat_id, rows):
    out = []
    for r in rows:
        status = tickets.STATUS.get(r["status"], r["status"])
        emoji = tickets.KIND_EMOJI.get(r["kind"], "🎫")
        out.append([InlineKeyboardButton(
            text="#%s %s %s · %s" % (r["id"], emoji, status, tickets.local_date(r["created_at"])),
            callback_data="tkmine:%s" % r["id"])])
    out.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=out)


# ------------------------------------------------------------------ admin side

def admin_panel(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_all"), callback_data="adm:list:all:0",
                              style="primary"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_new"), callback_data="adm:list:new:0")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_review"),
                              callback_data="adm:list:review:0"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_working"),
                              callback_data="adm:list:working:0")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_solved"),
                              callback_data="adm:list:solved:0"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_v_rejected"),
                              callback_data="adm:list:rejected:0")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_kinds_button"), callback_data="adm:kindmenu")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_search_id"), callback_data="adm:searchid"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_search_user"),
                              callback_data="adm:searchuser")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_stats_button"), callback_data="adm:stats"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_blocked_button"), callback_data="adm:blocked")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="menu")],
    ])


def admin_kinds(chat_id):
    rows = []
    for kind in tickets.KIND_ORDER:
        rows.append([InlineKeyboardButton(text=i18n.t(chat_id, tickets.KIND_KEY[kind]),
                                          callback_data="adm:list:k%s:0" % kind)])
    rows.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="adm:panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_back(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_panel_button"), callback_data="adm:panel")]])


def admin_list(chat_id, rows, view, page, total):
    out = []
    for r in rows:
        status = tickets.ADMIN_STATUS.get(r["status"], r["status"])
        emoji = tickets.KIND_EMOJI.get(r["kind"], "🎫")
        out.append([InlineKeyboardButton(
            text="#%s %s %s · %s" % (r["id"], emoji, status, tickets.local_date(r["created_at"])),
            callback_data="adm:view:%s" % r["id"])])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "prev"),
                                        callback_data="adm:list:%s:%d" % (view, page - 1)))
    if (page + 1) * config.TICKET_PAGE < total:
        nav.append(InlineKeyboardButton(text=i18n.t(chat_id, "next"),
                                        callback_data="adm:list:%s:%d" % (view, page + 1)))
    if nav:
        out.append(nav)
    out.append([InlineKeyboardButton(text=i18n.t(chat_id, "adm_order_button"),
                                     callback_data="adm:order:%s:%d" % (view, page))])
    out.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="adm:panel")])
    return InlineKeyboardMarkup(inline_keyboard=out)


def admin_ticket(chat_id, row):
    tid = row["id"]
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_accept"),
                              callback_data="tka:st:%s:working" % tid, style="success"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_review"),
                              callback_data="tka:st:%s:review" % tid)],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_solved"),
                              callback_data="tka:st:%s:solved" % tid, style="success"),
         InlineKeyboardButton(text=i18n.t(chat_id, "adm_reject"),
                              callback_data="tka:st:%s:rejected" % tid, style="danger")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_reply"),
                              callback_data="tka:reply:%s" % tid, style="primary")],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_note"),
                              callback_data="tka:note:%s" % tid)],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_block_button"),
                              callback_data="tka:block:%s" % tid, style="danger")],
    ])


def admin_blocked(chat_id, rows):
    out = []
    for r in rows[:20]:
        out.append([InlineKeyboardButton(
            text=i18n.t(chat_id, "adm_unblock_button", uid=r["user_id"]),
            callback_data="adm:unblock:%s" % r["user_id"])])
    out.append([InlineKeyboardButton(text=i18n.t(chat_id, "back"), callback_data="adm:panel")])
    return InlineKeyboardMarkup(inline_keyboard=out)


def admin_cancel(chat_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "tk_cancel"), callback_data="adm:cancel",
                              style="danger")]])


def admin_after_reply(chat_id, tid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_reply_again"),
                              callback_data="tka:reply:%s" % tid)],
        [InlineKeyboardButton(text=i18n.t(chat_id, "adm_panel_button"),
                              callback_data="adm:panel")],
    ])
