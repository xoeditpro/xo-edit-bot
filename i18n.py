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
        "addons": ("🐉 الإضافات دي خاصة بنسخة Bedrock.\n"
                   "دوس \"⚙️ نسختي\" واختار Bedrock عشان تلاقي الإضافات والخرائط والسكنات "
                   "وتكستر باك من CurseForge."),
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
        "addons": ("🐉 Add-ons belong to the Bedrock edition.\n"
                   "Open \"⚙️ My edition\", pick Bedrock, and you get add-ons, maps, skins and "
                   "texture packs from CurseForge."),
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


# --- نظام البلاغات: مفاتيح عربية وإنجليزية ---
T["ar"].update({'tk_menu_button': '📩 الملاحظات والبلاغات', 'tk_menu_title': '📩 <b>الملاحظات والبلاغات</b>\n\nاختار نوع البلاغ من تحت، أو شوف بلاغاتك السابقة.\nكل بلاغ بيوصل للإدارة برقم، وتقدر تتابع حالته في أي وقت.', 'tk_kind_bug': '🐛 الإبلاغ عن خطأ في البوت', 'tk_kind_link': '📥 الإبلاغ عن رابط تحميل لا يعمل', 'tk_kind_mod': '🧩 الإبلاغ عن مود أو إضافة بها مشكلة', 'tk_kind_harmful': '⚠️ الإبلاغ عن محتوى مخالف أو ضار', 'tk_kind_feature': '💡 اقتراح ميزة جديدة', 'tk_kind_question': '❓ مشكلة أو استفسار', 'tk_kind_note': '✉️ إرسال ملاحظة عامة', 'tk_mine': '📋 متابعة بلاغاتي السابقة', 'tk_ask_details': '{kind}\n\nاكتب تفاصيل المشكلة بالتفصيل (من {min} لـ {max} حرف).\nكل ما تكتب أوضح، كل ما أقدر أساعد أسرع.', 'tk_details_short': 'الكلام قليل جدًا. اكتب تفاصيل أكتر (على الأقل {min} حرف).', 'tk_details_long': 'التفاصيل طويلة جدًا. اختصرها لأقل من {max} حرف.', 'tk_details_need_text': 'ابعت التفاصيل مكتوبة (نص) عشان أقدر أسجلها.', 'tk_details_saved': 'تمام، سجلت التفاصيل ✅\n\nلو عايز تبعت صورة (Screenshot) أو ملف أو فيديو قصير ابعته دلوقتي، لحد {n} مرفقات. المرفقات اختيارية.\n\nلما تخلص دوس "كمل".', 'tk_attach_added': '✅ اتضاف المرفق ({i}/{n}).\nتقدر تبعت مرفق تاني، أو دوس "كمل".', 'tk_attach_max': 'الحد الأقصى {n} مرفقات. دوس "كمل" عشان تكمل.', 'tk_attach_video_long': 'الفيديو {s} ثانية، وأقصى مدة {max} ثانية.', 'tk_attach_big': 'الملف {mb} ميجا، وأقصى حجم {max} ميجا.', 'tk_attach_bad': 'المرفق ده مش مدعوم. ابعت صورة، ملف، أو فيديو قصير.', 'tk_summary': '📋 <b>ملخص البلاغ قبل الإرسال</b>\n\n🏷 النوع: {kind}\n🕒 التاريخ: {date}\n📎 المرفقات: {n}\n\n📝 التفاصيل:\n{details}\n\nتحب أبعته للإدارة؟', 'tk_send': '✅ إرسال البلاغ', 'tk_edit': '✏️ تعديل التفاصيل', 'tk_cancel': '❌ إلغاء', 'tk_continue': '➡️ كمل', 'tk_sent': '✅ <b>تم استلام بلاغك بنجاح!</b>\nرقم البلاغ: <b>#{tid}</b>\n\nتقدر تتابع الحالة وردود الإدارة من قسم "📋 بلاغاتي السابقة".', 'tk_sent_ack': 'اتسجل بلاغ #{tid}', 'tk_cancelled': 'اتلغى، ومفيش حاجة اتبعتت.', 'tk_expired': 'البلاغ ده انتهت صلاحيته. ابدأ من الأول لو لسه محتاج تبعته.', 'tk_send_failed': 'مش قادر أسجل البلاغ دلوقتي. جرب تاني بعد لحظة 🙏', 'tk_dup': 'البلاغ ده وصلني بالفعل برقم #{tid}. استنى شوية قبل ما تبعت تاني.', 'tk_cooldown': 'استنى {s} ثانية قبل ما تبعت بلاغ جديد.', 'tk_hourly': 'وصلت الحد الأقصى للبلاغات في الساعة. جرب بعد شوية.', 'tk_daily': 'وصلت الحد الأقصى للبلاغات في اليوم. جرب بكرة.', 'tk_blocked': 'مش هينفع تبعت بلاغات جديدة من حسابك دلوقتي.', 'tk_mine_title': '📋 <b>بلاغاتك السابقة</b> ({n})\n\nاختار بلاغ عشان تشوف تفاصيله وردود الإدارة.', 'tk_mine_empty': 'مفيش بلاغات سابقة عندك.', 'tk_detail': '🎫 <b>بلاغ #{tid}</b>\n\n🏷 النوع: {kind}\n📌 الحالة: {status}\n🕒 التاريخ: {date}\n🔄 آخر تحديث: {updated}\n📎 المرفقات: {n}\n\n📝 التفاصيل:\n{details}\n\n💬 ردود الإدارة:\n{replies}', 'tk_no_replies': 'مفيش ردود لسه.', 'tk_not_found': 'مش لاقي البلاغ ده.', 'tk_new_reply': '📬 <b>رد جديد على بلاغك #{tid}</b>\n\n{body}', 'tk_status_changed': '🔄 حالة بلاغك #{tid} بقت: {status}', 'adm_panel_button': '📩 إدارة البلاغات', 'adm_panel_title': '📩 <b>إدارة البلاغات</b>', 'adm_panel_counts': '📊 كل البلاغات: {total} · النهارده: {today} · محظورين: {blocked}', 'adm_backend': '🗄 التخزين: {backend}', 'adm_v_all': '📥 كل البلاغات', 'adm_v_new': '🆕 الجديدة', 'adm_v_review': '🟡 قيد المراجعة', 'adm_v_working': '🔵 جاري العمل عليها', 'adm_v_solved': '🟢 المحلولة', 'adm_v_rejected': '🔴 المرفوضة', 'adm_v_user': '👤 بلاغات المستخدم {uid}', 'adm_list_head': '📩 <b>{title}</b>\n\nالعدد: {n} · صفحة {page} من {pages} · الترتيب: {order}', 'adm_list_empty': 'مفيش بلاغات في: {title}', 'adm_order_desc': 'الأحدث الأول', 'adm_order_asc': 'الأقدم الأول', 'adm_order_button': '🔄 ترتيب بالتاريخ', 'adm_kinds_button': '🏷 تصفية بالنوع', 'adm_kindmenu': '🏷 اختار النوع:', 'adm_search_id': '🔍 بحث برقم البلاغ', 'adm_search_user': '🔍 بحث بـ Telegram ID', 'adm_search_id_ask': 'ابعت رقم البلاغ (مثال: 1001).', 'adm_search_user_ask': 'ابعت Telegram ID بتاع المستخدم.', 'adm_search_bad': 'المدخل لازم يكون رقم.', 'adm_stats_button': '📊 إحصائيات', 'adm_stats_title': '📊 <b>إحصائيات البلاغات</b>', 'adm_blocked_button': '🚫 المحظورين', 'adm_blocked_title': '🚫 <b>المستخدمين المحظورين من البلاغات</b>', 'adm_blocked_empty': 'مفيش مستخدمين محظورين.', 'adm_unblock_button': '✅ فك الحظر عن {uid}', 'adm_unblocked': 'اتفك الحظر عن {uid}', 'adm_ticket': '📩 <b>بلاغ #{tid}</b>\n\n👤 الاسم: {name}\n🔗 اليوزر: {user}\n🆔 Telegram ID: {uid}\n🏷 النوع: {kind}\n📌 الحالة: {status}\n📝 العنوان: {title}\n🕒 التاريخ: {date}\n🔄 آخر تحديث: {updated}\n📎 المرفقات: {n}\n\n📝 التفاصيل:\n{details}', 'adm_note_line': '🗒 ملاحظة داخلية: {note}', 'adm_replies_line': '💬 الردود:\n{body}', 'adm_accept': '✅ قبول', 'adm_review': '🔍 قيد المراجعة', 'adm_solved': '✔️ تم الحل', 'adm_reject': '❌ رفض', 'adm_reply': '💬 الرد على المستخدم', 'adm_note': '🗒 ملاحظة داخلية', 'adm_block_button': '🚫 حظر البلاغات المزعجة', 'adm_reply_ask': 'اكتب الرد اللي هيوصل للمستخدم في بلاغ #{tid}.', 'adm_reply_empty': 'الرد فاضي. اكتب نص الرد.', 'adm_reply_sent': '✅ الرد اتبعت للمستخدم في بلاغ #{tid} واتسجل.', 'adm_reply_again': '💬 رد تاني', 'adm_note_ask': 'اكتب الملاحظة الداخلية لبلاغ #{tid} (المستخدم مش هيشوفها).', 'adm_note_empty': 'الملاحظة فاضية.', 'adm_note_saved': '✅ الملاحظة اتسجلت على بلاغ #{tid}.', 'adm_status_set': '🔄 بلاغ #{tid} بقى: {status}', 'adm_no_ticket': 'مفيش بلاغ بالرقم #{tid}.', 'adm_blocked': '🚫 المستخدم {uid} اتحظر من إرسال بلاغات جديدة.', 'adm_block_self': 'مينفعش تحظر حسابك.', 'adm_cancelled': 'اتلغى.', 'adm_attach_caption': '📎 مرفق {i} من {n} {name}', 'adm_attach_failed': '⚠️ مش قادر أبعت مرفق {i} ({name}) من جديد، بس الـ File ID متسجل.'})
T["en"].update({'tk_menu_button': '📩 Notes & reports', 'tk_menu_title': '📩 <b>Notes and reports</b>\n\nPick a report kind below, or check your earlier reports.\nEvery report gets a number and you can follow its status any time.', 'tk_kind_bug': '🐛 Report a bot bug', 'tk_kind_link': '📥 Report a broken download link', 'tk_kind_mod': '🧩 Report a mod or add-on problem', 'tk_kind_harmful': '⚠️ Report harmful or abusive content', 'tk_kind_feature': '💡 Suggest a feature', 'tk_kind_question': '❓ Problem or question', 'tk_kind_note': '✉️ Send a general note', 'tk_mine': '📋 My earlier reports', 'tk_ask_details': '{kind}\n\nDescribe the problem in detail ({min} to {max} characters).\nThe clearer it is, the faster it can be fixed.', 'tk_details_short': 'That is too short. Add more detail (at least {min} characters).', 'tk_details_long': 'That is too long. Keep it under {max} characters.', 'tk_details_need_text': 'Send the details as text so they can be recorded.', 'tk_details_saved': 'Saved ✅\n\nYou can send a screenshot, a file or a short video now, up to {n} attachments. Attachments are optional.\n\nTap "Continue" when you are done.', 'tk_attach_added': '✅ Attachment added ({i}/{n}).\nSend another, or tap "Continue".', 'tk_attach_max': 'The limit is {n} attachments. Tap "Continue".', 'tk_attach_video_long': 'That video is {s}s; the limit is {max}s.', 'tk_attach_big': 'That file is {mb} MB; the limit is {max} MB.', 'tk_attach_bad': 'That attachment is not supported. Send a photo, a file or a short video.', 'tk_summary': '📋 <b>Report summary</b>\n\n🏷 Kind: {kind}\n🕒 Date: {date}\n📎 Attachments: {n}\n\n📝 Details:\n{details}\n\nSend it to the admin?', 'tk_send': '✅ Send the report', 'tk_edit': '✏️ Edit the details', 'tk_cancel': '❌ Cancel', 'tk_continue': '➡️ Continue', 'tk_sent': '✅ <b>Your report was received!</b>\nTicket number: <b>#{tid}</b>\n\nFollow its status and admin replies in "📋 My earlier reports".', 'tk_sent_ack': 'Report #{tid} saved', 'tk_cancelled': 'Cancelled. Nothing was sent.', 'tk_expired': 'This report expired. Start again if you still need to send it.', 'tk_send_failed': 'Could not save the report right now. Try again in a moment.', 'tk_dup': 'That report already reached me as #{tid}. Wait a bit before sending again.', 'tk_cooldown': 'Wait {s}s before sending another report.', 'tk_hourly': 'You reached the hourly report limit. Try again later.', 'tk_daily': 'You reached the daily report limit. Try again tomorrow.', 'tk_blocked': 'Your account cannot send new reports right now.', 'tk_mine_title': '📋 <b>Your earlier reports</b> ({n})\n\nPick one to see its details and replies.', 'tk_mine_empty': 'You have no earlier reports.', 'tk_detail': '🎫 <b>Report #{tid}</b>\n\n🏷 Kind: {kind}\n📌 Status: {status}\n🕒 Date: {date}\n🔄 Last update: {updated}\n📎 Attachments: {n}\n\n📝 Details:\n{details}\n\n💬 Admin replies:\n{replies}', 'tk_no_replies': 'No replies yet.', 'tk_not_found': 'Report not found.', 'tk_new_reply': '📬 <b>New reply on report #{tid}</b>\n\n{body}', 'tk_status_changed': '🔄 Report #{tid} is now: {status}', 'adm_panel_button': '📩 Reports admin', 'adm_panel_title': '📩 <b>Reports admin</b>', 'adm_panel_counts': '📊 All: {total} · Today: {today} · Blocked: {blocked}', 'adm_backend': '🗄 Storage: {backend}', 'adm_v_all': '📥 All reports', 'adm_v_new': '🆕 New', 'adm_v_review': '🟡 Under review', 'adm_v_working': '🔵 In progress', 'adm_v_solved': '🟢 Solved', 'adm_v_rejected': '🔴 Rejected', 'adm_v_user': '👤 Reports from user {uid}', 'adm_list_head': '📩 <b>{title}</b>\n\nTotal: {n} · page {page} of {pages} · order: {order}', 'adm_list_empty': 'No reports in: {title}', 'adm_order_desc': 'newest first', 'adm_order_asc': 'oldest first', 'adm_order_button': '🔄 Sort by date', 'adm_kinds_button': '🏷 Filter by kind', 'adm_kindmenu': '🏷 Pick a kind:', 'adm_search_id': '🔍 Search by ticket number', 'adm_search_user': '🔍 Search by Telegram ID', 'adm_search_id_ask': 'Send the ticket number (for example 1001).', 'adm_search_user_ask': "Send the user's Telegram ID.", 'adm_search_bad': 'That has to be a number.', 'adm_stats_button': '📊 Stats', 'adm_stats_title': '📊 <b>Report stats</b>', 'adm_blocked_button': '🚫 Blocked users', 'adm_blocked_title': '🚫 <b>Users blocked from reports</b>', 'adm_blocked_empty': 'No blocked users.', 'adm_unblock_button': '✅ Unblock {uid}', 'adm_unblocked': 'Unblocked {uid}', 'adm_ticket': '📩 <b>Report #{tid}</b>\n\n👤 Name: {name}\n🔗 Username: {user}\n🆔 Telegram ID: {uid}\n🏷 Kind: {kind}\n📌 Status: {status}\n📝 Title: {title}\n🕒 Date: {date}\n🔄 Last update: {updated}\n📎 Attachments: {n}\n\n📝 Details:\n{details}', 'adm_note_line': '🗒 Internal note: {note}', 'adm_replies_line': '💬 Replies:\n{body}', 'adm_accept': '✅ Accept', 'adm_review': '🔍 Under review', 'adm_solved': '✔️ Solved', 'adm_reject': '❌ Reject', 'adm_reply': '💬 Reply to the user', 'adm_note': '🗒 Internal note', 'adm_block_button': '🚫 Block spam reports', 'adm_reply_ask': 'Write the reply that goes to the user on report #{tid}.', 'adm_reply_empty': 'The reply is empty.', 'adm_reply_sent': '✅ Reply sent to the user and stored on report #{tid}.', 'adm_reply_again': '💬 Reply again', 'adm_note_ask': 'Write the internal note for report #{tid} (the user never sees it).', 'adm_note_empty': 'The note is empty.', 'adm_note_saved': '✅ Note saved on report #{tid}.', 'adm_status_set': '🔄 Report #{tid} is now: {status}', 'adm_no_ticket': 'No report with number #{tid}.', 'adm_blocked': '🚫 User {uid} is blocked from sending new reports.', 'adm_block_self': 'You cannot block your own account.', 'adm_cancelled': 'Cancelled.', 'adm_attach_caption': '📎 Attachment {i} of {n} {name}', 'adm_attach_failed': '⚠️ Could not resend attachment {i} ({name}); its File ID is stored.'})
