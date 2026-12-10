"""Per-user edition and Minecraft version.

Kept in a small JSON file under DATA_DIR. Render's free disk is ephemeral, so a
redeploy forgets these and the bot asks again; that is the honest limit until a
real database is added.
"""
import json
import logging
import os
import threading

import config

log = logging.getLogger("craftmods.prefs")
PATH = os.path.join(config.DATA_DIR, "prefs.json")
_lock = threading.Lock()
_data = None


def _load():
    global _data
    if _data is None:
        try:
            with open(PATH, encoding="utf-8") as f:
                _data = json.load(f)
        except Exception:
            _data = {}
    return _data


def get(chat_id):
    return _load().get(str(chat_id)) or {}


def set_choice(chat_id, **kw):
    data = _load()
    cur = dict(data.get(str(chat_id)) or {})
    cur.update(kw)
    data[str(chat_id)] = cur
    with _lock:
        try:
            os.makedirs(config.DATA_DIR, exist_ok=True)
            with open(PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception as e:
            log.info("[prefs] save failed %s", type(e).__name__)
    return cur


def edition(chat_id):
    return get(chat_id).get("edition")


def version(chat_id):
    return get(chat_id).get("version")
