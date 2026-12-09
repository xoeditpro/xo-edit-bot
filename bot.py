#!/usr/bin/env python3
"""CraftMods - a Telegram bot that builds a Minecraft modpack and sends the real .jar files.

A user picks a Minecraft version, a mod loader and a pack style; the bot searches
Modrinth, resolves required dependencies, downloads every jar, checks it against
the sha1 Modrinth publishes, and uploads the files to the chat as documents.
It also explains how to put the same mods on an Aternos server by hand.

Standard library only. Token and webhook settings come from the environment.
"""
import json
import os
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

import mcpack

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_BASE = (os.environ.get("TELEGRAM_API_BASE") or "https://api.telegram.org").rstrip("/")
API = f"{API_BASE}/bot{TOKEN}"
PORT = int(os.environ.get("PORT", "8080"))
WEBHOOK_URL = (os.environ.get("WEBHOOK_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "craftmods-hook").strip()
DATA = os.environ.get("DATA_DIR", "/tmp/craftmods")

VERSIONS = ["1.21.4", "1.21.1", "1.20.1", "1.20.4", "1.19.2", "1.18.2", "1.16.5"]
LOADERS = [("forge", "Forge"), ("fabric", "Fabric"), ("neoforge", "NeoForge")]
STYLE_ORDER = ["tech", "building", "horror", "cars", "magic", "adventure", "optimization"]
STYLE_EMOJI = {"tech": "🏭", "building": "🏗", "horror": "👻", "cars": "🚗",
               "magic": "🔮", "adventure": "🧭", "optimization": "⚡"}

HELLO = ("أهلاً بيك في CraftMods 🧱\n\n"
         "اختار نسخة اللعبة، وبعدين نوع الباك ونسخة ماينكرافت، وأنا أجهزلك المودات "
         "وأبعتهالك ملفات .jar جاهزة تحطها في فولدر mods.")
ASK_PLATFORM = "نسخة اللعبة إيه؟"
BEDROCK_SOON = ("البيدروك مش متاح في البوت لسه 🙏\n"
                "دلوقتي بجهز مودات نسخة Java بس (ملفات .jar).\n"
                "لو بتلعب Java اضغط تحت وأنا أبدأ.")
ASK_VERSION = "اختار نسخة ماينكرافت:"
ASK_LOADER = "تمام، ماينكرافت {v}.\nاختار اللودر اللي بتستخدمه:"
ASK_STYLE = "آخر خطوة: نوع الباك؟"
NO_COMBO = ("مفيش مودات كفاية للكومبو ده 😕\n"
            "جرّب لودر تاني لنفس النسخة {v}:")
HELP = ("CraftMods بيبني باك مودات وينزّلهولك ملفات .jar.\n\n"
        "/start باك جديد\n"
        "/help المساعدة\n\n"
        "المودات كلها من Modrinth، ومتطابقة مع نسخة ماينكرافت واللودر اللي تختارهم.")

ATERNOS = (
    "خطوات التشغيل على Aternos (يدوي، مفيش أتمتة):\n\n"
    "1) ادخل aternos.org واعمل سيرفر Java Edition جديد (أو افتح سيرفرك).\n"
    "2) من صفحة Software اختار نفس اللودر {loader} ونسخة ماينكرافت {v} بالظبط، واضغط Install.\n"
    "3) من صفحة Content → Mods ابحث عن كل مود بالاسم اللي في الملفات اللي بعتهالك، واضغط Install.\n"
    "   • لو ظهرت نافذة Dependencies سيب المطلوب (Required) متعّلَم واضغط Install.\n"
    "   • Aternos بينزّل أحدث نسخة متوافقة؛ لو النسخة مختلفة عن اللي بعتهالك، افتح قائمة نسخ المود "
    "واختار نفس الرقم اللي في اسم الملف.\n"
    "4) بعد ما تخلص كل المودات اعمل Restart للسيرفر.\n\n"
    "على جهازك:\n"
    "5) نزّل نفس اللودر {loader} لنفس نسخة {v}، وحط ملفات .jar اللي بعتهالك في فولدر mods جوه .minecraft "
    "(أسهل طريقة بـ Modrinth App أو Prism Launcher).\n"
    "6) افتح ماينكرافت وادخل السيرفر."
)

ATERNOS_NOTES = (
    "ملاحظات مهمة:\n"
    "• Aternos مش بيسمح برفع مودات مش موجودة في مكتبته. كل المودات اللي بعتهالك من Modrinth، "
    "فالأغلب هتلاقيها هناك بالاسم. لو مود مش موجود عنده، مش هينفع على Aternos المجاني "
    "(exaroton بيسمح برفع أي ملف).\n"
    "• نسخة المود على السيرفر لازم تكون نفس نسخة الكلاينت، وإلا الدخول هيفشل.\n"
    "• لو السيرفر عمل كراش بعد الإضافة، شيل آخر مود ضفته وجرّب تاني."
)

os.makedirs(DATA, exist_ok=True)
STATE = {}                      # chat_id -> {"step": ..., "version": ..., "loader": ...}
LOCKS = {}
STATE_LOCK = threading.Lock()


def log(*a, **kw):
    print(*a, flush=True)


# ---------- telegram ----------
def api(method, files=None, timeout=180, **params):
    if files:
        boundary = "----craftmods%d" % int(time.time() * 1000)
        body = b""
        for k, v in params.items():
            if v is None:
                continue
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n"
                     f"{v}\r\n").encode()
        for k, (fname, data) in files.items():
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; "
                     f"filename=\"{fname}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
            body += data + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(f"{API}/{method}", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (dict, list)) else v)
                                       for k, v in params.items() if v is not None}).encode()
        req = urllib.request.Request(f"{API}/{method}", data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        payload = e.read().decode(errors="replace")
        if e.code == 429:
            wait = 3
            try:
                wait = int(json.loads(payload)["parameters"]["retry_after"]) + 1
            except Exception:
                pass
            log(f"[api] 429 on {method}, waiting {wait}s", flush=True)
            time.sleep(wait)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        raise RuntimeError(f"{method} {e.code}: {payload[:300]}")


def say(chat_id, text, keyboard=None):
    extra = {}
    if keyboard:
        extra["reply_markup"] = {"inline_keyboard": keyboard}
    return api("sendMessage", chat_id=chat_id, text=text, disable_web_page_preview=True, **extra)


def edit(chat_id, message_id, text, attempts=3):
    last = None
    for i in range(attempts):
        try:
            api("editMessageText", chat_id=chat_id, message_id=message_id, text=text,
                disable_web_page_preview=True)
            return True
        except Exception as e:
            last = e
            log(f"[edit] attempt {i + 1}: {e}", flush=True)
            if i < attempts - 1:
                time.sleep(2 * (i + 1))
    log(f"[edit] gave up: {last}", flush=True)
    return False


def send_jar(chat_id, path, caption, attempts=3):
    last = None
    for i in range(attempts):
        try:
            with open(path, "rb") as f:
                data = f.read()
            api("sendDocument", files={"document": (os.path.basename(path), data)},
                chat_id=chat_id, caption=caption, timeout=600)
            return True
        except Exception as e:
            last = e
            log(f"[out] {os.path.basename(path)} attempt {i + 1}: {e}", flush=True)
            if i < attempts - 1:
                time.sleep(3 * (i + 1))
    log(f"[out] gave up on {path}: {last}", flush=True)
    return False


# ---------- keyboards ----------
def kb_platform():
    return [[{"text": "☕ Java Edition", "callback_data": "p:java"}],
            [{"text": "📱 Bedrock", "callback_data": "p:bedrock"}]]


def kb_versions():
    rows, row = [], []
    for v in VERSIONS:
        row.append({"text": v, "callback_data": f"v:{v}"})
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "✍️ نسخة تانية", "callback_data": "v:other"}])
    return rows


