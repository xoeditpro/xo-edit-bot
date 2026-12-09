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

PAGE = 6          # items per page
