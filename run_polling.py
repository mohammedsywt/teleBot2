"""
run_polling.py - تشغيل البوت بنظام Polling (بدون webhook).
بيشتغل على جهازك للتجربة، أو على PythonAnywhere كـ "Always-on task" (للحسابات المدفوعة):
    python3 /home/USERNAME/telegram_bot/run_polling.py
"""
import logging

from bot_core import build_bot, publish_commands

log = logging.getLogger("bot")

if __name__ == "__main__":
    bot = build_bot(threaded=True)
    bot.remove_webhook()          # لازم، لأن webhook وpolling ما بيشتغلوا مع بعض
    publish_commands(bot)
    print("Bot is running (polling)... اضغط Ctrl+C للإيقاف")
    log.info("Polling started")
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
