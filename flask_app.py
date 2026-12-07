"""
flask_app.py - تطبيق الويب اللي بيستقبل تحديثات تلغرام (Webhook) على PythonAnywhere.
ملف الـ WSGI بالـ Web tab لازم يستورد المتغير "app" من هاد الملف.
"""
import logging

import telebot
from flask import Flask, abort, request

import config
from bot_core import build_bot

log = logging.getLogger("bot")

bot = build_bot(threaded=False)
app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    return "Bot is running ✅", 200


@app.route(f"/webhook/{config.WEBHOOK_SECRET}", methods=["POST"])
def webhook():
    if request.headers.get("content-type", "").startswith("application/json"):
        try:
            update = telebot.types.Update.de_json(request.get_data().decode("utf-8"))
            bot.process_new_updates([update])
        except Exception:
            # لازم نرجّع 200 دايماً، وإلا تلغرام بيعيد إرسال نفس التحديث بلا نهاية
            log.exception("Error while processing update")
        return "", 200
    abort(403)
