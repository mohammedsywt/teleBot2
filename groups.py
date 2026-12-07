"""
handlers/groups.py - إدارة المجموعات:
- الترحيب بالأعضاء الجدد وتسجيل المجموعة في قاعدة البيانات
- الإنذار بالرد (حد أقصى 3 ثم طرد وحظر)
- تصفير الإنذارات بالرد
- الكتم بالرد بكلمة "كتم" مع دعم الفئات (دقيقة / ساعة / يوم / ثانية)
- فك الكتم بالرد عبر "فك كتم" أو "فك الكتم" أو "/unmute"
- الحظر المباشر بالرد عبر /ban بدون الحاجة لكتابة الـ ID
- القفل والفتح اليدوي (قفل 1:30 / قفل / فتح) والجدولة التلقائية (جدول)
- حذف روابط الأعضاء غير المشرفين مع الكتم ومراقبة تغيير الأسماء مع التاغ
"""
import datetime
import logging
import re
import threading
import time

from telebot.types import ChatPermissions

import config
import database as db
from utils import esc

logger = logging.getLogger(__name__)

MAX_WARNINGS = 3

_URL_REGEX = re.compile(
    r"(https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+)",
    re.IGNORECASE,
)


def _display_name(user):
    parts = [user.first_name or "", user.last_name or ""]
    full = " ".join(p.strip() for p in parts if p.strip())
    return full or (user.username or str(user.id))


def _mention(user_id, name):
    return f'<a href="tg://user?id={user_id}">{esc(name)}</a>'


def _has_link(message):
    text = message.text or message.caption or ""
    if _URL_REGEX.search(text):
        return True

    entities = (message.entities or []) + (message.caption_entities or [])
    for ent in entities:
        if ent.type in ("url", "text_link"):
            return True
    return False


def _is_group_admin(bot, chat_id, user_id):
    """يتحقق إذا كان المرسل أدمن أو منشئ المجموعة في تلغرام."""
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception:
        logger.exception("Failed to check admin status for user=%s in chat=%s", user_id, chat_id)
        return False


def _mute_user(bot, chat_id, user_id, seconds):
    until_ts = int(time.time()) + max(60, int(seconds))
    perms = ChatPermissions(
        can_send_messages=False,
        can_send_media_messages=False,
        can_send_polls=False,
        can_send_other_messages=False,
        can_add_web_page_previews=False,
        can_change_info=False,
        can_invite_users=False,
        can_pin_messages=False,
    )
    bot.restrict_chat_member(chat_id, user_id, until_date=until_ts, permissions=perms)


def _unmute_user(bot, chat_id, user_id):
    perms = ChatPermissions(
        can_send_messages=True,
        can_send_media_messages=True,
        can_send_polls=True,
        can_send_other_messages=True,
        can_add_web_page_previews=True,
        can_change_info=False,
        can_invite_users=True,
        can_pin_messages=False,
    )
    bot.restrict_chat_member(chat_id, user_id, permissions=perms)


def _set_group_chat_permissions(bot, chat_id, can_send: bool):
    """يضبط صلاحية إرسال الرسائل والوسائط للأعضاء العاديين في المجموعة."""
    perms = ChatPermissions(
        can_send_messages=can_send,
        can_send_media_messages=can_send,
        can_send_polls=can_send,
        can_send_other_messages=can_send,
        can_add_web_page_previews=can_send,
        can_change_info=False,
        can_invite_users=can_send,
        can_pin_messages=False,
    )
    bot.set_chat_permissions(chat_id, perms)


