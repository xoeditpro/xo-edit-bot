"""Thin async client for the public Modrinth API (https://docs.modrinth.com/api)."""
import html
import json
import urllib.parse

import aiohttp

API = "https://api.modrinth.com/v2"
UA = "CraftMods/1.0 (Telegram bot; github.com/xoeditpro/xo-edit-bot)"

# main-menu section -> Modrinth project_type
SECTIONS = {
    "mods": "mod",
    "resourcepacks": "resourcepack",
    "shaders": "shader",
    "datapacks": "datapack",
    "modpacks": "modpack",
}

_session = None


def _get_session():
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(headers={"User-Agent": UA, "Accept": "application/json"})
    return _session


async def close():
    if _session and not _session.closed:
        await _session.close()


async def _get(url, params=None):
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    session = _get_session()
    for attempt in range(3):
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=25)) as r:
                if r.status == 404:
                    return None
                r.raise_for_status()
                return await r.json()
        except Exception:
            if attempt == 2:
                raise
            import asyncio
            await asyncio.sleep(1.5 * (attempt + 1))


async def search(project_type, query="", offset=0, limit=6, sort="downloads",
                 game_version=None):
    facets = [[f"project_type:{project_type}"]]
    if game_version:
        facets.append([f"versions:{game_version}"])
    params = {"limit": limit, "offset": offset, "index": sort, "facets": json.dumps(facets)}
    if query:
        params["query"] = query
        params["index"] = "relevance"
    data = await _get(f"{API}/search", params)
    return (data or {}).get("hits", []), (data or {}).get("total_hits", 0)


async def game_versions():
    """Minecraft Java versions Modrinth knows, newest release first."""
    data = await _get(f"{API}/tag/game_version") or []
    rows = [v for v in data if v.get("version_type") == "release"]
    rows.sort(key=lambda v: v.get("date") or "", reverse=True)
    return [v["version"] for v in rows if v.get("version")]


async def search_facets(facet_groups, index="downloads", offset=0, limit=6):
    """Search with explicit facet groups: AND between groups, OR inside one."""
    params = {"limit": limit, "offset": offset, "index": index,
              "facets": json.dumps(facet_groups)}
    data = await _get(f"{API}/search", params)
    return (data or {}).get("hits", []), (data or {}).get("total_hits", 0)


async def project(project_id):
    return await _get(f"{API}/project/{project_id}")


async def versions(project_id, limit=6):
    return await _get(f"{API}/project/{project_id}/version", {"limit": limit}) or []


def item_line(hit, i, ar="", desc_chars=160):
    """One numbered line for a list page. The name stays in English because it is
    the proper name people search for; the summary is the Arabic one when we
    have it. Everything is escaped: with HTML parse mode on, a stray < or &
    in a description would make Telegram reject the whole message."""
    title = html.escape((hit.get("title") or "").strip())
    text = (ar or hit.get("description") or "").strip()
    desc = html.escape(text[:desc_chars])
    return f"{i}. <b>{title}</b>\n   <i>{desc}</i>"


async def download_file(url, dest):
    """Stream one file to dest, keeping the upstream filename."""
    session = _get_session()
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=600)) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            async for chunk in r.content.iter_chunked(1 << 16):
                f.write(chunk)
    return dest


def primary_file(version):
    files = (version or {}).get("files") or []
    for f in files:
        if f.get("primary"):
            return f
    return files[0] if files else None
