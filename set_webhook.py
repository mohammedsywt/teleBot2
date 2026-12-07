"""
set_webhook.py - شغّله مرة وحدة من Bash console بعد ما تعمل Reload للـ Web app:
    python3 set_webhook.py
بيربط البوت بعنوان موقعك على PythonAnywhere وبيحدّث قائمة الأوامر.
"""
import config
from bot_core import build_bot, publish_commands

bot = build_bot(threaded=False)
url = f"https://{config.PA_USERNAME}.pythonanywhere.com/webhook/{config.WEBHOOK_SECRET}"

bot.remove_webhook()
ok = bot.set_webhook(url=url, drop_pending_updates=True)
publish_commands(bot)

print("Webhook URL :", url.replace(config.WEBHOOK_SECRET, "***"))
print("Result      :", "OK ✅" if ok else "FAILED ❌")
info = bot.get_webhook_info()
print("Pending     :", info.pending_update_count)
print("Last error  :", info.last_error_message or "none")
