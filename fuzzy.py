"""Closest-name suggestions when Modrinth's search returns nothing.

Modrinth matches tokens, not spellings, so a miss like "vienMiner" comes back
empty even though VeinMiner exists. This module holds the names and slugs of the
projects we already ship Arabic summaries for (names_index.json, built once by
build_names.py), loads them once at startup, and answers a miss with the closest
few by difflib ratio. No network is touched here.
"""
import difflib
import json
import logging
import os
import re

log = logging.getLogger("craftmods.fuzzy")

_HERE = os.path.dirname(os.path.abspath(__file__))
# The names ship as a few small text files (id|title|slug|type per line) so each
# stays inside what the repo editor and the bot's memory handle comfortably.
_rows = None          # [(norm_title, norm_slug, id, title, slug, project_type)]
_titles = None        # [norm_title] parallel to _rows
_slugs = None         # [norm_slug] parallel to _rows


def _norm(text):
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def load():
    """Read the index once per process and keep it in memory."""
    global _rows, _titles, _slugs
    if _rows is not None:
        return _rows
    _rows, _titles, _slugs = [], [], []
    files = sorted(f for f in os.listdir(_HERE)
                   if f.startswith("names_") and f.endswith(".txt"))
    if not files:
        log.info("[fz] no name index")
        return _rows
    data = []
    for name in files:
        try:
            with open(os.path.join(_HERE, name), encoding="utf-8") as f:
                for line in f:
                    parts = line.rstrip("\n").split("|")
                    if len(parts) == 4:
                        data.append(parts)
        except Exception as e:
            log.info("[fz] could not read %s (%s)", name, type(e).__name__)
    for pid, title, slug, ptype in data:
        nt = _norm(title)
        if not nt:
            continue
        _rows.append((nt, _norm(slug), pid, title, slug, ptype))
        _titles.append(nt)
        _slugs.append(_norm(slug))
    log.info("[fz] name index: %d projects from %d files", len(_rows), len(files))
    return _rows


def suggest(query, limit=5, cutoff=0.72):
    """Closest projects to a misspelled query, best first."""
    rows = load()
    q = _norm(query)
    if not q or not rows:
        return []
    picked, seen = [], set()

    def take(matches, norms):
        for m in matches:
            for i, n in enumerate(norms):
                if n == m and rows[i][2] not in seen:
                    seen.add(rows[i][2])
                    picked.append({"project_id": rows[i][2], "title": rows[i][3],
                                   "slug": rows[i][4], "project_type": rows[i][5]})
                    break
            if len(picked) >= limit:
                return

    # A title miss is what people usually mean; slugs catch the rest.
    take(difflib.get_close_matches(q, _titles, n=limit, cutoff=cutoff), _titles)
    if len(picked) < limit:
        take(difflib.get_close_matches(q, _slugs, n=limit, cutoff=cutoff), _slugs)
    return picked[:limit]
