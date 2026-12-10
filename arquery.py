"""Arabic search words mapped to the English terms Modrinth actually indexes.

Modrinth only indexes English names and descriptions, so an Arabic query like
"مودات تحسين الأداء" comes back empty even though hundreds of optimization mods
exist. This module normalises Arabic spelling variants (hamza forms, ta
marbuta, alef maqsura, diacritics, tatweel, the definite article) and swaps the
common Minecraft vocabulary for English search terms. Anything it does not
recognise is left alone, so English queries and project names behave exactly as
they did before.
"""
import re

_DIACRITICS = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_CHARS = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه", "ۀ": "ه",
    "ک": "ك", "ی": "ي",
})

# Keys are in normalised form: no hamza forms, ta marbuta written as ه.
WORDS = {
    # performance and optimisation
    "اداء": ["performance", "optimization"],
    "تحسين": ["optimization", "performance"],
    "محسن": ["optimization"],
    "لاق": ["fps", "performance"],
    "تقطيع": ["fps", "performance"],
    "فريمات": ["fps"],
    "سرعه": ["speed"],
    "تسريع": ["optimization"],
    # graphics
    "شيدر": ["shaders"],
    "شيدرز": ["shaders"],
    "جرافيك": ["graphics"],
    "رسوميات": ["graphics"],
    "اضاءه": ["lighting"],
    "اناره": ["lighting"],
    "ظل": ["shadows"],
    # world content
    "خريطه": ["map"],
    "خرايط": ["map"],
    "ماب": ["map"],
    "عالم": ["world"],
    "عوالم": ["world"],
    "بيئه": ["biome"],
    "بايوم": ["biome"],
    "مغامره": ["adventure"],
    "استكشاف": ["exploration"],
    "دنجن": ["dungeon"],
    "دانجن": ["dungeon"],
    "قلعه": ["castle"],
    "قريه": ["village"],
    "مدينه": ["city"],
    "بحر": ["ocean"],
    "مياه": ["water"],
    # gameplay
    "سحر": ["magic"],
    "سحريه": ["magic"],
    "وحوش": ["mobs"],
    "موب": ["mobs"],
    "موبز": ["mobs"],
    "زومبي": ["zombie"],
    "بوس": ["boss"],
    "بوسات": ["boss"],
    "تنين": ["dragon"],
    "تنانين": ["dragon"],
    "اسلحه": ["weapons"],
    "سلاح": ["weapons"],
    "حمايه": ["armor"],
    "درع": ["armor"],
    "دروع": ["armor"],
    "طيران": ["flight"],
    "بناء": ["building"],
    "مزرعه": ["farming"],
    "زراعه": ["farming"],
    "صيد": ["fishing"],
    "طبخ": ["cooking"],
    "طعام": ["food"],
    "اثاث": ["furniture"],
    "بيوت": ["furniture"],
    "سيارات": ["cars"],
    "عربيات": ["cars"],
    # tech and storage
    "تخزين": ["storage"],
    "صناديق": ["storage"],
    "طاقه": ["energy"],
    "كهرباء": ["energy"],
    "الات": ["machines"],
    "ماكينات": ["machines"],
    "اوتوماتيك": ["automation"],
    "اتوماتيك": ["automation"],
    # interface and packaging
    "واجهه": ["hud"],
    "هود": ["hud"],
    "ميني ماب": ["minimap"],
    "سيرفر": ["server"],
    "سيرفرات": ["server"],
    "مودباك": ["modpack"],
    "مودباكس": ["modpack"],
    "ريسورس": ["resource pack"],
    "خامات": ["resource pack"],
    "باك": [],
    "داتاباك": ["datapack"],
    "داتاباكس": ["datapack"],
    # these add nothing to a query that is already filtered to mods
    "مود": [],
    "مودات": [],
    "مودز": [],
    "حزم": [],
    "اضافه": [],
    "اضافات": [],
}

# Words people put in front of the thing they want, which only add noise.
STOP = {"عايز", "عاوز", "ابغى", "اريد", "محتاج", "ببحث", "عن", "لي", "فى", "في",
        "على", "مع", "احسن", "افضل", "اجدد", "جديد", "جديده", "شغال", "حلو", "حلوه"}


def normalise(text):
    text = _DIACRITICS.sub("", text or "")
    text = text.translate(_CHARS)
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _strip_article(tok):
    return tok[2:] if tok.startswith("ال") and len(tok) > 3 else tok


def to_query(text):
    """Return (english_query, changed). english_query is the original text when
    nothing was recognised, so unknown names keep working."""
    original = (text or "").strip()
    out, recognised = [], False
    for tok in normalise(original).split():
        t = _strip_article(tok)
        if t in STOP:
            continue
        if t in WORDS:
            recognised = True
            for w in WORDS[t]:
                if w not in out:
                    out.append(w)
    if not recognised or not out:
        return original, False
    return " ".join(out), True


def is_browse(text):
    """True when the query is only packaging words ("مودات", "مودات شغالة"),
    which mean "show me mods" rather than anything Modrinth can match."""
    toks = [_strip_article(t) for t in normalise(text).split()]
    if not toks:
        return False
    return all(t in STOP or (t in WORDS and not WORDS[t]) for t in toks)


# Section words, so "شيدرز" searches shaders instead of hunting for the word
# "shaders" among mods.
SECTIONS = {
    "شيدر": "shader", "شيدرز": "shader",
    "ريسورس": "resourcepack", "خامات": "resourcepack", "ريسورسباك": "resourcepack",
    "مودباك": "modpack", "مودباكس": "modpack",
    "داتاباك": "datapack", "داتاباكس": "datapack",
}

SECTION_NAME = {"mod": "mods", "shader": "shaders", "resourcepack": "resourcepacks",
                "modpack": "modpacks", "datapack": "datapacks"}


def project_type(text):
    """The Modrinth project type the query is asking for; mods by default."""
    for tok in normalise(text).split():
        t = _strip_article(tok)
        if t in SECTIONS:
            return SECTIONS[t]
    return "mod"
