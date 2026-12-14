"""Settings, read from the environment once."""
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_BASE = (os.environ.get("TELEGRAM_API_BASE") or "https://api.telegram.org").rstrip("/")
WEBHOOK_URL = (os.environ.get("WEBHOOK_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "craftmods-hook").strip()
PORT = int(os.environ.get("PORT", "8080"))
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6707403662"))
DATA_DIR = os.environ.get("DATA_DIR", "/tmp/craftmods")

# Postgres (Neon). Assembled from parts so the password never has to sit in one long URL.
PGHOST = os.environ.get("PGHOST", "").strip()
PGUSER = os.environ.get("PGUSER", "").strip()
PGPASSWORD = os.environ.get("PGPASSWORD", "").strip()
PGDATABASE = os.environ.get("PGDATABASE", "neondb").strip()
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip() or (
    f"postgresql://{PGUSER}:{PGPASSWORD}@{PGHOST}/{PGDATABASE}?sslmode=require"
    if PGHOST and PGUSER and PGPASSWORD else "")

PAGE = 10         # items per page, search included

# --- Premium Lifetime ---
# سعر العضوية بالنجوم، مرة واحدة. صفر يعني السعر لسه ما اتحددش ومفيش فاتورة.
PREMIUM_PRICE_STARS = int(os.environ.get("PREMIUM_PRICE_STARS", "0") or "0")
# البيع مقفول على الكل لحد ما المفتاح ده يتفتح. صاحب البوت (ADMIN_ID) دايمًا مسموح له،
# عشان يجرب الدورة كاملة قبل ما الناس تشتري.
PREMIUM_SALES_ENABLED = (os.environ.get("PREMIUM_SALES_ENABLED", "").strip().lower()
                         in ("1", "true", "yes", "on"))
# التحويل اليدوي بيفتح بس لو المفتاح ده مفتوح والتعليمات مكتوبة تحت.
PREMIUM_MANUAL_ENABLED = (os.environ.get("PREMIUM_MANUAL_ENABLED", "").strip().lower()
                          in ("1", "true", "yes", "on"))
PREMIUM_MANUAL_NOTE = os.environ.get("PREMIUM_MANUAL_NOTE", "").strip()
# المفضلة: المجاني قليل، Premium أكبر.
PREMIUM_FAVORITES = int(os.environ.get("PREMIUM_FAVORITES", "200") or "200")
# المساعد الذكي: مقفول افتراضيًا ولسه مش مبني. المفتاح بيتقرا من البيئة بس.
PREMIUM_AI_ENABLED = (os.environ.get("PREMIUM_AI_ENABLED", "").strip().lower()
                      in ("1", "true", "yes", "on"))
PREMIUM_AI_KEY = os.environ.get("PREMIUM_AI_KEY", "").strip()

# --- سيرفر جاهز (Telegram Stars) ---
# Price in Stars, read from the environment so it changes without a deploy.
SERVER_PRICE_STARS = int(os.environ.get("SERVER_PRICE_STARS", "10") or "10")
# The buy button stays hidden until this is explicitly turned on.
SALES_ENABLED = (os.environ.get("SALES_ENABLED", "").strip().lower() in ("1", "true", "yes", "on"))
# Hosting link that goes into the setup guide. Empty means the guide leaves it out.
AFFILIATE_URL = os.environ.get("AFFILIATE_URL", "").strip()

# --- البلاغات (tickets) ---
TICKET_MIN_CHARS = int(os.environ.get("TICKET_MIN_CHARS", "10"))
TICKET_MAX_CHARS = int(os.environ.get("TICKET_MAX_CHARS", "2000"))
TICKET_MAX_ATTACH = int(os.environ.get("TICKET_MAX_ATTACH", "3"))
TICKET_COOLDOWN_SEC = int(os.environ.get("TICKET_COOLDOWN_SEC", "60"))
TICKET_PER_HOUR = int(os.environ.get("TICKET_PER_HOUR", "5"))
TICKET_PER_DAY = int(os.environ.get("TICKET_PER_DAY", "15"))
TICKET_VIDEO_MAX_SEC = int(os.environ.get("TICKET_VIDEO_MAX_SEC", "60"))
TICKET_FILE_MAX_MB = int(os.environ.get("TICKET_FILE_MAX_MB", "50"))
TICKET_PAGE = int(os.environ.get("TICKET_PAGE", "6"))

# --- keep-alive ---
# Render's free instance stops after 15 minutes without an incoming request. The
# bot asks its own public URL every few minutes so the next person who opens it
# does not sit through a cold start. Off only if KEEPALIVE_ENABLED is cleared.
KEEPALIVE_URL = os.environ.get("KEEPALIVE_URL", "https://xo-edit-bot.onrender.com/").strip()
KEEPALIVE_SEC = int(os.environ.get("KEEPALIVE_SEC", "600"))
KEEPALIVE_ENABLED = (os.environ.get("KEEPALIVE_ENABLED", "1").strip().lower()
                     in ("1", "true", "yes", "on"))