def _ver_tuple(v):
    parts = []
    for bit in v.split("."):
        digits = "".join(c for c in bit if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def kb_loaders(version=""):
    """NeoForge starts at 1.20.1, so don't offer it below that."""
    options = [(k, label) for k, label in LOADERS
               if k != "neoforge" or not version or _ver_tuple(version) >= (1, 20, 1)]
    return [[{"text": label, "callback_data": f"l:{key}"} for key, label in options]]


def kb_styles():
    rows, row = [], []
    for s in STYLE_ORDER:
        row.append({"text": f"{STYLE_EMOJI[s]} {mcpack.STYLES[s]['ar']}", "callback_data": f"k:{s}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


# ---------- pack flow ----------
def lock_for(chat_id):
    with STATE_LOCK:
        return LOCKS.setdefault(chat_id, threading.Lock())


def build_and_send(chat_id, version, loader, style):
    lock = lock_for(chat_id)
    if not lock.acquire(blocking=False):
        say(chat_id, "في باك شغال بالفعل، استنى يخلص ⏳")
        return
    workdir = os.path.join(DATA, f"pack-{chat_id}-{int(time.time())}")
    style_ar = mcpack.STYLES[style]["ar"]
    loader_ar = mcpack.LOADER_LABEL.get(loader, loader)
    try:
        msg = say(chat_id, f"بجمع مودات {style_ar} لنسخة {version} على {loader_ar}... ⏳")
        msg_id = msg["result"]["message_id"]
        picks = mcpack.build_pack(version, loader, style, want=10)
        edit(chat_id, msg_id, f"نزّلت {len(picks)} مود، بجهز الملفات... ⏳")
        pack = mcpack.download_pack(picks, workdir)
        total_mb = sum(p["bytes"] for p in pack) / 1e6
        edit(chat_id, msg_id,
             f"الباك جاهز: {len(pack)} مود {style_ar} لنسخة {version} على {loader_ar} "
             f"({total_mb:.0f} ميجا) 🎉\nهبعتلك الملفات دلوقتي، واحد ورا التاني 👇")
        sent = 0
        for i, entry in enumerate(pack, 1):
            caption = f"{i}/{len(pack)} · {entry['title']}"
            if entry.get("dependency"):
                caption += " (مطلوب)"
            if send_jar(chat_id, entry["path"], caption):
                sent += 1
            time.sleep(1.2)          # stay well inside the per-chat rate limit
        if sent < len(pack):
            say(chat_id, f"بعتهالك {sent} من {len(pack)} ملف. الباقي فشل في الرفع، ابعت /start وجرب تاني.")
        say(chat_id, ATERNOS.format(v=version, loader=loader_ar))
        say(chat_id, ATERNOS_NOTES)
        say(chat_id, "خلصت ✅\nحط كل الملفات اللي فوق في فولدر mods.\nلو عايز باك تاني اكتب /start")
        log(f"[pack] chat={chat_id} {style} {version} {loader} -> {sent} files, {total_mb:.1f} MB", flush=True)
    except mcpack.PackError as e:
        log(f"[pack] {e}", flush=True)
        say(chat_id, NO_COMBO.format(v=version), keyboard=kb_loaders(version))
    except Exception:
        traceback.print_exc()
        say(chat_id, "حصلت مشكلة وأنا بجهز الباك 😞\nابعت /start وجرب تاني.")
    finally:
        for entry in locals().get("pack", []):
            try:
                os.remove(entry["path"])
            except Exception:
                pass
        lock.release()


# ---------- updates ----------
def handle_update(update):
    if "callback_query" in update:
        handle_callback(update["callback_query"])
        return
    message = update.get("message") or update.get("edited_message")
    if not message:
        return
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    log(f"[in] text chat={chat_id} {text[:60]!r}", flush=True)

    if text.startswith("/start") or text.startswith("/pack"):
        STATE[chat_id] = {"step": "platform"}
        say(chat_id, HELLO)
        say(chat_id, ASK_PLATFORM, keyboard=kb_platform())
        return
    if text.startswith("/help"):
        say(chat_id, HELP)
        return

    state = STATE.get(chat_id)
    if state and state.get("step") == "version_text":
        version = text.lstrip("v").strip()
        if not any(c.isdigit() for c in version):
            say(chat_id, "مش فاهم النسخة 🤔 اكتبها كده: 1.20.1")
            return
        STATE[chat_id] = {"step": "loader", "version": version}
        say(chat_id, ASK_LOADER.format(v=version), keyboard=kb_loaders(version))
        return

    STATE[chat_id] = {"step": "platform"}
    say(chat_id, ASK_PLATFORM, keyboard=kb_platform())


def handle_callback(cq):
    chat_id = cq["message"]["chat"]["id"]
    message_id = cq["message"]["message_id"]
    data = cq.get("data", "")
    log(f"[in] tap chat={chat_id} {data}", flush=True)
    try:
        api("answerCallbackQuery", callback_query_id=cq["id"])
    except Exception:
        pass
    state = STATE.setdefault(chat_id, {})

    if data == "p:bedrock":
        STATE.pop(chat_id, None)
        edit(chat_id, message_id, "Bedrock")
        say(chat_id, BEDROCK_SOON, keyboard=[[{"text": "☕ Java Edition", "callback_data": "p:java"}]])
        return

    if data == "p:java":
        STATE[chat_id] = {"step": "version"}
        edit(chat_id, message_id, "Java Edition")
        say(chat_id, ASK_VERSION, keyboard=kb_versions())
        return

    if data.startswith("v:"):
        value = data[2:]
        if value == "other":
            STATE[chat_id] = {"step": "version_text"}
            edit(chat_id, message_id, "اكتب رقم النسخة (مثال: 1.20.1):")
            return
        STATE[chat_id] = {"step": "loader", "version": value}
        edit(chat_id, message_id, ASK_LOADER.format(v=value))
        say(chat_id, "اللودر:", keyboard=kb_loaders(value))
        return

    if data.startswith("l:"):
        loader = data[2:]
        version = state.get("version")
        if not version:
            say(chat_id, "نبدأ من الأول: /start")
            return
        STATE[chat_id] = {"step": "style", "version": version, "loader": loader}
        edit(chat_id, message_id, f"{version} · {mcpack.LOADER_LABEL.get(loader, loader)}")
        say(chat_id, ASK_STYLE, keyboard=kb_styles())
        return

    if data.startswith("k:"):
        style = data[2:]
        version, loader = state.get("version"), state.get("loader")
        if not version or not loader:
            say(chat_id, "نبدأ من الأول: /start")
            return
        STATE[chat_id] = {"step": "building", "version": version, "loader": loader, "style": style}
        edit(chat_id, message_id, f"{version} · {mcpack.LOADER_LABEL.get(loader, loader)} · "
                                  f"{mcpack.STYLES[style]['ar']}")
        threading.Thread(target=build_and_send, args=(chat_id, version, loader, style),
                         daemon=True).start()
        return

    say(chat_id, "نبدأ من الأول: /start")


# ---------- server ----------
def serve():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            if not self.path.startswith(f"/{WEBHOOK_SECRET}"):
                self.send_response(403)
                self.end_headers()
                return
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            try:
                handle_update(json.loads(body))
            except Exception:
                traceback.print_exc()

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"CraftMods alive")

        def log_message(self, *a):
            pass

    log(f"webhook server on {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()


def poll():
    offset = 0
    log("polling mode", flush=True)
    while True:
        try:
            res = api("getUpdates", offset=offset, timeout=50)
            for u in res.get("result", []):
                offset = u["update_id"] + 1
                handle_update(u)
        except Exception as e:
            log(f"[poll] {e}", flush=True)
            time.sleep(3)


def setup_profile():
    """Commands and descriptions are set through the API so BotFather is not needed for them."""
    try:
        api("setMyCommands", commands=[
            {"command": "start", "description": "باك مودات جديد"},
            {"command": "help", "description": "المساعدة"},
        ])
        api("setMyDescription", description=(
            "بيبني لك باك مودات ماينكرافت على مزاجك ويبعتلك ملفات .jar جاهزة.\n"
            "اختار النسخة واللودر ونوع الباك، والباقي علينا."))
        api("setMyShortDescription", short_description="باك مودات ماينكرافت جاهز، ملفات .jar على الشات.")
        log("[profile] commands and description set", flush=True)
    except Exception as e:
        log(f"[profile] {e}", flush=True)


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("BOT_TOKEN missing")
    log("me: " + str(api("getMe")["result"].get("username")), flush=True)
    setup_profile()
    if WEBHOOK_URL:
        api("setWebhook", url=f"{WEBHOOK_URL}/{WEBHOOK_SECRET}",
            allowed_updates=["message", "callback_query"])
        log(f"[hook] {WEBHOOK_URL}/{WEBHOOK_SECRET}", flush=True)
        serve()
    else:
        poll()