def register(bot):
    # manual_lock_until:
    # - غير موجود: لا يوجد قفل يدوي نشط (الجدولة التلقائية تعمل بشكل طبيعي)
    # - timestamp: قفل يدوي مؤقت ينتهي عند هذا الوقت
    # - None: قفل يدوي مفتوح المدة حتى يكتب الأدمن "فتح"
    manual_lock_until = {}
    last_auto_state = {}
    lock_guard = threading.Lock()

    # 1) الترحيب عند دخول أعضاء جدد إلى المجموعة
    @bot.message_handler(content_types=["new_chat_members"])
    def on_new_members(message):
        if not message.chat or message.chat.type not in ("group", "supergroup"):
            return

        db.register_group_chat(message.chat.id)

        for member in message.new_chat_members or []:
            if member.is_bot:
                continue
            try:
                name = _display_name(member)
                db.sync_group_member_name(message.chat.id, member.id, name)
                mention = _mention(member.id, name)
                bot.send_message(
                    message.chat.id,
                    f"أهلاً بك {mention} في المجموعة 🌟",
                )
            except Exception:
                logger.exception("Failed welcoming new member %s in chat %s", member.id, message.chat.id)

    # 2) أمر الإنذار بالرد (حد أقصى 3 إنذارات ثم طرد وحظر)
    def _is_warning_trigger(m):
        if not m.chat or m.chat.type not in ("group", "supergroup"):
            return False
        if not m.from_user or m.from_user.is_bot:
            return False
        if not m.reply_to_message or not m.reply_to_message.from_user:
            return False
        text = (m.text or "").strip()
        if not text:
            return False
        first_word = text.split(maxsplit=1)[0].lower()
        return first_word in ("انذار", "إنذار", "/warn")

    @bot.message_handler(func=_is_warning_trigger)
    def on_warn_reply(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        target_user = message.reply_to_message.from_user

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        if target_user.is_bot or _is_group_admin(bot, chat_id, target_user.id):
            bot.reply_to(message, "⚠️ لا يمكن إنذار مشرف أو بوت.")
            return

        parts = (message.text or "").strip().split(maxsplit=1)
        reason = parts[1].strip() if len(parts) > 1 else ""
        target_name = _display_name(target_user)
        mention = _mention(target_user.id, target_name)

        try:
            count = db.add_group_warning(chat_id, target_user.id, reason)
        except Exception:
            logger.exception("Failed adding warning for user=%s in chat=%s", target_user.id, chat_id)
            bot.reply_to(message, "❌ حدث خطأ أثناء تسجيل الإنذار.")
            return

        reason_line = f"\n📝 السبب: <b>{esc(reason)}</b>" if reason else ""

        if count < MAX_WARNINGS:
            bot.send_message(
                chat_id,
                f"⚠️ تم توجيه إنذار إلى {mention} ({count}/{MAX_WARNINGS}).{reason_line}",
            )
            return

        try:
            bot.ban_chat_member(chat_id, target_user.id)
            db.reset_group_warnings(chat_id, target_user.id)
            bot.send_message(
                chat_id,
                f"🔨 وصل {mention} إلى الحد الأقصى للإنذارات ({MAX_WARNINGS}/{MAX_WARNINGS}) وتم طرده وحظره من المجموعة.{reason_line}",
            )
        except Exception:
            logger.exception("Failed banning warned user=%s in chat=%s", target_user.id, chat_id)
            bot.reply_to(
                message,
                "❌ وصل العضو للحد الأقصى (3/3)، لكن تعذّر حظره. تأكد من صلاحية البوت (Ban users / Restrict members).",
            )

    # 3) أمر تصفير الإنذارات بالرد
    def _is_reset_warning_trigger(m):
        if not m.chat or m.chat.type not in ("group", "supergroup"):
            return False
        if not m.from_user or m.from_user.is_bot:
            return False
        if not m.reply_to_message or not m.reply_to_message.from_user:
            return False
        text = (m.text or "").strip().lower()
        if not text:
            return False
        return text in (
            "تصفير انذارات",
            "تصفير إنذارات",
            "الغاء انذار",
            "إلغاء إنذار",
            "/resetwarn",
        )

    @bot.message_handler(func=_is_reset_warning_trigger)
    def on_reset_warning_reply(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        target_user = message.reply_to_message.from_user

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        target_name = _display_name(target_user)
        mention = _mention(target_user.id, target_name)

        try:
            current_count, _ = db.get_group_warnings(chat_id, target_user.id)
            if current_count == 0:
                bot.reply_to(message, f"ℹ️ لا توجد إنذارات مسجلة على {mention}.")
                return

            db.reset_group_warnings(chat_id, target_user.id)
            bot.send_message(
                chat_id,
                f"♻️ تم تصفير إنذارات {mention} (كانت {current_count}/{MAX_WARNINGS}).",
            )
        except Exception:
            logger.exception("Failed resetting warnings for user=%s in chat=%s", target_user.id, chat_id)
            bot.reply_to(message, "❌ حدث خطأ أثناء تصفير الإنذارات.")

    # 4) أمر الكتم بالرد بكلمة "كتم" مع تحديد المدة حسب الفئة (دقيقة / ساعة / يوم / ثانية)
    def _parse_mute_duration(raw_arg, default_seconds):
        arg = (raw_arg or "").strip().lower()
        if not arg:
            return max(60, int(default_seconds)), None

        if arg == "يومين":
            return 2 * 86400, "يومين"

        match = re.match(
            r"^(\d+(?:\.\d+)?)\s*(ث|ثانية|ثواني|ثانيه|د|دقيقة|دقائق|دقيقه|س|ساعة|ساعات|ساعه|ي|يوم|ايام|أيام|d|day|days|m|min|h|hr|s|sec)?$",
            arg,
        )
        if not match:
            return (
                None,
                "❌ صيغة المدة غير صحيحة. أمثلة: <code>كتم 15 دقيقة</code> | <code>كتم 2 ساعة</code> | <code>كتم 1 يوم</code>.",
            )

        value = float(match.group(1))
        unit = match.group(2) or "دقيقة"

        if value <= 0:
            return None, "❌ يجب أن تكون المدة أكبر من صفر."

        if unit in ("ث", "ثانية", "ثواني", "ثانيه", "s", "sec"):
            seconds = int(round(value))
            label = f"{seconds} ثانية"
        elif unit in ("س", "ساعة", "ساعات", "ساعه", "h", "hr"):
            seconds = int(round(value * 3600))
            label = f"{value:g} ساعة"
        elif unit in ("ي", "يوم", "ايام", "أيام", "d", "day", "days"):
            seconds = int(round(value * 86400))
            label = f"{value:g} يوم"
        else:
            seconds = int(round(value * 60))
            label = f"{value:g} دقيقة"

        if seconds < 60:
            seconds = 60
            label = "دقيقة واحدة (الحد الأدنى)"

        max_seconds = 366 * 86400
        if seconds > max_seconds:
            seconds = max_seconds
            label = "366 يوم (الحد الأقصى)"

        return seconds, label

    def _is_mute_trigger(m):
        if not m.chat or m.chat.type not in ("group", "supergroup"):
            return False
        if not m.from_user or m.from_user.is_bot:
            return False
        if not m.reply_to_message or not m.reply_to_message.from_user:
            return False
        text = (m.text or "").strip()
        if not text:
            return False
        first_word = text.split(maxsplit=1)[0]
        return first_word == "كتم"

    @bot.message_handler(func=_is_mute_trigger)
    def on_mute_reply(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        target_user = message.reply_to_message.from_user

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        if target_user.is_bot or _is_group_admin(bot, chat_id, target_user.id):
            bot.reply_to(message, "⚠️ لا يمكن كتم مشرف أو بوت.")
            return

        parts = (message.text or "").strip().split(maxsplit=1)
        raw_duration = parts[1].strip() if len(parts) > 1 else ""
        default_seconds = getattr(config, "LINK_MUTE_SECONDS", 3600)

        mute_seconds, duration_label = _parse_mute_duration(raw_duration, default_seconds)
        if mute_seconds is None:
            bot.reply_to(message, duration_label)
            return

        if not duration_label:
            mins = max(1, round(mute_seconds / 60))
            duration_label = f"{mins} دقيقة"

        target_name = _display_name(target_user)
        mention = _mention(target_user.id, target_name)

        try:
            _mute_user(bot, chat_id, target_user.id, mute_seconds)
            bot.send_message(
                chat_id,
                f"🔇 تم كتم {mention} لمدة <b>{esc(duration_label)}</b>.",
            )
        except Exception:
            logger.exception("Failed muting user=%s in chat=%s", target_user.id, chat_id)
            bot.reply_to(
                message,
                "❌ تعذّر كتم العضو. تأكد من أن البوت مشرف ولديه صلاحية تقييد الأعضاء (Restrict members).",
            )

    # 5) أمر فك الكتم بالرد عبر "فك كتم" أو "فك الكتم" أو "/unmute"
    def _is_unmute_trigger(m):
        if not m.chat or m.chat.type not in ("group", "supergroup"):
            return False
        if not m.from_user or m.from_user.is_bot:
            return False
        if not m.reply_to_message or not m.reply_to_message.from_user:
            return False
        text = (m.text or "").strip().lower()
        return text in ("فك كتم", "فك الكتم", "/unmute")

    @bot.message_handler(func=_is_unmute_trigger)
    def on_unmute_reply(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        target_user = message.reply_to_message.from_user

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        if target_user.is_bot:
            bot.reply_to(message, "⚠️ لا يمكن تطبيق هذا الأمر على البوت.")
            return

        target_name = _display_name(target_user)
        mention = _mention(target_user.id, target_name)

        try:
            _unmute_user(bot, chat_id, target_user.id)
            bot.send_message(
                chat_id,
                f"🔊 تم فك الكتم عن {mention}.",
            )
        except Exception:
            logger.exception("Failed unmuting user=%s in chat=%s", target_user.id, chat_id)
            bot.reply_to(
                message,
                "❌ تعذّر فك الكتم عن العضو. تأكد من أن البوت مشرف ولديه صلاحية تقييد الأعضاء (Restrict members).",
            )

    # 6) أمر الحظر المباشر بالرد عبر /ban بدون كتابة ID
    @bot.message_handler(
        commands=["ban"],
        func=lambda m: bool(
            m.chat
            and m.chat.type in ("group", "supergroup")
            and m.from_user
            and not m.from_user.is_bot
        ),
    )
    def on_ban_command(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        if not message.reply_to_message or not message.reply_to_message.from_user:
            bot.reply_to(message, "⚠️ رد على رسالة العضو الذي تريد حظره ثم اكتب <code>/ban</code>.")
            return

        target_user = message.reply_to_message.from_user

        if target_user.is_bot or _is_group_admin(bot, chat_id, target_user.id):
            bot.reply_to(message, "⚠️ لا يمكن حظر مشرف أو بوت.")
            return

        parts = (message.text or "").strip().split(maxsplit=1)
        reason = parts[1].strip() if len(parts) > 1 else ""
        target_name = _display_name(target_user)
        mention = _mention(target_user.id, target_name)
        reason_line = f"\n📝 السبب: <b>{esc(reason)}</b>" if reason else ""

        try:
            bot.ban_chat_member(chat_id, target_user.id)
            try:
                db.reset_group_warnings(chat_id, target_user.id)
            except Exception:
                logger.exception("Failed clearing warnings after /ban for user=%s in chat=%s", target_user.id, chat_id)

            bot.send_message(
                chat_id,
                f"🔨 تم حظر {mention} من المجموعة.{reason_line}",
            )
        except Exception:
            logger.exception("Failed banning user=%s in chat=%s via /ban", target_user.id, chat_id)
            bot.reply_to(
                message,
                "❌ تعذّر حظر العضو. تأكد من أن البوت مشرف ولديه صلاحية حظر الأعضاء (Ban users).",
            )

    # 7) التحكم اليدوي بقفل وفتح المجموعة (قفل / قفل 1:30 / فتح)
    def _parse_lock_duration(raw_arg):
        arg = (raw_arg or "").strip().lower()
        if not arg:
            return None, None

        hm_match = re.match(r"^(\d{1,2}):(\d{1,2})$", arg)
        if hm_match:
            hrs = int(hm_match.group(1))
            mins = int(hm_match.group(2))
            if mins >= 60 or (hrs == 0 and mins == 0):
                return (
                    None,
                    "❌ صيغة الوقت غير صحيحة. مثال: <code>قفل 1:30</code> أو <code>قفل 45 د</code>.",
                )
            total_sec = hrs * 3600 + mins * 60
            label = f"{hrs} ساعة و {mins} دقيقة" if hrs > 0 else f"{mins} دقيقة"
            return total_sec, label

        m = re.match(
            r"^(\d+(?:\.\d+)?)\s*(د|دقيقة|دقائق|س|ساعة|ساعات|ي|يوم|أيام|ايام)?$",
            arg,
        )
        if not m:
            return (
                None,
                "❌ صيغة المدة غير صحيحة. جرّب: <code>قفل 1:30</code> أو <code>قفل 30 د</code> أو <code>قفل 2 س</code>.",
            )

        val = float(m.group(1))
        unit = m.group(2) or "د"
        if val <= 0:
            return None, "❌ يجب أن تكون المدة أكبر من صفر."

        if unit in ("س", "ساعة", "ساعات"):
            return int(round(val * 3600)), f"{val:g} ساعة"
        if unit in ("ي", "يوم", "أيام", "ايام"):
            return int(round(val * 86400)), f"{val:g} يوم"
        return int(round(val * 60)), f"{val:g} دقيقة"

    def _is_manual_lock_trigger(m):
        if not m.chat or m.chat.type not in ("group", "supergroup"):
            return False
        if not m.from_user or m.from_user.is_bot:
            return False
        text = (m.text or "").strip()
        if not text:
            return False
        first_word = text.split(maxsplit=1)[0]
        return first_word in ("قفل", "فتح")

    @bot.message_handler(func=_is_manual_lock_trigger)
    def on_manual_lock_toggle(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        db.register_group_chat(chat_id)

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        parts = (message.text or "").strip().split(maxsplit=1)
        cmd = parts[0]
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd == "فتح":
            try:
                _set_group_chat_permissions(bot, chat_id, True)
                with lock_guard:
                    manual_lock_until.pop(chat_id, None)
                    last_auto_state[chat_id] = "open"
                bot.send_message(chat_id, "🔓 تم فتح المجموعة الآن.")
            except Exception:
                logger.exception("Failed unlocking chat %s", chat_id)
                bot.reply_to(message, "❌ تعذّر فتح المجموعة. تأكد من صلاحيات البوت.")
            return

        duration_sec, label = _parse_lock_duration(arg)
        if arg and duration_sec is None:
            bot.reply_to(message, label)
            return

        try:
            _set_group_chat_permissions(bot, chat_id, False)
            with lock_guard:
                last_auto_state[chat_id] = "closed"
                if duration_sec:
                    manual_lock_until[chat_id] = int(time.time()) + duration_sec
                else:
                    manual_lock_until[chat_id] = None

            if label:
                bot.send_message(chat_id, f"🔒 تم قفل المجموعة لمدة <b>{esc(label)}</b>.")
            else:
                bot.send_message(chat_id, "🔒 تم قفل المجموعة.")
        except Exception:
            logger.exception("Failed locking chat %s", chat_id)
            bot.reply_to(message, "❌ تعذّر قفل المجموعة. تأكد من صلاحيات البوت.")

    # 8) عرض وضبط الجدولة التلقائية للمجموعة عبر "جدول"
    def _parse_hhmm(token: str):
        m = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", (token or "").strip())
        if not m:
            return None
        return int(m.group(1)), int(m.group(2))

    @bot.message_handler(
        func=lambda m: bool(
            m.chat
            and m.chat.type in ("group", "supergroup")
            and m.from_user
            and not m.from_user.is_bot
            and m.text
            and m.text.strip().split(maxsplit=1)[0] == "جدول"
        )
    )
    def on_set_schedule(message):
        chat_id = message.chat.id
        actor_id = message.from_user.id
        db.register_group_chat(chat_id)

        if not _is_group_admin(bot, chat_id, actor_id):
            bot.reply_to(message, "⛔ هذا الأمر مخصص لمشرفي المجموعة فقط.")
            return

        parts = (message.text or "").strip().split()
        if len(parts) == 1:
            sched = db.get_group_schedule(chat_id)
            status = "مفعّلة" if sched["enabled"] else "متوقفة"
            bot.reply_to(
                message,
                f"🗓️ حالة الجدولة: <b>{status}</b>\n"
                f"🔒 وقت الإغلاق: <b>{sched['close_hour']:02d}:{sched['close_minute']:02d}</b>\n"
                f"🔓 وقت الفتح: <b>{sched['open_hour']:02d}:{sched['open_minute']:02d}</b>\n"
                f"لتغييرها: <code>جدول 01:00 07:00</code>",
            )
            return

        arg2 = parts[1].lower()
        if arg2 in ("ايقاف", "إيقاف", "off", "تعطيل"):
            sched = db.get_group_schedule(chat_id)
            db.set_group_schedule(
                chat_id,
                sched["close_hour"],
                sched["close_minute"],
                sched["open_hour"],
                sched["open_minute"],
                enabled=False,
            )
            bot.reply_to(message, "⏸️ تم إيقاف الجدولة التلقائية لهذه المجموعة.")
            return

        if arg2 in ("تشغيل", "on", "تفعيل"):
            sched = db.get_group_schedule(chat_id)
            db.set_group_schedule(
                chat_id,
                sched["close_hour"],
                sched["close_minute"],
                sched["open_hour"],
                sched["open_minute"],
                enabled=True,
            )
            with lock_guard:
                last_auto_state.pop(chat_id, None)
            bot.reply_to(message, "▶️ تم تفعيل الجدولة التلقائية لهذه المجموعة.")
            return

        if len(parts) >= 3:
            close_hm = _parse_hhmm(parts[1])
            open_hm = _parse_hhmm(parts[2])
            if not close_hm or not open_hm:
                bot.reply_to(
                    message,
                    "❌ صيغة الوقت غير صحيحة. مثال: <code>جدول 01:00 07:00</code>",
                )
                return

            db.set_group_schedule(
                chat_id, close_hm[0], close_hm[1], open_hm[0], open_hm[1], enabled=True
            )
            with lock_guard:
                manual_lock_until.pop(chat_id, None)
                last_auto_state.pop(chat_id, None)

            bot.reply_to(
                message,
                f"✅ تم حفظ الجدولة: الإغلاق <b>{close_hm[0]:02d}:{close_hm[1]:02d}</b> والفتح <b>{open_hm[0]:02d}:{open_hm[1]:02d}</b>.",
            )
            return

        bot.reply_to(
            message,
            "❌ استخدم: <code>جدول 01:00 07:00</code> أو <code>جدول إيقاف</code> أو <code>جدول تشغيل</code>.",
        )

    # 9) مراقبة الروابط للأعضاء غير المشرفين ومراقبة تغيير الاسم في المجموعة
    @bot.message_handler(
        func=lambda m: bool(
            m.chat
            and m.chat.type in ("group", "supergroup")
            and m.from_user
            and not m.from_user.is_bot
            and not (m.text and m.text.startswith("/"))
        ),
        content_types=[
            "text",
            "photo",
            "video",
            "animation",
            "document",
            "audio",
            "voice",
            "sticker",
            "video_note",
        ],
    )
    def on_group_message(message):
        user = message.from_user
        chat_id = message.chat.id
        db.register_group_chat(chat_id)

        if _has_link(message):
            if _is_group_admin(bot, chat_id, user.id):
                return

            try:
                bot.delete_message(chat_id, message.message_id)
            except Exception:
                logger.exception("Failed deleting link message %s in chat %s", message.message_id, chat_id)

            try:
                _mute_user(bot, chat_id, user.id, config.LINK_MUTE_SECONDS)
                mins = max(1, round(config.LINK_MUTE_SECONDS / 60))
                bot.send_message(
                    chat_id,
                    f"🚫 تم حذف الرابط وكتم {_mention(user.id, _display_name(user))} لمدة {mins} دقيقة.",
                )
            except Exception:
                logger.exception("Failed muting user %s in chat %s", user.id, chat_id)
            return

        try:
            new_name = _display_name(user)
            changed, old_name, current_name = db.sync_group_member_name(chat_id, user.id, new_name)
            if changed:
                bot.send_message(
                    chat_id,
                    f"✏️ غيّر {_mention(user.id, current_name)} اسمه من <b>{esc(old_name)}</b> إلى <b>{esc(current_name)}</b>.",
                )
        except Exception:
            logger.exception("Failed syncing group member name for user %s in chat %s", user.id, chat_id)

    # 10) خيط الجدولة التلقائية لقفل وفتح المجموعات
    def _is_scheduled_closed_now(now_dt: datetime.datetime, sched: dict) -> bool:
        cur_minutes = now_dt.hour * 60 + now_dt.minute
        close_min = sched["close_hour"] * 60 + sched["close_minute"]
        open_min = sched["open_hour"] * 60 + sched["open_minute"]

        if close_min == open_min:
            return False
        if close_min < open_min:
            return close_min <= cur_minutes < open_min
        return cur_minutes >= close_min or cur_minutes < open_min

    def _schedule_worker():
        while True:
            try:
                now_ts = int(time.time())
                now_dt = datetime.datetime.now()

                chat_ids = set(db.get_known_group_ids())
                with lock_guard:
                    chat_ids.update(manual_lock_until.keys())
                    chat_ids.update(last_auto_state.keys())

                for cid in chat_ids:
                    sched = db.get_group_schedule(cid)
                    should_be_closed = _is_scheduled_closed_now(now_dt, sched)

                    with lock_guard:
                        has_manual = cid in manual_lock_until
                        until_ts = manual_lock_until.get(cid)

                    if has_manual and until_ts is not None:
                        if now_ts < until_ts:
                            continue
                        with lock_guard:
                            manual_lock_until.pop(cid, None)
                        if not should_be_closed:
                            _set_group_chat_permissions(bot, cid, True)
                            with lock_guard:
                                last_auto_state[cid] = "open"
                            bot.send_message(cid, "🔓 انتهت مدة القفل وتم فتح المجموعة.")
                        continue

                    if has_manual and until_ts is None:
                        continue

                    if not sched["enabled"]:
                        continue

                    desired_state = "closed" if should_be_closed else "open"
                    with lock_guard:
                        prev_state = last_auto_state.get(cid)

                    if prev_state != desired_state:
                        _set_group_chat_permissions(bot, cid, not should_be_closed)
                        with lock_guard:
                            last_auto_state[cid] = desired_state
                        if should_be_closed:
                            bot.send_message(cid, "🔒 تم قفل المجموعة تلقائياً حسب الجدول.")
                        else:
                            bot.send_message(cid, "🔓 تم فتح المجموعة تلقائياً حسب الجدول.")
            except Exception:
                logger.exception("Error in group schedule worker")

            time.sleep(30)

    if not getattr(register, "_schedule_thread_started", False):
        register._schedule_thread_started = True
        t = threading.Thread(target=_schedule_worker, daemon=True)
        t.start()