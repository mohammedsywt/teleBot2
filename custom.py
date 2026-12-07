"""
handlers/custom.py - الأوامر المخصصة (من ملف commands.json) + الرد الافتراضي.

هاد الملف هو "مكان أوامرك": بدل ما نكتب كود لكل أمر بسيط، بتضيف الأمر بملف commands.json
وبيشتغل فوراً بدون تعديل كود. مثال على الصيغة:

{
  "rules": {
    "ar": "قوانين القروب:\\n1) احترام الكل",
    "en": "Group rules:\\n1) Be respectful",
    "photo": "https://example.com/pic.jpg",              <- اختياري
    "buttons": [["موقعنا", "https://example.com"]]         <- اختياري
  }
}

الأوامر المعقدة (اللي بدها منطق/اتصال بـ API) بنكتبها بملف جديد داخل handlers/.
"""
import json
import logging
import os

import config
import database as db
import keyboards as kb
from guard import guard
from i18n import t

log = logging.getLogger("bot")


def load_commands():
    """بنقرا الملف بكل مرة مشان تعديلاتك تنطبق بدون إعادة تشغيل."""
    if not os.path.exists(config.COMMANDS_FILE):
        return {}
    try:
        with open(config.COMMANDS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {k.lower().lstrip("/"): v for k, v in data.items() if isinstance(v, dict)}
    except (OSError, ValueError):
        log.exception("Could not read commands.json")
        return {}


def register(bot):
    @bot.message_handler(func=lambda m: bool(m.text) and m.text.startswith("/"))
    @guard
    def custom_or_unknown(m):
        lang = db.get_lang(m.from_user.id)
        name = m.text.split()[0][1:].split("@")[0].lower()
        entry = load_commands().get(name)

        if not entry:
            if m.chat.type == "private":
                bot.send_message(m.chat.id, t(lang, "unknown"), reply_markup=kb.main_menu(lang))
            return

        text = entry.get(lang) or entry.get("ar") or entry.get("en") or ""
        buttons = entry.get("buttons")
        markup = kb.url_buttons(buttons) if buttons else None
        photo = entry.get("photo")

        if photo:
            bot.send_photo(m.chat.id, photo, caption=text or None, reply_markup=markup)
        elif text:
            bot.send_message(m.chat.id, text, reply_markup=markup)

    @bot.message_handler(content_types=["text"], func=lambda m: m.chat.type == "private")
    @guard
    def default_reply(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, t(lang, "unknown"), reply_markup=kb.main_menu(lang))