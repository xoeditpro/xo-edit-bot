"""Two languages, one dict. Arabic is the default because his audience is Arabic."""

T = {
    "ar": {
        "welcome": ("أهلاً بيك في <b>CraftMods</b> 🧱\n\n"
                    "مكتبة محتوى ماينكرافت: مودات، حزم خامات، شيدرز، داتاباكس، مودباكس.\n"
                    "كل حاجة هنا حقيقية من Modrinth — مفيش حاجة مزيّفة."),
        "menu": "اختار قسم:",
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
        "addons": ("🐉 إضافات البيدروك مش متاحة لسه.\n"
                   "محتاجة مفتاح CurseForge ولسه في الطلب."),
        "building": "⏳ بجيب الصفحة...",
        "no_results": "مفيش نتائج هنا.",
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
        "versions": "📦 النسخ",
        "server_ready": "🖥 سيرفر جاهز",
        "search": "🔍 بحث",
        "ask_search": "ابعت اسم اللي بتدور عليه.",
        "build_pack": "🧱 ابنِ باك مودات",
        "ask_platform": "نسخة اللعبة إيه؟",
        "java": "☕ Java Edition",
        "bedrock": "📱 Bedrock",
        "bedrock_soon": ("البيدروك مش متاح في البوت لسه 🙏\n"
                         "دلوقتي بجهز مودات نسخة Java بس (ملفات .jar)."),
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
        "versions": "📦 Versions",
        "server_ready": "🖥 Ready server",
        "search": "🔍 Search",
        "ask_search": "Send the name of what you are looking for.",
        "build_pack": "🧱 Build a modpack",
        "ask_platform": "Which edition?",
        "java": "☕ Java Edition",
        "bedrock": "📱 Bedrock",
        "bedrock_soon": ("Bedrock is not available in this bot yet 🙏\n"
                         "Right now it builds Java mods only (.jar files)."),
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
