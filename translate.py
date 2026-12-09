"""Arabic summaries for Modrinth text, through MyMemory's free API.

MyMemory needs no key: 5,000 characters a day per IP anonymously, and it
rejects any query longer than 500 characters. So we translate only the short
summary, cache every string we have already seen for the life of this process,
and hand back an empty string when anything goes wrong. The caller then shows
the original English, which is always better than an error or a blank line.
"""
import asyncio
import logging
import time
import urllib.parse

import aiohttp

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

_cache = {}              # english -> arabic, only successes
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


async def to_arabic(text):
    """Arabic version of one English line, or "" when we cannot get one."""
    text = (text or "").strip()
    if not text:
        return ""
    if text in _cache:
        return _cache[text]
    seen = _failed.get(text)
    if seen and time.time() - seen < RETRY_AFTER:
        return ""
    params = {"q": _clip(text), "langpair": "en|ar"}
    url = f"{API}?{urllib.parse.urlencode(params)}"
    try:
        session = _get_session()
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as r:
            data = await r.json(content_type=None)
        out = ((data or {}).get("responseData") or {}).get("translatedText") or ""
        out = out.strip()
        status = (data or {}).get("responseStatus")
        if status != 200 or not out or any(m in out.upper() for m in BAD_MARKERS):
            log.info("[tr] mymemory said %s for %r, trying the second provider", status, text[:40])
            out = await _google(text)
            if not out:
                _failed[text] = time.time()
                return ""
        _cache[text] = out
        return out
    except Exception as e:
        log.info("[tr] error %s for %r, trying the second provider", type(e).__name__, text[:40])
        try:
            out = await _google(text)
        except Exception:
            out = ""
        if out:
            _cache[text] = out
            return out
        _failed[text] = time.time()
        return ""


async def many(texts):
    """Translate a page of summaries, politely: at most two requests at a time."""
    sem = asyncio.Semaphore(2)

    async def one(t):
        async with sem:
            return await to_arabic(t)

    results = await asyncio.gather(*(one(t) for t in texts))
    ok = sum(1 for r in results if r)
    log.info("[tr] page: %d/%d translated, %d cached", ok, len(texts), len(_cache))
    return results
