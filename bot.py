#!/usr/bin/env python3
"""Telegram video-edit bot: customer sends a clip + brief, gets it back edited.

Runs on a normal small server (polling) or as a webhook app (Render etc).
Only the standard library is needed. Token comes from the environment.
"""
import json, os, queue, re, threading, time, urllib.parse, urllib.request, traceback, sys

import edit
import fetch_link

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API = f"https://api.telegram.org/bot{TOKEN}"
FILE_API = f"https://api.telegram.org/file/bot{TOKEN}"
ADMIN_ID = os.environ.get("ADMIN_ID", "").strip()
MAX_IN_MB = float(os.environ.get("MAX_IN_MB", "19"))
MAX_LINK_MB = float(os.environ.get("MAX_LINK_MB", "80"))
MAX_SECONDS = float(os.environ.get("MAX_SECONDS", "90"))
DATA = os.environ.get("DATA_DIR", "/tmp/xobot-data")
PORT = int(os.environ.get("PORT", "8080"))
WEBHOOK_URL = (os.environ.get("WEBHOOK_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "xo-hook").strip()
LOOK_LABELS = {"clean": "نضيف", "punch": "حاد", "cinema": "سينمائي", "warm": "دافي"}
TOO_LONG = ("الفيديو أطول من المسموح 🙏\n"
            f"أقصى طول {int(MAX_SECONDS)} ثانية. قصّه من الموبايل وابعت اللينك تاني.")
LINK_ERRORS = {
    "private": "مش قادر أفتح اللينك 🙈\nتأكد إن المشاركة (Anyone with the link) مفعّلة، وبعدين ابعت اللينك تاني.",
    "notvideo": "اللينك ده مش فيديو. ابعت لينك فيديو من درايف أو دروبوكس.",
    "toolarge": f"حجم الفيديو أكبر من {MAX_LINK_MB:.0f} ميجا. قلل الجودة أو ابعت كليب أقصر.",
    "badlink": "اللينك مش شغال. افتح الفيديو في درايف، اضغط Share، وابعتلي اللينك.",
    "failed": "حصلت مشكلة وأنا بجيب الفيديو من اللينك. جرّب تاني بعد شوية.",
}

os.makedirs(DATA, exist_ok=True)
STATE = {}          # chat_id -> dict
JOBS = queue.Queue()
STATE_PATH = os.path.join(DATA, "state.json")
JOBS_PATH = os.path.join(DATA, "jobs.json")

def save_state():
    try:
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in STATE.items()}, f, ensure_ascii=False)
    except Exception as e:
        print("state save failed", e, flush=True)

def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            for k, v in json.load(f).items():
                STATE[int(k)] = v
    except FileNotFoundError:
        pass

def save_jobs(items):
    try:
        with open(JOBS_PATH, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False)
    except Exception as e:
        print("jobs save failed", e, flush=True)

def load_jobs():
    try:
        with open(JOBS_PATH, encoding="utf-8") as f:
            items = json.load(f)
    except FileNotFoundError:
        return []
    return items

def enqueue(job):
    items = load_jobs()
    items.append(job)
    save_jobs(items)
    JOBS.put(job)

def drop_job(job):
    items = [j for j in load_jobs() if not (j.get("chat_id") == job.get("chat_id")
             and j.get("msg_id") == job.get("msg_id"))]
    save_jobs(items)

# ---------- telegram api ----------
def api(method, files=None, **params):
    if files:
        boundary = "----xobot%d" % int(time.time() * 1000)
        body = b""
        for k, v in params.items():
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
        for k, (fname, data) in files.items():
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fname}\"\r\n"
                     f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(f"{API}/{method}", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (dict, list)) else v)
                                       for k, v in params.items() if v is not None}).encode()
        req = urllib.request.Request(f"{API}/{method}", data=data)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())

def download(file_id, dest):
    """Pull a file from Telegram, retrying a few times.

    Free hosting gets a connection reset now and then, especially right after
    the instance wakes up; a single reset used to kill the whole job.
    """
    last = None
    for attempt in range(4):
        try:
            info = api("getFile", file_id=file_id)["result"]
            with urllib.request.urlopen(f"{FILE_API}/{info['file_path']}", timeout=300) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            size = os.path.getsize(dest)
            if size > 0:
                print(f"[dl] got {size} bytes on attempt {attempt + 1}", flush=True)
                return dest
            raise IOError("empty file")
        except Exception as e:
            last = e
            print(f"[dl] attempt {attempt + 1} failed: {e}", flush=True)
            try:
                os.remove(dest)
            except OSError:
                pass
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    raise last

