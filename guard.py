"""
guard.py - طبقة الحماية والتتبع: تسجيل المستخدم، منع المحظورين، تحديد معدل الرسائل، والتقاط الأخطاء.
"""
import logging

import config
import database as db
from i18n import t
from utils import limiter

logger = logging.getLogger(__name__)


def _extract_user(event):
    return getattr(event, "from_user", None)


def _extract_chat_id(event):
    if hasattr(event, "chat") and event.chat is not None:
        return event.chat.id
    if hasattr(event, "message") and event.message is not None and event.message.chat is not None:
        return event.message.chat.id
    user = _extract_user(event)
    return user.id if user is not None else None


def guard(func):
    def wrapper(event, *args, **kwargs):
        user = _extract_user(event)
        chat_id = _extract_chat_id(event)

        if user is not None:
            try:
                db.upsert_user(user)
            except Exception:
                logger.exception("Failed to upsert user %s", user.id)

            try:
                if db.is_banned(user.id):
                    return None
            except Exception:
                logger.exception("Failed to check ban status for user %s", user.id)

            rate = getattr(config, "RATE_LIMIT_SECONDS", 0)
            if rate and not limiter.allow(user.id, rate):
                return None

        try:
            return func(event, *args, **kwargs)
        except Exception:
            logger.exception("Unhandled error in handler %s", func.__name__)
            if chat_id is not None:
                lang = db.get_lang(user.id) if user is not None else config.DEFAULT_LANG
                try:
                    import bot_core
                    if hasattr(bot_core, "_bot_instance") and bot_core._bot_instance is not None:
                        bot_core._bot_instance.send_message(chat_id, t(lang, "error"))
                except Exception:
                    pass
            return None

    wrapper.__name__ = func.__name__
    return wrapper