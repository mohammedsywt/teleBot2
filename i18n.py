"""
i18n.py - كل نصوص البوت بالعربي والإنجليزي.
لإضافة نص جديد: أضف مفتاح جديد هون، وبعدها استعمله بـ t(lang, "key").
"""
import config

TEXTS = {
    "welcome": {
        "ar": "أهلاً <b>{name}</b> 👋\nأنا بوت متعدد المهام، اختار من القائمة تحت أو اكتب /help.",
        "en": "Hi <b>{name}</b> 👋\nI'm a multi-purpose bot. Pick from the menu below or type /help.",
    },
    "help": {
        "ar": (
            "📖 <b>الأوامر المتاحة</b>\n\n"
            "/start - القائمة الرئيسية\n"
            "/help - هاي القائمة\n"
            "/id - عرض الآيدي تبعك\n"
            "/lang - تغيير اللغة\n"
            "/about - عن البوت\n"
            "/feedback نص - ابعت ملاحظة للأدمن\n\n"
            "🛠 <b>أدوات</b>: /weather /crypto /calc /password /qr /prayer /adhkar\n"
            "🎲 <b>تسلية</b>: /quote"
        ),
        "en": (
            "📖 <b>Available commands</b>\n\n"
            "/start - Main menu\n"
            "/help - This list\n"
            "/id - Show your ID\n"
            "/lang - Change language\n"
            "/about - About the bot\n"
            "/feedback text - Send feedback to the admin\n\n"
            "🛠 <b>Tools</b>: /weather /crypto /calc /password /qr /prayer /adhkar\n"
            "🎲 <b>Fun</b>: /quote"
        ),
    },
    "tools_help": {
        "ar": (
            "🛠 <b>الأدوات</b>\n\n"
            "🌤 <code>/weather حمص</code> - الطقس\n"
            "💰 <code>/crypto btc</code> - سعر عملة رقمية\n"
            "🧮 <code>/calc 2*(3+4)</code> - آلة حاسبة\n"
            "🔐 <code>/password 16</code> - كلمة سر قوية\n"
            "🔳 <code>/qr نص أو رابط</code> - باركود QR\n"
            "🕌 <code>/prayer</code> - أوقات الصلاة في حمص\n"
            "📿 <code>/adhkar صباح</code> - أذكار حسب الفئة أو الكل"
        ),
        "en": (
            "🛠 <b>Tools</b>\n\n"
            "🌤 <code>/weather Homs</code> - Weather\n"
            "💰 <code>/crypto btc</code> - Crypto price\n"
            "🧮 <code>/calc 2*(3+4)</code> - Calculator\n"
            "🔐 <code>/password 16</code> - Strong password\n"
            "🔳 <code>/qr text or link</code> - QR code\n"
            "🕌 <code>/prayer</code> - Prayer times in Homs\n"
            "📿 <code>/adhkar morning</code> - Adhkar by category or all"
        ),
    },
    "fun_help": {
        "ar": (
            "🎲 <b>تسلية</b>\n\n"
            "/quote - اقتباس"
        ),
        "en": (
            "🎲 <b>Fun</b>\n\n"
            "/quote - A quote"
        ),
    },
    "about": {
        "ar": "🤖 بوت متعدد المهام مبني بـ Python و pyTelegramBotAPI.",
        "en": "🤖 A multi-purpose bot built with Python & pyTelegramBotAPI.",
    },
    "choose_lang": {"ar": "🌐 اختار اللغة:", "en": "🌐 Choose your language:"},
    "lang_set": {"ar": "✅ تم تغيير اللغة للعربية", "en": "✅ Language changed to English"},
    "your_id": {
        "ar": "🆔 الآيدي تبعك: <code>{uid}</code>\n💬 آيدي المحادثة: <code>{cid}</code>",
        "en": "🆔 Your ID: <code>{uid}</code>\n💬 Chat ID: <code>{cid}</code>",
    },
    "feedback_usage": {
        "ar": "اكتب ملاحظتك بعد الأمر، مثال:\n<code>/feedback البوت رائع!</code>",
        "en": "Write your feedback after the command, e.g.:\n<code>/feedback Great bot!</code>",
    },
    "feedback_sent": {"ar": "✅ وصلت ملاحظتك للأدمن، شكراً إلك!", "en": "✅ Your feedback was sent to the admin. Thanks!"},
    "unknown": {
        "ar": "ما فهمت عليك 🤔 جرّب /help أو اختار من القائمة:",
        "en": "I didn't get that 🤔 Try /help or pick from the menu:",
    },
    "error": {"ar": "⚠️ صار خطأ، جرّب مرة ثانية بعد شوي.", "en": "⚠️ Something went wrong, please try again shortly."},
    "admin_only": {"ar": "⛔ هذا الأمر للأدمن فقط.", "en": "⛔ This command is for admins only."},
    # --- buttons ---
    "btn_tools": {"ar": "🛠 أدوات", "en": "🛠 Tools"},
    "btn_fun": {"ar": "🎲 تسلية", "en": "🎲 Fun"},
    "btn_help": {"ar": "📖 مساعدة", "en": "📖 Help"},
    "btn_lang": {"ar": "🌐 اللغة", "en": "🌐 Language"},
    "btn_back": {"ar": "🔙 رجوع", "en": "🔙 Back"},
    # --- tools ---
    "weather_usage": {"ar": "اكتب اسم المدينة، مثال:\n<code>/weather حمص</code>", "en": "Type a city name, e.g.:\n<code>/weather Homs</code>"},
    "weather_notfound": {"ar": "🔍 ما لقيت مدينة بهالاسم.", "en": "🔍 City not found."},
    "weather_result": {
        "ar": "📍 <b>{city}</b>{country}\n{desc}\n🌡 الحرارة: <b>{temp}°C</b> (تبان {feels}°C)\n💧 الرطوبة: {hum}%\n💨 الرياح: {wind} كم/س",
        "en": "📍 <b>{city}</b>{country}\n{desc}\n🌡 Temp: <b>{temp}°C</b> (feels {feels}°C)\n💧 Humidity: {hum}%\n💨 Wind: {wind} km/h",
    },
    "crypto_usage": {"ar": "مثال:\n<code>/crypto btc</code>\nمدعوم: btc eth bnb sol xrp ada doge ton ltc trx dot", "en": "Example:\n<code>/crypto btc</code>\nSupported: btc eth bnb sol xrp ada doge ton ltc trx dot"},
    "crypto_unknown": {"ar": "🔍 عملة غير معروفة. جرّب: btc eth sol ...", "en": "🔍 Unknown coin. Try: btc eth sol ..."},
    "crypto_result": {
        "ar": "💰 <b>{name}</b>\nالسعر: <b>${price}</b>\nالتغير خلال 24 ساعة: {arrow} {change}%",
        "en": "💰 <b>{name}</b>\nPrice: <b>${price}</b>\n24h change: {arrow} {change}%",
    },
    "calc_usage": {"ar": "مثال:\n<code>/calc 2*(3+4)</code>\nمدعوم: + - * / // % ** sqrt sin cos tan log pi e", "en": "Example:\n<code>/calc 2*(3+4)</code>\nSupported: + - * / // % ** sqrt sin cos tan log pi e"},
    "calc_bad": {"ar": "❌ عملية غير صالحة.", "en": "❌ Invalid expression."},
    "calc_result": {"ar": "🧮 <code>{expr}</code> = <b>{res}</b>", "en": "🧮 <code>{expr}</code> = <b>{res}</b>"},
    "password_result": {"ar": "🔐 كلمة السر:\n<code>{pw}</code>", "en": "🔐 Your password:\n<code>{pw}</code>"},
    "qr_usage": {"ar": "اكتب النص أو الرابط:\n<code>/qr https://example.com</code>", "en": "Type the text or link:\n<code>/qr https://example.com</code>"},
    "prayer_result": {
        "ar": (
            "🕌 <b>أوقات الصلاة في حمص</b>\n"
            "📅 {date} ({hijri})\n\n"
            "🌅 الفجر: <b>{fajr}</b>\n"
            "☀️ الشروق: <b>{sunrise}</b>\n"
            "🕛 الظهر: <b>{dhuhr}</b>\n"
            "🕒 العصر: <b>{asr}</b>\n"
            "🌇 المغرب: <b>{maghrib}</b>\n"
            "🌙 العشاء: <b>{isha}</b>"
        ),
        "en": (
            "🕌 <b>Prayer Times in Homs</b>\n"
            "📅 {date}\n\n"
            "🌅 Fajr: <b>{fajr}</b>\n"
            "☀️ Sunrise: <b>{sunrise}</b>\n"
            "🕛 Dhuhr: <b>{dhuhr}</b>\n"
            "🕒 Asr: <b>{asr}</b>\n"
            "🌇 Maghrib: <b>{maghrib}</b>\n"
            "🌙 Isha: <b>{isha}</b>"
        ),
    },
    "adhkar_usage": {
        "ar": (
            "اكتب فئة الأذكار أو اتركه فارغاً لعرض الكل:\n"
            "<code>/adhkar صباح</code> | <code>/adhkar مساء</code> | <code>/adhkar نوم</code> | <code>/adhkar الصلاة</code>"
        ),
        "en": (
            "Specify a category or leave empty for all:\n"
            "<code>/adhkar morning</code> | <code>/adhkar evening</code> | <code>/adhkar sleep</code> | <code>/adhkar after_prayer</code>"
        ),
    },
    "net_error": {"ar": "🌐 تعذّر الاتصال بالخدمة حالياً، جرّب لاحقاً.", "en": "🌐 Couldn't reach the service right now, try later."},
    # --- admin ---
    "stats": {
        "ar": "📊 <b>إحصائيات البوت</b>\n\n👥 المستخدمين: <b>{total}</b>\n🟢 نشطين (24س): <b>{active}</b>\n🆕 جدد (24س): <b>{new_today}</b>\n🚫 محظورين: <b>{banned}</b>\n💬 الرسائل: <b>{messages}</b>",
        "en": "📊 <b>Bot stats</b>\n\n👥 Users: <b>{total}</b>\n🟢 Active (24h): <b>{active}</b>\n🆕 New (24h): <b>{new_today}</b>\n🚫 Banned: <b>{banned}</b>\n💬 Messages: <b>{messages}</b>",
    },
    "admin_help": {
        "ar": (
            "👑 <b>أوامر الأدمن</b>\n\n"
            "/stats - إحصائيات\n"
            "/broadcast نص - رسالة لكل المستخدمين (أو رد على رسالة)\n"
            "/ban آيدي - حظر\n"
            "/unban آيدي - فك حظر\n"
            "/backup - نسخة من قاعدة البيانات"
        ),
        "en": (
            "👑 <b>Admin commands</b>\n\n"
            "/stats - Statistics\n"
            "/broadcast text - Message all users (or reply to a message)\n"
            "/ban id - Ban a user\n"
            "/unban id - Unban a user\n"
            "/backup - Database backup"
        ),
    },
    "broadcast_usage": {"ar": "اكتب النص بعد الأمر أو رد على رسالة بـ /broadcast", "en": "Write text after the command or reply to a message with /broadcast"},
    "broadcast_start": {"ar": "📣 بدأ الإرسال لـ {n} مستخدم...", "en": "📣 Sending to {n} users..."},
    "broadcast_done": {"ar": "✅ انتهى الإرسال\nنجح: {ok}\nفشل: {fail}", "en": "✅ Broadcast finished\nSuccess: {ok}\nFailed: {fail}"},
    "ban_usage": {"ar": "مثال: <code>/ban 123456</code>", "en": "Example: <code>/ban 123456</code>"},
    "ban_done": {"ar": "🚫 تم حظر <code>{uid}</code>", "en": "🚫 Banned <code>{uid}</code>"},
    "unban_done": {"ar": "✅ تم فك حظر <code>{uid}</code>", "en": "✅ Unbanned <code>{uid}</code>"},
    "user_notfound": {"ar": "🔍 هالمستخدم مو موجود بالقاعدة.", "en": "🔍 User not found in the database."},
    "cant_ban_admin": {"ar": "ما فيك تحظر أدمن.", "en": "You can't ban an admin."},
}


def t(lang, key, **kwargs):
    entry = TEXTS.get(key)
    if not entry:
        return key
    text = entry.get(lang) or entry.get(config.DEFAULT_LANG) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text