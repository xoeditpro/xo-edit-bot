"""Resolve Google Drive / Dropbox share links into a direct download and stream it.

Telegram's cloud Bot API caps bot downloads at 20MB, so big customer clips come
in as a link instead of a Telegram file.
"""
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; XOEditBot/1.0)"
DRIVE_ID = re.compile(r"(?:/file/d/|[?&]id=)([A-Za-z0-9_-]{10,})")
FORM_ACTION = re.compile(r'<form[^>]+action="([^"]+)"', re.I)
HIDDEN_INPUT = re.compile(r'<input[^>]+name="([^"]+)"[^>]*value="([^"]*)"', re.I)
PRIVATE_MARKERS = ("you need access", "request access", "sign in", "accounts.google.com/servicelogin")


class LinkError(Exception):
    """code: badlink | private | notvideo | toolarge | failed"""

    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def resolve(url):
    """Return (provider, direct_url) for a share link."""
    url = url.strip()
    u = urllib.parse.urlparse(url)
    host = (u.netloc or "").lower()
    if "drive.google.com" in host or "docs.google.com" in host:
        m = DRIVE_ID.search(url)
        if not m:
            raise LinkError("badlink")
        return "drive", ("https://drive.usercontent.google.com/download"
                         f"?id={m.group(1)}&export=download&confirm=t")
    if host.endswith("dropbox.com"):
        if "/s/" not in u.path and "/scl/" not in u.path:
            raise LinkError("badlink")
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        q["dl"] = "1"
        return "dropbox", urllib.parse.urlunparse(
            ("https", "dl.dropboxusercontent.com", u.path, "", urllib.parse.urlencode(q), ""))
    return "direct", url


def _drive_confirm(body):
    """Drive answers big files with an HTML form holding the real download params."""
    action = FORM_ACTION.search(body)
    if not action or "download" not in action.group(1):
        return None
    params = dict(HIDDEN_INPUT.findall(body))
    if not params:
        return None
    base = action.group(1)
    if base.startswith("/"):
        base = "https://drive.usercontent.google.com" + base
    return base + ("&" if "?" in base else "?") + urllib.parse.urlencode(params)


def _is_private(body):
    low = body.lower()
    return any(m in low for m in PRIVATE_MARKERS)


def _save(resp, dest, max_bytes):
    written = 0
    with open(dest, "wb") as f:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            written += len(chunk)
            if written > max_bytes:
                f.close()
                raise LinkError("toolarge", str(written))
            f.write(chunk)
    return written


def _open(url, timeout):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"}),
        timeout=timeout)


def download(url, dest, max_bytes, timeout=180):
    """Stream the link's file into dest. Returns (provider, bytes)."""
    provider, direct = resolve(url)
    with _open(direct, timeout) as r:
        ctype = (r.headers.get("Content-Type") or "").lower()
        if "text/html" in ctype:
            body = r.read(600_000).decode("utf-8", "replace")
            if provider != "drive":
                raise LinkError("private" if _is_private(body) else "notvideo", ctype)
            confirm = _drive_confirm(body)
            if not confirm:
                raise LinkError("private" if _is_private(body) else "notvideo", ctype)
            with _open(confirm, timeout) as r2:
                if "text/html" in (r2.headers.get("Content-Type") or "").lower():
                    raise LinkError("private", "confirm page")
                return provider, _save(r2, dest, max_bytes)
        if not any(k in ctype for k in ("video", "octet-stream", "mp4", "quicktime")):
            raise LinkError("notvideo", ctype)
        return provider, _save(r, dest, max_bytes)
