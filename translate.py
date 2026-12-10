"""Arabic summaries for Modrinth text, through MyMemory's free API.

MyMemory needs no key: 5,000 characters a day per IP anonymously, and it
rejects any query longer than 500 characters. So we translate only the short
summary, cache every string we have already seen for the life of this process,
and hand back an empty string when anything goes wrong. The caller then shows
the original English, which is always better than an error or a blank line.
"""
import asyncio
import json
import logging
import os
import time
import urllib.parse

import aiohttp

import db

API = "https://api.mymemory.translated.net/get"
# Second provider, tried only when MyMemory refuses us. MyMemory's anonymous
# 5,000 chars/day is counted per IP, and Render's free instances share an
# outbound IP whose quota is already gone, so from the live service MyMemory
# answers 429 for every request. This endpoint needs no key either.
GOOGLE = "https://translate.googleapis.com/translate_a/single"
UA = "CraftMods/1.0 (Telegram bot; github.com/xoeditpro/xo-edit-bot)"
MAX_BYTES = 480          # MyMemory: "MAX ALLOWED QUERY : 500 CHARS"
TIMEOUT = 8
RETRY_AFTER = 600        # seconds before a failed string is tried again
BAD_MARKERS = ("MYMEMORY WARNING", "QUERY LENGTH LIMIT", "INVALID LANGUAGE PAIR",
               "PLEASE SELECT TWO DISTINCT LANGUAGES", "NO QUERY SPECIFIED")

log = logging.getLogger("craftmods.tr")

# The file is the point: arabic_map.json ships in the repo with the Arabic
# summary of every project we could pre-translate offline, so a list page costs
# zero network calls. Anything missing falls back to the live path below, then
# to English.
MAP_DIR = os.path.dirname(os.path.abspath(__file__))
_map = None


def preloaded():
    """project id -> Arabic summary, loaded once."""
    global _map
    if _map is None:
        _map = {}
        files = sorted(f for f in os.listdir(MAP_DIR)
                       if f.startswith("arabic_map") and f.endswith(".json"))
        for name in files:
            try:
                with open(os.path.join(MAP_DIR, name), encoding="utf-8") as f:
                    _map.update(json.load(f))
            except Exception as e:
                log.info("[tr] could not read %s (%s)", name, type(e).__name__)
        log.info("[tr] arabic map: %d projects from %d files", len(_map), len(files))
    return _map

async def load_saved():
    """Arabic we already produced, read back from the database.

    The map above ships in the repo, so it only covers what we could
    pre-translate. Everything else used to live in memory and died with the
    process, which on a free instance means every cold start paid the network
    again. The database makes those translations permanent.
    """
    try:
        rows = await db.fetch("SELECT k, ar FROM ar_text")
    except Exception as e:
        log.info("[tr] could not load saved translations (%s)", type(e).__name__)
        return 0
    for r in rows:
        k, ar = r.get("k"), r.get("ar")
        if k and ar:
            _cache[k] = ar
    log.info("[tr] loaded %d saved translations", len(rows))
    return len(rows)


async def _remember(text, ar):
    """Keep one translation. Never let a storage problem spoil the answer."""
    try:
        await db.execute(
            "INSERT INTO ar_text (k, ar, ts) VALUES ($1, $2, $3) "
            "ON CONFLICT (k) DO UPDATE SET ar = excluded.ar",
            text, ar, str(int(time.time())))
    except Exception as e:
        log.info("[tr] could not save a translation (%s)", type(e).__name__)


_cache = {}              # english -> arabic, only successes
_strikes = 0             # consecutive live failures
_down_until = 0.0        # when the live path is skipped after repeated failures
_failed = {}             # english -> when we last gave up on it
_session = None
_lock = asyncio.Lock()


def _get_session():
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(headers={"User-Agent": UA})
    return _session


async def close():
    if _session and not _session.closed:
        await _session.close()


def _clip(text):
    raw = text.encode("utf-8")
    if len(raw) <= MAX_BYTES:
        return text
    return raw[:MAX_BYTES].decode("utf-8", "ignore")


async def _google(text):
    """Arabic from the endpoint the Google Translate page itself uses."""
    params = {"client": "gtx", "sl": "en", "tl": "ar", "dt": "t", "q": _clip(text)}
    session = _get_session()
    async with session.get(f"{GOOGLE}?{urllib.parse.urlencode(params)}",
                           timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as r:
        data = await r.json(content_type=None)
    parts = [seg[0] for seg in (data or [None])[0] or [] if seg and seg[0]]
    return "".join(parts).strip()


async def _mymemory(text):
    """Arabic from MyMemory, or "" when it refuses (it usually does)."""
    params = {"q": _clip(text), "langpair": "en|ar"}
    url = f"{API}?{urllib.parse.urlencode(params)}"
    try:
        session = _get_session()
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as r:
            data = await r.json(content_type=None)
        out = (((data or {}).get("responseData") or {}).get("translatedText") or "").strip()
        status = (data or {}).get("responseStatus")
        if status != 200 or not out or any(m in out.upper() for m in BAD_MARKERS):
            return ""
        return out
    except Exception as e:
        log.info("[tr] mymemory %s for %r", type(e).__name__, text[:40])
        return ""


async def to_arabic(text, project_id=None):
    """Arabic version of one English line, or "" when we cannot get one."""
    global _strikes, _down_until
    text = (text or "").strip()
    if project_id:
        ar = preloaded().get(str(project_id))
        if ar:
            return ar
    if not text:
        return ""
    if text in _cache:
        return _cache[text]
    seen = _failed.get(text)
    if seen and time.time() - seen < RETRY_AFTER:
        return ""
    if time.time() < _down_until:
        return ""            # the free services are refusing us; do not wait on them
    # Google's own endpoint first. MyMemory's anonymous 5,000 characters a day
    # are counted per IP, and the shared outbound IP of a free instance is over
    # that limit, so from the live service it only ever refuses. Two tries,
    # because Google does drop the odd request.
    out = ""
    for attempt in range(2):
        try:
            out = await _google(text)
        except Exception as e:
            log.info("[tr] google %s attempt %d for %r", type(e).__name__, attempt + 1, text[:40])
            out = ""
        if out:
            break
    if not out:
        out = await _mymemory(text)
    if out:
        _strikes = 0
        _cache[text] = out
        await _remember(text, out)
        return out
    _failed[text] = time.time()
    _strikes += 1
    if _strikes >= 8:
        _down_until = time.time() + 180
        log.info("[tr] live translation paused for 3 minutes after %d failures", _strikes)
    return ""


async def many(items):
    """items: (project_id, english text) pairs. Returns Arabic or "" per item."""
    sem = asyncio.Semaphore(2)
    items = list(items)

    async def one(pid, text):
        async with sem:
            return await to_arabic(text, pid)

    results = await asyncio.gather(*(one(pid, t) for pid, t in items))
    ok = sum(1 for r in results if r)
    log.info("[tr] page: %d/%d translated (%d from map, %d cached)",
             ok, len(items), len(preloaded()), len(_cache))
    return results
