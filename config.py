"""
config.py - إعدادات البوت.
ملاحظة: يُفضّل تمرير BOT_TOKEN عبر متغيرات البيئة (os.environ) وعدم تركه مكشوفاً في الكود.
"""
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8833389442:AAENyzsYzCs3KXd2_iySKqeLDYvHTt2khME")

# آيدي الأدمن (رقمي). لتعرف رقمك: ابعت /id للبوت أو راسل @userinfobot
ADMIN_IDS = [5854982123]

# إعدادات الاستضافة (للـ webhook)
PA_USERNAME = "yourusername"
WEBHOOK_SECRET = "change-this-to-a-long-random-string"

# إعدادات عامة
DEFAULT_LANG = "ar"
DB_PATH = os.environ.get("DB_PATH", "bot.db")
RATE_LIMIT_SECONDS = 0.8
HTTP_TIMEOUT = 10

# إعدادات الأذكار وتنبيه الصلاة (حمص)
ADHKAR_INTERVAL_SECONDS = 7200   # إرسال ذكر دوري كل ساعتين (7200 ثانية)
PRAYER_REMINDER_MINUTES = 10     # التنبيه قبل الأذان بـ 10 دقائق
PRAYER_CITY = "Homs"
PRAYER_COUNTRY = "Syria"
# مدة كتم مرسل الروابط بالثواني (3600 = ساعة واحدة)
LINK_MUTE_SECONDS = 43200