def send_video(chat_id, dst, attempts=3):
    """Upload the finished clip, retrying a reset instead of losing the render."""
    data = open(dst, "rb").read()
    last = None
    for i in range(attempts):
        try:
            api("sendVideo", files={"video": ("edit.mp4", data)}, chat_id=chat_id, caption="جاهز ✅")
            return
        except Exception as e:
            last = e
            print(f"[out] send attempt {i + 1} failed: {e}", flush=True)
            if i < attempts - 1:
                time.sleep(3 * (i + 1))
    raise last

def say(chat_id, text, keyboard=None, reply_to=None):
    extra = {}
    if keyboard:
        extra["reply_markup"] = {"inline_keyboard": keyboard}
    api("sendMessage", chat_id=chat_id, text=text, reply_to_message_id=reply_to, **extra)


# ---------- fixed replies (keyword matching, no AI) ----------
def _norm(t):
    t = t.lower().strip()
    t = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", t)          # harakat + tatweel
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    t = re.sub(r"[\u060C\u061B\u061F\u066A-\u066D\u06D4]", " ", t)   # Arabic punctuation
    t = re.sub(r"[^\w\s\u0600-\u06FF]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

FAQ = [
    ("greet", ("سلام", "السلام", "اهلا", "هلا", "هاي", "ازيك", "عامل ايه", "صباح", "مساء", "hi", "hello", "hey", "yo"),
     "أهلاً بيك 👋 أنا بظبط الفيديوهات: كابشننز واضحة وشكل نضيف.\n"
     "ابعت الفيديو نفسه (تحت 19 ميجا) وأنا أبدأ."),
    ("what", ("بتعمل ايه", "بتعملوا ايه", "انت مين", "مين انت", "ايه ده", "ايه دا", "ايه الخدمه", "خدماتكم", "what do you do", "what is this"),
     "باخد الفيديو بتاعك وأرجعه معدّل: كابشننز واضحة على الكلام، وشكل تختاره انت، ومقاس مناسب للنشر.\n"
     "انت بس تبعت الفيديو وتقول عايزه إزاي."),
    ("howlong", ("كام وقت", "بتاخد وقت", "بتاخد قد ايه", "هيخلص امتي", "امتي هيخلص", "كام دقيقه", "how long", "delivery"),
     "الفيديو القصير غالباً بياخد من دقيقة لدقيقتين بعد ما يوصلني."),
    ("howto", ("ازاي ابعت", "ابعت ازاي", "طريقه الابع", "طريقة الابع", "how to send", "ازاي ارفع"),
     "ابعت الفيديو نفسه من علامة 📎 واختار (فيديو)، الحد 19 ميجا.\n"
     "ولو أكبر من كده ابعته لينك درايف أو دروبوكس (مشاركة Anyone with the link)."),
    ("price", ("بكام", "السعر", "سعر", "كام", "تكلفه", "التكلفه", "فلوس", "price", "cost", "how much"),
     "السعر بيتحدد حسب طول الفيديو والشكل اللي تختاره.\n"
     "ابعت الفيديو وهنقولك السعر قبل ما نبدأ، ومفيش دفع من غير موافقتك."),
    ("size", ("ميجا", "حجم", "كبير", "mb", "size"),
     f"الحد 19 ميجا لو بعت الفيديو نفسه، أو لينك درايف/دروبوكس لحد {MAX_LINK_MB:.0f} ميجا وأقصى طول {int(MAX_SECONDS)} ثانية."),
    ("thanks", ("شكرا", "تسلم", "متشكر", "thanks", "thank you", "thx"),
     "تسلم 🙏 مستني الفيديو بتاعك."),
]
FALLBACK = ("مش فهمت قصدك بالظبط 🙈\n"
            "ابعت الفيديو نفسه (تحت 19 ميجا) وأنا أظبطه، أو اكتب: سعر / ازاي ابعت / بتعمل ايه.")

def answer(chat_id, text):
    n = _norm(text)
    if not n:
        return False
    best = None
    for name, keys, reply in FAQ:
        for k in keys:
            kn = _norm(k)
            if kn and re.search(r"(^|\s)" + re.escape(kn) + r"($|\s)", n):
                if best is None or len(kn) > best[0]:
                    best = (len(kn), reply)
    if best:
        say(chat_id, best[1])
        return True
    return False

# ---------- conversation ----------
WELCOME = ("أهلاً بيك في Edit Pro 🎬\n"
           "باخد الفيديو بتاعك وأرجعه معدّل: كابشننز واضحة وشكل نضيف، جاهز للنشر.\n\n"
           "عشان نبدأ:\n"
           "1. ابعت الفيديو نفسه هنا (تحت 19 ميجا)\n"
           "2. اختار الشكل اللي يعجبك\n"
           "3. ابعتلي الكابشننز نص\n\n"
           "أو ابعت الفيديو والكابشننز في رسالة واحدة وأنا أظبطه على طول.\n\n"
           "فيديو أكبر من 19 ميجا؟ ابعته لينك درايف أو دروبوكس (مشاركة Anyone with the link).")

def on_video(chat_id, msg):
    vid = msg.get("video") or msg.get("document") or {}
    print(f"[in] video chat={chat_id} size={vid.get('file_size')} cap={bool(msg.get('caption'))}", flush=True)
    size = vid.get("file_size") or 0
    if size > MAX_IN_MB * 1024 * 1024:
        say(chat_id, f"الفيديو {size/1048576:.0f} ميجا، والحد {MAX_IN_MB:.0f} ميجا.\n"
                     "قلل جودة التصدير من الموبايل وابعته تاني.", reply_to=msg["message_id"])
        return
    work = os.path.join(DATA, str(chat_id))
    os.makedirs(work, exist_ok=True)
    src = os.path.join(work, f"in_{msg['message_id']}.mp4")
    if not os.path.exists(src):
        try:
            download(vid["file_id"], src)
        except Exception as e:
            print("download failed", e, flush=True)
            say(chat_id, "مش قادر أحمّل الفيديو. ابعت تاني بعد شوية 🙏", reply_to=msg["message_id"])
            return
    caption = (msg.get("caption") or "").strip()
    if caption:                      # one-message path: video caption is the brief
        say(chat_id, "استلمت الفيديو والكابشننز. هجهزه وأبعتهولك.")
        enqueue({"chat_id": chat_id, "path": src, "look": "punch",
                 "captions": caption, "msg_id": msg["message_id"]})
        return
    STATE[chat_id] = {"stage": "look", "path": src, "msg_id": msg["message_id"]}
    save_state()
    kb = [[{"text": label, "callback_data": f"look:{key}"} for key, label in LOOK_LABELS.items()]]
    kb.append([{"text": "زي ما هو (بدون لوك)", "callback_data": "look:none"}])
    say(chat_id, "الفيديو وصل. تحب الشكل يكون إيه؟", keyboard=kb)

def on_callback(chat_id, cq):
    data = cq.get("data", "")
    if not data.startswith("look:"):
        return
    st = STATE.get(chat_id)
    if not st or st.get("stage") != "look":
        api("answerCallbackQuery", callback_query_id=cq["id"], text="الفيديو مش محفوظ عندي، ابعته تاني 🙏")
        say(chat_id, "الفيديو مش محفوظ عندي للأسف. ابعته تاني وأنا أظبطه 🙏")
        return
    st["look"] = data.split(":", 1)[1]
    print(f"[in] look chat={chat_id} {st['look']}", flush=True)
    st["stage"] = "captions"
    save_state()
    api("answerCallbackQuery", callback_query_id=cq["id"], text="تمام")
    say(chat_id, "ابعت الكابشننز نص (سطر لكل جملة).\nأو ابعت /skip لو مفيش كابشننز.")

def on_text(chat_id, msg):
    st = STATE.get(chat_id)
    text = (msg.get("text") or "").strip()
    print(f"[in] text chat={chat_id} {text[:40]!r}", flush=True)
    if text in ("/start", "/help"):
        say(chat_id, WELCOME); return
    if text == "/cancel":
        STATE.pop(chat_id, None); say(chat_id, "اتلغى."); return
    url = re.search(r"https?://\S+", text)
    if url:                              # big files come in as a share link
        say(chat_id, "بجيب الفيديو من اللينك، استنى شوية… ⏳")
        enqueue({"chat_id": chat_id, "url": url.group(0), "msg_id": msg["message_id"]})
        return
    if not st:
        if not answer(chat_id, text):
            say(chat_id, FALLBACK)
        return
    if st["stage"] == "captions":
        st["captions"] = "" if text == "/skip" else text
        st["stage"] = "queued"
        say(chat_id, "استلمت. هجهزه وأبعتهولك.")
        enqueue(dict(st, chat_id=chat_id))
        STATE.pop(chat_id, None)
        save_state()
    elif st["stage"] == "look":
        say(chat_id, "اختار الشكل من الأزرار الأول.")

# ---------- worker ----------
def worker():
    while True:
        job = JOBS.get()
        chat_id = job["chat_id"]
        work = os.path.join(DATA, str(chat_id))
        os.makedirs(work, exist_ok=True)
        src = job.get("path") or os.path.join(work, "in.mp4")
        dst = os.path.join(work, "out.mp4")
        keep = False
        try:
            if job.get("url"):
                src = os.path.join(work, "link.mp4")
                provider, nbytes = fetch_link.download(job["url"], src, int(MAX_LINK_MB * 1024 * 1024))
                print(f"[link] {provider} {nbytes} bytes chat={chat_id}", flush=True)
                if edit.probe(src)["dur"] > MAX_SECONDS:
                    say(chat_id, TOO_LONG)
                    continue
                if not job.get("captions"):
                    STATE[chat_id] = {"stage": "look", "path": src, "msg_id": job.get("msg_id")}
                    save_state()
                    kb = [[{"text": label, "callback_data": f"look:{key}"} for key, label in LOOK_LABELS.items()]]
                    kb.append([{"text": "زي ما هو (بدون لوك)", "callback_data": "look:none"}])
                    say(chat_id, "وصل الفيديو من اللينك ✅ تحب الشكل يكون إيه؟", keyboard=kb)
                    keep = True
                    continue
            elif not os.path.exists(src):
                download(job["file_id"], src)
            edit.render(src, dst, look=job.get("look", "clean"), caption=job.get("captions", ""),
                        vertical=True, tmpdir=work)
            if os.path.getsize(dst) > 49 * 1024 * 1024:
                raise RuntimeError("output over Telegram's 50 MB send limit")
            send_video(chat_id, dst)
            print(f"[out] sent video chat={chat_id} bytes={os.path.getsize(dst)}", flush=True)
        except fetch_link.LinkError as e:
            print(f"[link] error {e.code} {e.detail} chat={chat_id}", flush=True)
            say(chat_id, LINK_ERRORS.get(e.code, LINK_ERRORS["failed"]))
        except Exception as e:
            traceback.print_exc()
            say(chat_id, "حصلت مشكلة في الفيديو ده. جرّب تبعته تاني أو كلّم الإدارة.")
            if ADMIN_ID:
                try: say(ADMIN_ID, f"job failed: {e}")
                except Exception: pass
        finally:
            if not keep:
                for p in (src, dst):
                    try: os.remove(p)
                    except OSError: pass
            drop_job(job)
            JOBS.task_done()

# ---------- transports ----------
def handle_update(u):
    try:
        if "callback_query" in u:
            cq = u["callback_query"]
            on_callback(cq["message"]["chat"]["id"], cq)
            return
        m = u.get("message") or u.get("edited_message")
        if not m:
            return
        chat_id = m["chat"]["id"]
        if m.get("video") or m.get("document"):
            on_video(chat_id, m)
        elif m.get("text"):
            on_text(chat_id, m)
        else:
            say(chat_id, "ابعت فيديو أو نص.")
    except Exception:
        traceback.print_exc()

def poll():
    api("deleteWebhook")
    print("polling", flush=True)
    offset = None
    while True:
        try:
            res = api("getUpdates", offset=offset, timeout=30, allowed_updates=["message", "callback_query"])
            for u in res.get("result", []):
                offset = u["update_id"] + 1
                handle_update(u)
        except Exception as e:
            print("poll error", e, flush=True)
            time.sleep(3)

def serve():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    api("setWebhook", url=f"{WEBHOOK_URL}/{WEBHOOK_SECRET}", allowed_updates=["message", "callback_query"])
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            if not self.path.startswith(f"/{WEBHOOK_SECRET}"):
                self.send_response(403); self.end_headers(); return
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
            try: handle_update(json.loads(body))
            except Exception: traceback.print_exc()
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"alive")
        def log_message(self, *a): pass
    print(f"webhook server on {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()

if __name__ == "__main__":
    if not TOKEN:
        sys.exit("BOT_TOKEN missing")
    threading.Thread(target=worker, daemon=True).start()
    load_state()
    pending = load_jobs()
    if pending:
        print(f"resuming {len(pending)} unfinished job(s)", flush=True)
        for j in pending:
            JOBS.put(j)
    print("me:", api("getMe")["result"].get("username"), flush=True)
    serve() if WEBHOOK_URL else poll()
