"""Pick Minecraft mods from Modrinth for a version + loader + style, then fetch the jars.

Only the Modrinth API is used (https://docs.modrinth.com/api), and only files that
Modrinth itself hosts and serves for free. Every downloaded jar is checked against
the sha1 Modrinth publishes, so a pack never ships a truncated or swapped file.
"""
import hashlib
import json
import re
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

API = "https://api.modrinth.com/v2"
UA = "CraftMods/1.0 (Telegram bot; github.com/xoeditpro/xo-edit-bot)"
MAX_JAR_BYTES = 45 * 1024 * 1024      # Telegram bot uploads cap at 50 MB per file
MAX_PACK_BYTES = 80 * 1024 * 1024     # keep one pack inside a free instance's memory and patience
PREFERRED_JAR = 25 * 1024 * 1024      # fill the pack with these first, big mods only if room is left
MAX_MODS = 12

STYLES = {
    "tech":         {"ar": "تقنية",  "categories": ["technology"], "query": "",         "sort": "downloads"},
    "building":     {"ar": "بناء",   "categories": ["decoration"], "query": "",         "sort": "downloads"},
    "horror":       {"ar": "رعب",    "categories": [],             "query": "horror",   "sort": "relevance"},
    "cars":         {"ar": "عربيات", "categories": ["transportation"], "query": "car", "sort": "relevance",
                     "match": r"\b(cars?|vehicles?|trucks?|automobiles?|motorbikes?|race|racing|driving)\b"},
    "magic":        {"ar": "سحر",    "categories": ["magic"],      "query": "",         "sort": "downloads"},
    "adventure":    {"ar": "مغامرة", "categories": ["adventure", "worldgen"], "query": "", "sort": "downloads"},
    "optimization": {"ar": "أداء",   "categories": ["optimization"], "query": "",       "sort": "downloads"},
}

LOADER_LABEL = {"forge": "Forge", "fabric": "Fabric", "neoforge": "NeoForge", "quilt": "Quilt"}


class PackError(Exception):
    pass


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            last = e
        except Exception as e:          # timeouts, resets on a cold instance
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise PackError(f"Modrinth request failed: {last}")


def game_versions():
    return [v["version"] for v in (_get(f"{API}/tag/game_version") or [])
            if v.get("version_type") == "release"]


def search(version, loader, style, limit=40):
    st = STYLES[style]
    facets = [
        ["project_type:mod"],
        [f"categories:{loader}"],
        [f"versions:{version}"],
        ["server_side:required", "server_side:optional"],   # must run on the server too
    ]
    if st["categories"]:
        facets.append([f"categories:{c}" for c in st["categories"]])
    params = {"limit": limit, "facets": json.dumps(facets), "index": st["sort"]}
    if st["query"]:
        params["query"] = st["query"]
    data = _get(f"{API}/search?{urllib.parse.urlencode(params)}")
    return (data or {}).get("hits", [])


def _pick_file(version_obj):
    files = version_obj.get("files") or []
    primary = [f for f in files if f.get("primary")]
    for f in primary + files:
        if f["filename"].endswith(".jar") and f.get("size", 0) <= MAX_JAR_BYTES:
            return f
    return None


def best_version(project_id, version, loader):
    """Newest release (then beta) build of this project for exactly this version + loader."""
    params = {"game_versions": json.dumps([version]), "loaders": json.dumps([loader])}
    versions = _get(f"{API}/project/{project_id}/version?{urllib.parse.urlencode(params)}") or []
    usable = []
    for v in versions:
        if version not in v.get("game_versions", []) or loader not in v.get("loaders", []):
            continue
        if v.get("version_type") not in ("release", "beta"):
            continue
        if not _pick_file(v):
            continue
        usable.append(v)
    if not usable:
        return None
    usable.sort(key=lambda v: (v.get("version_type") == "release", v.get("date_published", "")), reverse=True)
    return usable[0]


def version_by_id(version_id, version, loader):
    v = _get(f"{API}/version/{version_id}")
    if not v:
        return None
    if version in v.get("game_versions", []) and loader in v.get("loaders", []) and _pick_file(v):
        return v
    return None


def _entry(hit, ver, project_id=None):
    return {
        "project_id": project_id or hit.get("project_id"),
        "slug": hit.get("slug", ""),
        "title": hit.get("title", hit.get("slug", "")),
        "description": (hit.get("description") or "").strip(),
        "version": ver,
        "file": _pick_file(ver),
    }


