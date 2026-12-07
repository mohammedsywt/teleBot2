"""
bot_core.py - إنشاء البوت، تسجيل الهاندلرز، ضبط قائمة الأوامر، والمهام الخلفية.
"""
import threading
import time

import telebot
from telebot.types import BotCommand

import config
import database as db
from handlers import register_all
from utils import esc, get_prayer_times, get_random_adhkar, get_upcoming_prayer_alert, PRAYER_NAMES_AR

BOT_COMMANDS = [
    ("start", "القائمة الرئيسية | Main menu"),
    ("help", "قائمة الأوامر | Help"),
    ("id", "معرفة الآيدي | Show your ID"),
    ("lang", "تغيير اللغة | Change language"),
    ("weather", "حالة الطقس | Weather"),
    ("crypto", "أسعار العملات الرقمية | Crypto prices"),
    ("calc", "آلة حاسبة | Calculator"),
    ("password", "توليد كلمة سر | Generate password"),
    ("qr", "توليد رمز QR | Generate QR code"),
    ("prayer", "أوقات الصلاة في حمص | Prayer times"),
    ("adhkar", "الأذكار | Adhkar"),
    ("quote", "اقتباس | Quote"),
    ("feedback", "إرسال ملاحظة | Send feedback"),
    ("about", "عن البوت | About"),
    ("admin", "أوامر الأدمن | Admin"),
]


def _send_to_active_users(bot, message_builder):
    for uid in db.all_user_ids():
        try:
            lang = db.get_lang(uid)
            bot.send_message(uid, message_builder(lang))
        except Exception:
            pass
        time.sleep(0.05)


def start_background_tasks(bot):
    """يشغّل خيطاً خلفياً للأذكار الدورية وتنبيه قبل الأذان في حمص."""
    def loop():
        last_adhkar_ts = time.time()
        while True:
            now_ts = time.time()

            # 1) إرسال ذكر دوري كل ADHKAR_INTERVAL_SECONDS
            if now_ts - last_adhkar_ts >= config.ADHKAR_INTERVAL_SECONDS:
                last_adhkar_ts = now_ts

                def build_adhkar(lang):
                    title, text = get_random_adhkar(lang)
                    if lang == "en":
                        return f"📿 <b>Periodic Dhikr ({esc(title)})</b>\n\n{esc(text)}"
                    return f"📿 <b>ذكر دوري ({esc(title)})</b>\n\n{esc(text)}"

                _send_to_active_users(bot, build_adhkar)

            # 2) التحقق من أوقات الصلاة في حمص والتنبيه قبل الأذان بدقائق
            try:
                timings = get_prayer_times(city=config.PRAYER_CITY, country=config.PRAYER_COUNTRY)
                if timings:
                    alert = get_upcoming_prayer_alert(
                        timings, minutes_before=config.PRAYER_REMINDER_MINUTES
                    )
                    if alert:
                        p_key, p_time, rem_mins, day_str = alert
                        alert_key = f"{day_str}:{p_key}:{config.PRAYER_REMINDER_MINUTES}"
                        if not db.has_sent_prayer_alert(alert_key):
                            db.mark_prayer_alert_sent(alert_key)

                            def build_prayer_alert(lang):
                                p_name_ar = PRAYER_NAMES_AR.get(p_key, p_key)
                                if lang == "en":
                                    return (
                                        f"🕌 <b>Prayer Reminder — {esc(config.PRAYER_CITY)}</b>\n"
                                        f"<b>{esc(p_key)}</b> is in <b>{rem_mins}</b> min (at <b>{p_time}</b>)."
                                    )
                                return (
                                    f"🕌 <b>تنبيه صلاة — {esc(config.PRAYER_CITY)}</b>\n"
                                    f"متبقي <b>{rem_mins}</b> دقائق على أذان <b>{esc(p_name_ar)}</b> (الساعة <b>{p_time}</b>)."
                                )

                            _send_to_active_users(bot, build_prayer_alert)
            except Exception:
                pass

            time.sleep(30)

    threading.Thread(target=loop, daemon=True).start()


def build_bot(threaded=False):
    if not config.BOT_TOKEN or "PUT_YOUR_BOT_TOKEN_HERE" in config.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set in config.py or environment variables.")

    db.init()
    bot = telebot.TeleBot(config.BOT_TOKEN, parse_mode="HTML", threaded=threaded)
    register_all(bot)
    start_background_tasks(bot)
    return bot


def publish_commands(bot):
    """حدّث قائمة الأوامر في تلغرام (اختياري؛ إذا فشل لا يوقف البوت)."""
    try:
        bot.set_my_commands([BotCommand(c, d) for c, d in BOT_COMMANDS])
    except Exception:
        pass