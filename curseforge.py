"""CurseForge API client for the Bedrock path.

Bedrock content lives on CurseForge, not Modrinth, so this is a second source
with its own ids, its own version strings and its own paging rules.

Verified against the live API on 2026-12-10:
  - Bedrock is game 78022; Java is 432.
  - Bedrock classes: Addons 4984, Maps 6913, Skins 6925, Texture Packs 6929,
    Scripts 6940. There is no "mod" class for Bedrock.
  - Files carry a real fileName (.mcaddon / .mcpack) and fileLength, and the
    sampled Bedrock files all had a direct downloadUrl, so no author-permission
    flow is needed for them.
  - Search paging stops at 10,000 results per query; asking past that returns
    an error, so page counts are capped here.

The key is read from CF_API_KEY (a Render environment variable). It is never
written into the repo and never logged.
"""
import logging
import os
import urllib.parse

import aiohttp

log = logging.getLogger("craftmods.cf")

API = "https://api.curseforge.com/v1"
GAME_BEDROCK = 78022
GAME_JAVA = 432

# bot section -> CurseForge class id (Bedrock)
BEDROCK_CLASSES = {
    "addons": 4984,
    "maps": 6913,
    "skins": 6925,
    "texturepacks": 6929,
    "scripts": 6940,
}

# CurseForge refuses to page past this many results.
MAX_RESULTS = 10000

_session = None


def api_key():
    return (os.getenv("CF_API_KEY") or "").strip()


def enabled():
    return bool(api_key())


def _get_session():
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(headers={
            "User-Agent": "CraftMods/1.0 (Telegram bot)",
            "Accept": "application/json",
        })
    return _session


async def close():
    if _session and not _session.closed:
        await _session.close()


FAKE = os.getenv("CF_FAKE") == "1"

_FAKE_ITEM = {
    "id": 1001, "name": "Furniture Addon", "classId": 4984,
    "summary": "Adds working furniture you can sit on and store items inside.",
    "links": {"websiteUrl": "https://www.curseforge.com/minecraft-bedrock/addons/furniture"},
    "latestFiles": [{"fileName": "FurnitureAddon_v1.2.mcaddon", "fileLength": 1835008,
                     "fileDate": "2026-12-01T10:00:00Z",
                     "downloadUrl": "https://example.invalid/FurnitureAddon_v1.2.mcaddon"}],
}


async def _get(path, params=None):
    if FAKE:
        if path.startswith("/mods/search"):
            return {"data": [_FAKE_ITEM], "pagination": {"totalCount": 1234}}
        if path.startswith("/mods/"):
            return {"data": _FAKE_ITEM}
        return {"data": []}
    key = api_key()
    if not key:
        raise RuntimeError("CF_API_KEY is not set")
    url = f"{API}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    session = _get_session()
    for attempt in range(3):
        try:
            async with session.get(url, headers={"x-api-key": key},
                                   timeout=aiohttp.ClientTimeout(total=25)) as r:
                if r.status in (403, 401):
                    # Bad or missing key: say so once, do not retry.
                    log.info("[cf] auth failed status=%s path=%s", r.status, path)
                    return None
                if r.status == 404:
                    return None
                r.raise_for_status()
                return await r.json()
        except Exception as e:
            if attempt == 2:
                log.info("[cf] failed %s %s", type(e).__name__, path)
                return None
            import asyncio
            await asyncio.sleep(1.5 * (attempt + 1))
    return None


async def search(section, query="", offset=0, limit=10, sort="popularity"):
    """One page of Bedrock content for a bot section."""
    class_id = BEDROCK_CLASSES.get(section)
    if class_id is None:
        return [], 0
    if offset + limit > MAX_RESULTS:
        return [], 0
    params = {
        "gameId": GAME_BEDROCK,
        "classId": class_id,
        "index": offset,
        "pageSize": limit,
        "sortField": 2 if sort == "popularity" else 1,  # 2 popularity, 1 featured/relevance
        "sortOrder": "desc",
    }
    if query:
        params["searchFilter"] = query
    data = await _get("/mods/search", params)
    if not data:
        return [], 0
    rows = data.get("data") or []
    total = (data.get("pagination") or {}).get("totalCount") or 0
    return rows, min(total, MAX_RESULTS)


async def project(mod_id):
    data = await _get(f"/mods/{int(mod_id)}")
    return (data or {}).get("data")


async def files(mod_id):
    data = await _get(f"/mods/{int(mod_id)}/files")
    return (data or {}).get("data") or []


def file_for(item):
    """The file to send: the newest file that has a direct link and a name."""
    rows = ((item or {}).get("latestFiles") or [])
    best = None
    for f in rows:
        if not f.get("fileName"):
            continue
        if not f.get("downloadUrl"):
            continue
        if best is None or (f.get("fileDate") or "") > (best.get("fileDate") or ""):
            best = f
    return best


def item_line(item, i, ar="", desc_chars=160):
    import html
    name = html.escape((item.get("name") or "").strip())
    text = (ar or "").strip() or (item.get("summary") or "").strip()
    desc = html.escape(text[:desc_chars])
    return f"{i}. <b>{name}</b>\n   <i>{desc}</i>"


async def download_file(url, dest):
    if FAKE:
        with open(dest, "wb") as f:
            f.write(b"PK\x03\x04fake-mcaddon")
        return dest
    session = _get_session()
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=600)) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            async for chunk in r.content.iter_chunked(1 << 16):
                f.write(chunk)
    return dest