def build_pack(version, loader, style, want=10, progress=None):
    """Return a list of {title, version, file, ...} that all load together."""
    hits = search(version, loader, style)
    if not hits:
        raise PackError("no mods for this version and loader")

    match = STYLES[style].get("match")
    seen, offered = set(), set()
    cands = []
    for hit in hits:
        pid = hit.get("project_id")
        if not pid or pid in offered:
            continue
        offered.add(pid)
        if "library" in (hit.get("categories") or []):
            continue
        if match and not re.search(match, f"{hit.get('title', '')} {hit.get('description', '')}".lower()):
            continue
        ver = best_version(pid, version, loader)
        if not ver:
            continue
        cands.append(_entry(hit, ver))
    if not cands:
        raise PackError("no installable mods for this version and loader")

    # Small mods first so one 60 MB mod cannot eat the whole pack budget.
    picks, chosen, total = [], set(), 0
    for small_first in (True, False):
        for entry in cands:
            if len(picks) >= want:
                break
            if entry["project_id"] in chosen:
                continue
            size = entry["file"]["size"]
            if small_first and size > PREFERRED_JAR:
                continue
            if total + size > MAX_PACK_BYTES:
                continue
            chosen.add(entry["project_id"])
            seen.add(entry["project_id"])
            picks.append(entry)
            total += size
            if progress:
                progress(len(picks), want)

    # required dependencies (Fabric API, Cloth Config, ...) so the pack actually loads
    queue = list(picks)
    while queue:
        entry = queue.pop(0)
        for dep in entry["version"].get("dependencies") or []:
            if dep.get("dependency_type") != "required":
                continue
            pid = dep.get("project_id")
            if not pid or pid in seen:
                continue
            ver = None
            if dep.get("version_id"):
                ver = version_by_id(dep["version_id"], version, loader)
            if not ver:
                ver = best_version(pid, version, loader)
            if not ver:
                continue
            seen.add(pid)
            proj = _get(f"{API}/project/{pid}") or {}
            entry2 = _entry({"project_id": pid, "slug": proj.get("slug", pid),
                             "title": proj.get("title", pid),
                             "description": proj.get("description", "")}, ver, pid)
            entry2["dependency"] = True
            picks.append(entry2)
            queue.append(entry2)
            if len(picks) >= MAX_MODS + 4:
                break
    return _trim(picks)


def _trim(picks, ceiling=95 * 1024 * 1024):
    """Drop the biggest optional mods if a pack (with dependencies) got too heavy to upload."""
    total = sum(p["file"]["size"] for p in picks)
    if total <= ceiling:
        return picks
    for entry in sorted([p for p in picks if not p.get("dependency")],
                        key=lambda p: p["file"]["size"], reverse=True):
        if total <= ceiling:
            break
        picks.remove(entry)
        total -= entry["file"]["size"]
    return picks


def _download(url, dest, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            if os.path.getsize(dest) > 0:
                return dest
            raise IOError("empty download")
        except Exception as e:
            last = e
            try:
                os.remove(dest)
            except OSError:
                pass
            time.sleep(2 * (attempt + 1))
    raise PackError(f"download failed: {last}")


def _sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _jar_ok(path, loader):
    """A real mod jar carries loader metadata; the hash check already proves the bytes."""
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
    except Exception:
        return False, "not a zip"
    if "fabric.mod.json" in names or "quilt.mod.json" in names:
        return True, "fabric.mod.json"
    for meta in ("META-INF/mods.toml", "META-INF/neoforge.mods.toml"):
        if meta in names:
            return True, meta
    if any(n.startswith("META-INF/") and n.endswith(".toml") for n in names):
        return True, "META-INF toml"
    return False, "no mod metadata"


def download_pack(picks, workdir, progress=None):
    """Download every jar, verify Modrinth's sha1, and drop anything broken."""
    os.makedirs(workdir, exist_ok=True)
    out, total = [], 0
    for i, entry in enumerate(picks, 1):
        f = entry["file"]
        size = f.get("size", 0)
        if total + size > MAX_PACK_BYTES:
            continue
        dest = os.path.join(workdir, f["filename"])
        try:
            _download(f["url"], dest)
        except PackError:
            continue
        want = (f.get("hashes") or {}).get("sha1")
        if want and _sha1(dest) != want:
            os.remove(dest)
            continue
        ok, why = _jar_ok(dest, entry["version"].get("loaders", [""])[0] if entry["version"].get("loaders") else "")
        if not ok:
            os.remove(dest)
            continue
        entry["path"] = dest
        entry["bytes"] = os.path.getsize(dest)
        entry["sha1"] = want or _sha1(dest)
        total += entry["bytes"]
        out.append(entry)
        if progress:
            progress(i, len(picks), entry["title"])
    if not out:
        raise PackError("no jar could be downloaded")
    return out
