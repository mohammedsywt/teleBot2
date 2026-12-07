"""
handlers/basic.py - الأوامر الأساسية: start, help, id, lang, about, feedback + أزرار القائمة.
"""
import config
import database as db
import keyboards as kb
from guard import guard
from i18n import t
from utils import esc, get_args


def register(bot):
    def _welcome_text(user, lang):
        return t(lang, "welcome", name=esc(user.first_name or ""))

    @bot.message_handler(commands=["start"])
    @guard
    def cmd_start(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, _welcome_text(m.from_user, lang), reply_markup=kb.main_menu(lang))

    @bot.message_handler(commands=["help"])
    @guard
    def cmd_help(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, t(lang, "help"), reply_markup=kb.back_button(lang))

    @bot.message_handler(commands=["about"])
    @guard
    def cmd_about(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, t(lang, "about"))

    @bot.message_handler(commands=["id"])
    @guard
    def cmd_id(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, t(lang, "your_id", uid=m.from_user.id, cid=m.chat.id))

    @bot.message_handler(commands=["lang"])
    @guard
    def cmd_lang(m):
        lang = db.get_lang(m.from_user.id)
        bot.send_message(m.chat.id, t(lang, "choose_lang"), reply_markup=kb.lang_menu())

    @bot.message_handler(commands=["feedback"])
    @guard
    def cmd_feedback(m):
        lang = db.get_lang(m.from_user.id)
        text = get_args(m)
        if not text:
            bot.send_message(m.chat.id, t(lang, "feedback_usage"))
            return
        u = m.from_user
        who = f"{esc(u.first_name or '')} (@{esc(u.username)})" if u.username else esc(u.first_name or "")
        report = f"📩 <b>Feedback</b>\n👤 {who}\n🆔 <code>{u.id}</code>\n\n{esc(text)}"
        for admin_id in config.ADMIN_IDS:
            try:
                bot.send_message(admin_id, report)
            except Exception:
                pass
        bot.send_message(m.chat.id, t(lang, "feedback_sent"))

    # ------------------------------------------------------------
    # أزرار القائمة
    # ------------------------------------------------------------
    def _edit(call, text, markup):
        try:
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)
        except Exception:
            pass

    @bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("menu:"))
    @guard
    def cb_menu(call):
        lang = db.get_lang(call.from_user.id)
        action = call.data.split(":", 1)[1]
        if action == "tools":
            _edit(call, t(lang, "tools_help"), kb.back_button(lang))
        elif action == "fun":
            _edit(call, t(lang, "fun_help"), kb.back_button(lang))
        elif action == "help":
            _edit(call, t(lang, "help"), kb.back_button(lang))
        elif action == "lang":
            _edit(call, t(lang, "choose_lang"), kb.lang_menu())
        elif action == "back":
            _edit(call, _welcome_text(call.from_user, lang), kb.main_menu(lang))
        try:
            bot.answer_callback_query(call.id)
        except Exception:
            pass

    @bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("lang:"))
    @guard
    def cb_lang(call):
        chosen = call.data.split(":", 1)[1]
        if chosen not in ("ar", "en"):
            chosen = config.DEFAULT_LANG
        db.set_lang(call.from_user.id, chosen)
        _edit(call, t(chosen, "lang_set"), kb.main_menu(chosen))
        try:
            bot.answer_callback_query(call.id)
        except Exception:
            pass