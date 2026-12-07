"""
handlers/admin.py - أوامر الأدمن: إحصائيات، بث جماعي، حظر، نسخة احتياطية.
"""
import threading
import time

import config
import database as db
from guard import guard
from i18n import t
from utils import get_args


def _is_admin(user_id):
    return user_id in config.ADMIN_IDS


def register(bot):
    def admin_only(func):
        """ديكوريتر: يسمح للأدمن فقط (يُستعمل تحت @guard)."""
        def wrapper(m):
            lang = db.get_lang(m.from_user.id)
            if not _is_admin(m.from_user.id):
                bot.send_message(m.chat.id, t(lang, "admin_only"))
                return None
            return func(m, lang)
        wrapper.__name__ = func.__name__
        return wrapper

    @bot.message_handler(commands=["admin"])
    @guard
    @admin_only
    def cmd_admin(m, lang):
        bot.send_message(m.chat.id, t(lang, "admin_help"))

    @bot.message_handler(commands=["stats"])
    @guard
    @admin_only
    def cmd_stats(m, lang):
        bot.send_message(m.chat.id, t(lang, "stats", **db.stats()))

    @bot.message_handler(commands=["backup"])
    @guard
    @admin_only
    def cmd_backup(m, lang):
        with open(config.DB_PATH, "rb") as f:
            bot.send_document(m.chat.id, f, visible_file_name="bot_backup.db")

    @bot.message_handler(commands=["ban", "unban"])
    @guard
    @admin_only
    def cmd_ban(m, lang):
        is_ban = m.text.split()[0].lstrip("/").split("@")[0].lower() == "ban"
        arg = get_args(m)
        if not arg.lstrip("-").isdigit():
            bot.send_message(m.chat.id, t(lang, "ban_usage"))
            return
        uid = int(arg)
        if is_ban and _is_admin(uid):
            bot.send_message(m.chat.id, t(lang, "cant_ban_admin"))
            return
        if not db.set_banned(uid, is_ban):
            bot.send_message(m.chat.id, t(lang, "user_notfound"))
            return
        bot.send_message(m.chat.id, t(lang, "ban_done" if is_ban else "unban_done", uid=uid))

    @bot.message_handler(commands=["broadcast"])
    @guard
    @admin_only
    def cmd_broadcast(m, lang):
        reply = m.reply_to_message
        text = get_args(m)
        if not reply and not text:
            bot.send_message(m.chat.id, t(lang, "broadcast_usage"))
            return

        user_ids = db.all_user_ids()
        bot.send_message(m.chat.id, t(lang, "broadcast_start", n=len(user_ids)))

        def worker():
            ok = fail = 0
            for uid in user_ids:
                try:
                    if reply:
                        bot.copy_message(uid, reply.chat.id, reply.message_id)
                    else:
                        bot.send_message(uid, text, parse_mode=None)
                    ok += 1
                except Exception:
                    fail += 1
                time.sleep(0.05)   # احترام حدود تلغرام (~30 رسالة/ثانية)
            try:
                bot.send_message(m.chat.id, t(lang, "broadcast_done", ok=ok, fail=fail))
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()