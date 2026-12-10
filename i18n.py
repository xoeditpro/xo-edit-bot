"""Two languages, one dict. Arabic is the default because his audience is Arabic."""

T = {
    "ar": {
        "welcome": ("أهلاً بيك في <b>CraftMods</b> 🧱\n\n"
                    "مكتبة محتوى ماينكرافت: مودات، حزم خامات، شيدرز، داتاباكس، مودباكس.\n"
                    "كل حاجة هنا حقيقية من Modrinth — مفيش حاجة مزيّفة."),
        "menu": "اختار قسم:",
        "choose_edition": "أهلاً 👋\nاختار نسختك الأول عشان أوريك المحتوى المناسب:",
        "current_choice": "نسختك الحالية: {ed} {v}\n",
        "ed_java": "☕ Java (كمبيوتر)",
        "ed_bedrock": "📱 Bedrock (موبايل / ويندوز)",
        "choose_version": "اختار نسخة ماينكرافت:",
        "version_set": "تمام، نسختك {v}",
        "bedrock_soon": ("📱 نسخة Bedrock\n\n"
                         "محتوى Bedrock (إضافات، خرائط، سكنات، تكستر باك) بيتضاف دلوقتي 🛠\n"
                         "لسه مش جاهز، ومش هعرضلك مكتبة فاضية. اختار Java دلوقتي، وأول ما Bedrock يخلص "
                         "هتلاقيه في نفس المكان."),
        "my_choice": "⚙️ نسختي",
        "no_version_results": "مفيش حاجة للنسخة {v} هنا، دي نتائج كل النسخ.",
        "sec_texturepacks": "🎨 تكستر باك",
        "sec_scripts": "📜 سكريبتات",
        "bedrock_en_note": "ℹ️ الوصف الإنجليزي لسه، العربي بيتجهز.",
        "bedrock_unavailable": "محتوى Bedrock مش متاح دلوقتي (المفتاح مش متظبط).",
        "file_line": "📦 <b>{name}</b> · {mb} ميجا",
        "file_caption": "📦 {name}",
        "no_file": "المشروع ده مفيش له ملف جاهز للتحميل دلوقتي.",
        "open_curseforge": "🌐 افتح على CurseForge",
        "sec_mods": "🧩 مودات",
        "sec_maps": "🗺️ خرائط",
        "sec_resourcepacks": "🎨 حزم خامات",
        "sec_shaders": "🌈 شيدرز",
        "sec_addons": "🐉 إضافات",
        "sec_skins": "🧍 سكنات",
        "sec_modpacks": "⚔️ حزم مودات",
        "sec_datapacks": "🔧 داتاباكس",
        "empty_maps": "🗺️ قسم الخرائط لسه فاضي.\nمفيش مصدر مجاني موثوق للخرائط، فمش هحط حاجة مزيّفة. هيتضاف من لوحة الإدارة.",
        "empty_skins": "🧍 قسم السكنات لسه فاضي.\nهيتضاف من لوحة الإدارة.",
        "addons": ("🐉 إضافات البيدروك بتتضاف دلوقتي 🛠\n"
                   "أول ما تخلص هتلاقيها هنا، ومش هعرضلك قسم فاضي."),
        "building": "⏳ بجيب الصفحة...",
        "no_results": "مفيش نتائج هنا.",
        "maybe_you_mean": "مفيش نتيجة بالظبط، يمكن تقصد:",
        "page_of": "صفحة {page} من {pages} · {total} نتيجة",
        "page_of_short": "صفحة {page} · {total} نتيجة",
        "results_n": "{total} نتيجة",
        "prev": "◀️ السابق",
        "next": "التالي ▶️",
        "back": "↩️ رجوع",
        "open_modrinth": "🌐 افتح على Modrinth",
        "download": "⬇️ تحميل",
        "send_file": "📥 ابعتلي الملف",
        "sending_file": "بجهز الملف...",
        "too_big": "الملف {mb} ميجا، أكبر من حد تيليجرام. حمله من الرابط.",
        "send_failed": "مش عارف أبعت الملف دلوقتي. جرب من رابط Modrinth.",
        "fetch_failed": "مش قادر أوصل لـ Modrinth دلوقتي. جرب تاني بعد لحظة 🙏",
        "versions": "📦 النسخ",
        "server_ready": "🖥 سيرفر جاهز",
        "donate": "❤️ ادعم البوت",
        "search": "🔍 بحث",
        "ask_search": "ابعت اسم اللي بتدور عليه.",
        "similar": "زي ده",
        "search_en": "بحث بالإنجليزي: {q}",
        "build_pack": "🧱 ابنِ باك مودات",
        "ask_platform": "نسخة اللعبة إيه؟",
        "java": "☕ Java Edition",
        "bedrock": "📱 Bedrock",
        "ask_version": "اختار نسخة ماينكرافت:",
        "ask_loader": "تمام، ماينكرافت {v}.\nاختار اللودر:",
        "ask_style": "آخر خطوة: نوع الباك؟",
        "lang_switched": "اللغة اتغيرت.",
        "stats": "📊 إحصائيات",
        "admin_only": "الأمر ده للإدارة بس.",
    },
    "en": {
        "welcome": ("Welcome to <b>CraftMods</b> 🧱\n\n"
                    "A Minecraft content library: mods, texture packs, shaders, datapacks, modpacks.\n"
                    "Everything here is real and comes from Modrinth."),
        "menu": "Pick a section:",
        "choose_edition": "Welcome 👋\nWhich edition are you playing?",
        "current_choice": "Your current choice: {ed} {v}\n",
        "ed_java": "☕ Java (PC)",
        "ed_bedrock": "📱 Bedrock (phone / Windows)",
        "choose_version": "Pick your Minecraft version:",
        "version_set": "Set to {v}",
        "bedrock_soon": ("📱 Bedrock\n\n"
                         "Bedrock content (addons, maps, skins, texture packs) is being added right now 🛠\n"
                         "It is not ready yet, and I will not show you an empty library. Pick Java for now; "
                         "Bedrock will appear in the same place when it is done."),
        "my_choice": "⚙️ My edition",
        "no_version_results": "Nothing for {v} here; showing every version.",
        "sec_texturepacks": "🎨 Texture packs",
        "sec_scripts": "📜 Scripts",
        "bedrock_en_note": "ℹ️ English summaries for now; Arabic is being prepared.",
        "bedrock_unavailable": "Bedrock content is unavailable right now (key not set).",
        "file_line": "📦 <b>{name}</b> · {mb} MB",
        "file_caption": "📦 {name}",
        "no_file": "This project has no ready file to download right now.",
        "open_curseforge": "🌐 Open on CurseForge",
        "sec_mods": "🧩 Mods",
        "sec_maps": "🗺️ Maps",
        "sec_resourcepacks": "🎨 Texture Packs",
        "sec_shaders": "🌈 Shaders",
        "sec_addons": "🐉 Addons",
        "sec_skins": "🧍 Skins",
        "sec_modpacks": "⚔️ Modpacks",
        "sec_datapacks": "🔧 Datapacks",
        "empty_maps": "🗺️ Maps is empty for now.\nThere is no trustworthy free source, so nothing fake goes in. It will be filled from the admin panel.",
        "empty_skins": "🧍 Skins is empty for now.\nIt will be filled from the admin panel.",
        "addons": ("🐉 Bedrock add-ons are not available yet.\n"
                   "They need a CurseForge key, which is still being applied for."),
        "building": "⏳ Loading...",
        "no_results": "Nothing here.",
        "maybe_you_mean": "No exact match. Did you mean:",
        "page_of": "Page {page} of {pages} · {total} results",
        "page_of_short": "Page {page} · {total} results",
        "results_n": "{total} results",
        "prev": "◀️ Prev",
        "next": "Next ▶️",
        "back": "↩️ Back",
        "open_modrinth": "🌐 Open on Modrinth",
        "download": "⬇️ Download",
        "send_file": "📥 Send me the file",
        "sending_file": "Preparing the file...",
        "too_big": "The file is {mb} MB, over Telegram's limit. Use the link.",
        "send_failed": "Could not send the file right now. Try the Modrinth link.",
        "fetch_failed": "Could not reach Modrinth right now. Try again in a moment.",
        "versions": "📦 Versions",
        "server_ready": "🖥 Ready server",
        "donate": "❤️ Support the bot",
        "search": "🔍 Search",
        "ask_search": "Send the name of what you are looking for.",
        "similar": "More like this",
        "search_en": "searched as: {q}",
        "build_pack": "🧱 Build a modpack",
        "ask_platform": "Which edition?",
        "java": "☕ Java Edition",
        "bedrock": "📱 Bedrock",
        "ask_version": "Pick a Minecraft version:",
        "ask_loader": "Minecraft {v}.\nPick the loader:",
        "ask_style": "Last step: what kind of pack?",
        "lang_switched": "Language switched.",
        "stats": "📊 Stats",
        "admin_only": "Admins only.",
    },
}

