"""كل نصوص Premium في مكان واحد.

عربي افتراضي زي باقي البوت، وإنجليزي لنفس المفاتيح عشان اللي بدّل اللغة ما
يلاقيش فراغات. أسماء المنتجات (Premium, Stars) بتفضل زي ما هي.
"""
import i18n

T = {
    "ar": {
        "pm_menu": "👑 عضوية Premium",
        "pm_title": "👑 <b>عضوية Premium — دائمة</b>",
        "pm_intro": ("دفعة واحدة، ومفيش تجديد شهري ولا سنوي، ومفيش تاريخ انتهاء.\n"
                     "العضوية مربوطة بحساب تيليجرام بتاعك، فلو غيّرت الجهاز ترجعها "
                     "بنفس الحساب."),
        "pm_compare": ("<b>المجاني</b>\n"
                       "• تصفح وتحميل كل المحتوى: مودات، خرائط، سكنات، تكستر باك، سكريبتات\n"
                       "• البحث الأساسي والنسخ والإصدارات\n"
                       "• حتى {free_fav} مفضلة\n\n"
                       "<b>Premium (مدى الحياة)</b>\n"
                       "• حتى {prem_fav} مفضلة بترجعلك على أي جهاز\n"
                       "• شارة Premium في ملفك\n"
                       "• أولوية في مراجعة الاقتراحات\n"
                       "• المحتوى المميز اللي الإدارة تختاره\n"
                       "• قريبًا: فلاتر بحث متقدمة، تنبيهات تحديث المفضلة، مكتبة شروحات، "
                       "ومساعد ذكي"),
        "pm_free_note": "المحتوى كله مجاني للجميع. Premium بيضيف مميزات، مش بيقفل محتوى.",
        "pm_price": "💰 السعر: <b>{stars} نجمة</b> — دفعة واحدة (Telegram Stars)",
        "pm_price_unset": "💰 السعر لسه بيتحدد، هتلاقيه هنا أول ما يتظبط.",
        "pm_buy": "💳 اشترك الآن",
        "pm_verify": "✅ تحقق من الدفع",
        "pm_restore": "🔄 استعادة العضوية",
        "pm_profile": "👤 ملفي",
        "pm_fav": "⭐ مفضلاتي",
        "pm_back": "رجوع",
        "pm_active": "👑 أنت عضو Premium — شكرًا لك 💛",
        "pm_active_since": "من {date} · رقم العضوية <code>{mid}</code>",
        "pm_not_active": "أنت على الحساب المجاني.",
        "pm_closed": "الاشتراك مش مفتوح دلوقتي، جرّب تاني بعد شوية.",
        "pm_manual": "🏦 تحويل يدوي (مراجعة الإدارة)",
        "pm_manual_note": ("حوّل المبلغ على البيانات اللي فوق، وبعدها ابعتلنا رقم العملية.\n"
                           "⚠️ صورة الإيصال لوحدها مش دليل كفاية، لازم رقم العملية."),
        "pm_manual_off": "التحويل اليدوي مقفول دلوقتي.",
        "pm_ask_ref": "ابعت رقم العملية أو مرجع التحويل (أرقام وحروف، 4 حروف على الأقل).",
        "pm_ref_short": "المرجع قصير أوي، ابعت رقم العملية كامل.",
        "pm_order_made": ("✅ وصل طلب الاشتراك رقم <b>#{oid}</b>\n"
                          "هيراجعه الأدمن، وهتلاقي رد هنا في البوت."),
        "pm_dup_ref": "المرجع ده مستخدم قبل كده في طلب تاني.",
        "pm_already": "أنت عضو Premium بالفعل 👑",
        "pm_paid_ok": ("🎉 تم تفعيل Premium مدى الحياة!\n"
                       "رقم العضوية: <code>{mid}</code>\n"
                       "تقدر تلاقي كل حاجة من 👑 عضوية Premium."),
        "pm_paid_dup": "الدفعة دي اتفعلت قبل كده، ومفيش خصم تاني.",
        "pm_paid_problem": ("وصلت الدفعة ✅ بس حصلت مشكلة في التفعيل التلقائي.\n"
                            "الدفعة متسجلة على حسابك، والعضوية هتتفعل يدوي في أقرب وقت.\n"
                            "لو التأخير طال، كلّم الدعم من /paysupport."),
        "pm_restore_ok": "✅ لقيت عضويتك: Premium مدى الحياة، رقم <code>{mid}</code>.",
        "pm_restore_none": "مفيش عضوية Premium على الحساب ده.",
        "pm_gate": ("🔒 <b>هذه الميزة متاحة لأعضاء Premium فقط</b>\n\n"
                    "{why}\n\n"
                    "المحتوى كله لسه مجاني، Premium بيضيف مميزات على الحساب."),
        "pm_gate_fav": "المفضلة المجانية بتشيل {free} عناصر. Premium بيوصلها لـ {prem}.",
        "pm_gate_see": "👑 شوف المميزات",
        "pm_gate_buy": "💳 اشترك",
        "pm_fav_added": "⭐ اتضافت للمفضلة ({n}/{max})",
        "pm_fav_dup": "العنصر ده في المفضلة بالفعل.",
        "pm_fav_full": "المفضلة وصلت الحد ({max}).",
        "pm_fav_empty": "مفضلتك فاضية. افتح أي عنصر ودوس ⭐.",
        "pm_fav_removed": "🗑 اتشالت من المفضلة.",
        "pm_fav_title": "⭐ <b>مفضلاتي</b> ({n}/{max})",
        "pm_fav_add": "⭐ ضيف للمفضلة",
        "pm_fav_del": "🗑 شيل من المفضلة",
        "pm_profile_title": "👤 <b>ملفي</b>",
        "pm_profile_body": ("الحساب: {kind}\n"
                            "المفضلة: {fav}/{max}\n"
                            "النسخة: {ed}\n"
                            "المعرف: <code>{uid}</code>"),
        "pm_kind_premium": "👑 Premium (مدى الحياة)",
        "pm_kind_free": "مجاني",
        "pm_ai_off": "🤖 المساعد الذكي لسه مقفول (محتاج تفعيل ومفتاح API).",
        "pm_terms": ("العضوية دائمة، مفيش تجديد تلقائي ومفيش انتهاء بالوقت. "
                     "الاسترداد بيتم قبل التفعيل فقط. أي مميزة تعتمد على خدمة خارجية "
                     "ممكن تتغير لو الخدمة نفسها اتغيرت."),
        "pm_ticket_hint": "لو حصلت مشكلة في الدفع: /paysupport",
    },
    "en": {
        "pm_menu": "👑 Premium membership",
        "pm_title": "👑 <b>Premium membership — lifetime</b>",
        "pm_intro": ("One payment. No monthly or yearly renewal, no expiry date. "
                     "The membership is tied to your Telegram account, so a new device "
                     "gets it back with the same account."),
        "pm_compare": ("<b>Free</b>\n"
                       "• Browse and download everything: mods, maps, skins, texture packs, scripts\n"
                       "• Basic search, editions and versions\n"
                       "• Up to {free_fav} favourites\n\n"
                       "<b>Premium (lifetime)</b>\n"
                       "• Up to {prem_fav} favourites that follow you across devices\n"
                       "• Premium badge on your profile\n"
                       "• Priority on content suggestions\n"
                       "• Premium picks chosen by the admin\n"
                       "• Coming: advanced filters, update alerts, guide library, AI assistant"),
        "pm_free_note": "All content stays free for everyone. Premium adds features, never content.",
        "pm_price": "💰 Price: <b>{stars} Stars</b> — one time (Telegram Stars)",
        "pm_price_unset": "💰 The price is not set yet; it will show here once it is.",
        "pm_buy": "💳 Subscribe",
        "pm_verify": "✅ Verify payment",
        "pm_restore": "🔄 Restore membership",
        "pm_profile": "👤 My profile",
        "pm_fav": "⭐ My favourites",
        "pm_back": "Back",
        "pm_active": "👑 You are a Premium member — thank you 💛",
        "pm_active_since": "since {date} · membership <code>{mid}</code>",
        "pm_not_active": "You are on the free account.",
        "pm_closed": "Subscriptions are closed right now, try again later.",
        "pm_manual": "🏦 Manual transfer (admin review)",
        "pm_manual_note": ("Transfer the amount using the details above, then send the "
                           "transaction reference.\n⚠️ A receipt image alone is not proof."),
        "pm_manual_off": "Manual transfer is off right now.",
        "pm_ask_ref": "Send the transaction reference (at least 4 characters).",
        "pm_ref_short": "That reference is too short.",
        "pm_order_made": "✅ Subscription request <b>#{oid}</b> received. The admin will review it.",
        "pm_dup_ref": "That reference was already used.",
        "pm_already": "You are already a Premium member 👑",
        "pm_paid_ok": "🎉 Premium is active, lifetime. Membership <code>{mid}</code>.",
        "pm_paid_dup": "That payment was already activated.",
        "pm_paid_problem": ("Payment received, but automatic activation hit a problem.\n"
                            "The charge is recorded on your account and Premium will be "
                            "activated manually shortly.\n"
                            "If it takes long, contact support with /paysupport."),
        "pm_restore_ok": "✅ Found it: Premium lifetime, <code>{mid}</code>.",
        "pm_restore_none": "No Premium membership on this account.",
        "pm_gate": ("🔒 <b>This feature is for Premium members only</b>\n\n{why}\n\n"
                    "All content stays free; Premium adds account features."),
        "pm_gate_fav": "The free list holds {free}. Premium raises it to {prem}.",
        "pm_gate_see": "👑 See the features",
        "pm_gate_buy": "💳 Subscribe",
        "pm_fav_added": "⭐ Added to favourites ({n}/{max})",
        "pm_fav_dup": "Already in your favourites.",
        "pm_fav_full": "Your favourites are full ({max}).",
        "pm_fav_empty": "No favourites yet. Open an item and tap ⭐.",
        "pm_fav_removed": "🗑 Removed from favourites.",
        "pm_fav_title": "⭐ <b>My favourites</b> ({n}/{max})",
        "pm_fav_add": "⭐ Add to favourites",
        "pm_fav_del": "🗑 Remove from favourites",
        "pm_profile_title": "👤 <b>My profile</b>",
        "pm_profile_body": ("Account: {kind}\nFavourites: {fav}/{max}\nEdition: {ed}\n"
                            "ID: <code>{uid}</code>"),
        "pm_kind_premium": "👑 Premium (lifetime)",
        "pm_kind_free": "Free",
        "pm_ai_off": "🤖 The assistant is off (needs enabling and an API key).",
        "pm_terms": ("Lifetime membership, no automatic renewal, no expiry by time. "
                     "Refunds only before activation. Features that depend on an external "
                     "service can change if that service changes."),
        "pm_ticket_hint": "Payment trouble: /paysupport",
    },
}


def t(chat_id, key, **kw):
    table = T.get(i18n.lang(chat_id)) or T["ar"]
    text = table.get(key) or T["ar"].get(key, key)
    return text.format(**kw) if kw else text
