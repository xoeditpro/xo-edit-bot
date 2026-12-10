"""Per-user edition and Minecraft version, kept in Postgres.

Render's free instance has no disk, so a JSON file under DATA_DIR lost every
choice on each deploy: the bot forgot that a user is on Bedrock and showed the
Java menu again. This now lives in the same database as the tickets, loaded once
at startup and written through on every change. The JSON file is kept only as a
last-resort mirror for a run where the database is unreachable.
"""
import asyncio
import json
import logging
import os
import threading

import config
import db

log = logging.getLogger("craftmods.prefs")
PATH = os.path.join(config.DATA_DIR, "prefs.json")

_cache = {}
_lock = threading.Lock()


def _mirror():
    """Best effort: a small file copy, so a database outage still remembers today."""
    with _lock:
        try:
            os.makedirs(config.DATA_DIR, exist_ok=True)
            with open(PATH, "w", encoding="utf-8") as f:
                json.dump(_cache, f, ensure_ascii=False)
        except Exception as e:
            log.info("[prefs] mirror failed %s", type(e).__name__)


def _from_mirror():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


async def load():
    """Fill the cache from Postgres once, at startup."""
    global _cache
    rows = []
    try:
        rows = await db.fetch("SELECT chat_id, edition, version, lang FROM user_prefs")
    except Exception as e:
        log.info("[prefs] load failed %s - trying the local mirror", type(e).__name__)
    if rows:
        _cache = {str(r["chat_id"]): {"edition": r["edition"], "version": r["version"],
                                      "lang": r["lang"]} for r in rows}
        log.info("[prefs] loaded %d rows from %s", len(_cache), db.backend())
        return _cache
    _cache = _from_mirror()
    if _cache:
        log.info("[prefs] loaded %d rows from the local mirror", len(_cache))
    return _cache


def get(chat_id):
    return dict(_cache.get(str(chat_id)) or {})


def edition(chat_id):
    return get(chat_id).get("edition")


def version(chat_id):
    return get(chat_id).get("version")


def lang(chat_id):
    return get(chat_id).get("lang")


async def set_choice(chat_id, **kw):
    """Remember a choice in memory, in Postgres, and in the mirror file."""
    key = str(chat_id)
    cur = dict(_cache.get(key) or {})
    cur.update(kw)
    _cache[key] = cur
    try:
        await db.execute(
            "INSERT INTO user_prefs (chat_id, edition, version, lang, updated_at)"
            " VALUES ($1,$2,$3,$4,$5)"
            " ON CONFLICT (chat_id) DO UPDATE SET edition=$6, version=$7, lang=$8, updated_at=$9",
            int(chat_id), cur.get("edition"), cur.get("version"), cur.get("lang"),
            _now(), cur.get("edition"), cur.get("version"), cur.get("lang"), _now())
    except Exception as e:
        log.info("[prefs] save failed %s", type(e).__name__)
    await asyncio.to_thread(_mirror)
    return cur


def _now():
    import datetime as dt
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