USER_LANG = {}       # chat_id -> "ar" | "en"   (moves into Postgres in stage 3)


def lang(chat_id):
    return USER_LANG.get(chat_id, "ar")


def t(chat_id, key, **kw):
    text = T[lang(chat_id)].get(key, key)
    return text.format(**kw) if kw else text

# Modrinth category slugs, in Arabic. Product and brand names (Fabric, Forge,
# NeoForge, Quilt, MMO, PvP, RPG, PBR) stay as they are, and anything missing
# from this table is shown exactly as Modrinth sends it.
CATEGORY_AR = {
    "adventure": "مغامرة", "adventure-mode": "طور المغامرة", "anarchy": "أناركي",
    "atmosphere": "أجواء", "audio": "صوت", "battle-royale": "باتل رويال", "bedwars": "بيدوارز",
    "blocks": "بلوكات", "bloom": "إضاءة بلوم", "bosses": "زعماء", "cartoon": "كرتوني",
    "challenging": "صعب", "classes": "كلاسات", "colored-lighting": "إضاءة ملوّنة",
    "combat": "قتال", "competitive": "تنافسي", "core-shaders": "شيدر أساسي",
    "creative-mode": "طور الإبداع", "creator-community": "مجتمع صنّاع المحتوى",
    "crossplay": "لعب مشترك", "cursed": "غريب", "custom-content": "محتوى مخصص",
    "decoration": "ديكور", "dungeons": "دنجن", "economy": "اقتصاد", "entities": "كائنات",
    "environment": "بيئة", "equipment": "عتاد", "factions": "فصائل", "fantasy": "فانتازيا",
    "foliage": "نباتات", "fonts": "خطوط", "food": "أكل", "game-mechanics": "آليات اللعب",
    "gens": "مولّدات", "gui": "واجهة", "hardcore-mode": "طور الهاردكور", "high": "جودة عالية",
    "items": "عناصر", "keep-inventory": "الاحتفاظ بالأغراض", "kitpvp": "كِت PvP",
    "kitchen-sink": "باك شامل", "library": "مكتبة برمجية", "lifesteal": "لايف ستيل",
    "lightweight": "خفيف", "locale": "ترجمة", "low": "جودة منخفضة", "magic": "سحر",
    "management": "إدارة", "media": "ميديا", "medium": "جودة متوسطة", "microgames": "ألعاب صغيرة",
    "minigame": "ميني جيم", "minigames": "ميني جيمز", "mobs": "وحوش", "modded": "مودّد",
    "models": "موديلات", "multiplayer": "لعب جماعي", "network": "شبكة سيرفرات",
    "offline-mode": "وضع أوفلاين", "oneblock": "ون بلوك", "op": "قوي جدًا",
    "optimization": "أداء", "parkour": "باركور", "path-tracing": "تتبع المسار",
    "personal-worlds": "عوالم شخصية", "plots": "أراضي", "pokemon": "بوكيمون",
    "potato": "أجهزة ضعيفة", "prison": "سجن", "questing": "مهام", "quests": "مهام",
    "racing": "سباقات", "realistic": "واقعي", "recording-smp": "SMP تسجيل",
    "reflections": "انعكاسات", "roleplay": "تقمّص أدوار", "screenshot": "تصوير",
    "semi-realistic": "شبه واقعي", "shadows": "ظلال", "simplistic": "بسيط",
    "skyblock": "سكاي بلوك", "social": "اجتماعي", "storage": "تخزين",
    "survival-mode": "طور البقاء", "teams": "فرق", "technical": "تقني",
    "technology": "تقنية", "themed": "بطابع معيّن", "towns": "بلدات",
    "transportation": "مواصلات", "tweaks": "تعديلات", "utility": "أدوات مساعدة",
    "vanilla-like": "زي الفانيلا", "whitelisted": "بقائمة مسموحين",
    "world-resets": "إعادة ضبط العالم", "worldgen": "توليد العالم",
}


def category(chat_id, slug):
    """Arabic name for a Modrinth category; the slug itself in English mode."""
    if lang(chat_id) != "ar":
        return slug
    return CATEGORY_AR.get(slug, slug)
