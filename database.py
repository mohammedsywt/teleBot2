"""
database.py - إدارة قاعدة بيانات SQLite (الأعضاء وتغيير الأسماء، الإنذارات، وإعدادات وجدولة المجموعات).
"""
import sqlite3
import threading
import time

DB_PATH = "bot.db"
_LOCK = threading.Lock()


def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _run(query, params=(), fetch=None):
    with _LOCK:
        conn = _connect()
        try:
            cur = conn.cursor()
            cur.execute(query, params)
            result = None
            if fetch == "one":
                result = cur.fetchone()
            elif fetch == "all":
                result = cur.fetchall()
            conn.commit()
            return result
        finally:
            conn.close()


def init_members_table():
    _run(
        """CREATE TABLE IF NOT EXISTS group_members (
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            display_name TEXT NOT NULL,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (chat_id, user_id)
        )"""
    )


def init_warnings_table():
    _run(
        """CREATE TABLE IF NOT EXISTS group_warnings (
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            warn_count INTEGER NOT NULL DEFAULT 0,
            last_reason TEXT NOT NULL DEFAULT '',
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (chat_id, user_id)
        )"""
    )


def init_group_settings_table():
    _run(
        """CREATE TABLE IF NOT EXISTS group_settings (
            chat_id INTEGER PRIMARY KEY,
            auto_schedule_enabled INTEGER NOT NULL DEFAULT 1,
            close_hour INTEGER NOT NULL DEFAULT 1,
            close_minute INTEGER NOT NULL DEFAULT 0,
            open_hour INTEGER NOT NULL DEFAULT 7,
            open_minute INTEGER NOT NULL DEFAULT 0,
            updated_at INTEGER NOT NULL
        )"""
    )


def init_db():
    init_members_table()
    init_warnings_table()
    init_group_settings_table()


init = init_db


def sync_group_member_name(chat_id, user_id, new_name):
    """
    يسجل اسم العضو في المرة الأولى أو يتحقق إذا تغيّر اسمه مقارنة بالاسم السابق.
    يرجع: (changed: bool, old_name: str, current_name: str)
    """
    init_members_table()
    cid = int(chat_id)
    uid = int(user_id)
    clean_name = (new_name or "").strip() or str(uid)
    now = int(time.time())

    row = _run(
        "SELECT display_name FROM group_members WHERE chat_id = ? AND user_id = ?",
        (cid, uid),
        "one",
    )

    if not row:
        _run(
            """INSERT INTO group_members (chat_id, user_id, display_name, updated_at)
               VALUES (?, ?, ?, ?)""",
            (cid, uid, clean_name, now),
        )
        return False, clean_name, clean_name

    old_name = row["display_name"] or clean_name
    if old_name != clean_name:
        _run(
            """UPDATE group_members
               SET display_name = ?, updated_at = ?
               WHERE chat_id = ? AND user_id = ?""",
            (clean_name, now, cid, uid),
        )
        return True, old_name, clean_name

    return False, old_name, clean_name


def add_group_warning(chat_id, user_id, reason=""):
    init_warnings_table()
    now = int(time.time())
    uid = int(user_id)
    cid = int(chat_id)
    clean_reason = (reason or "").strip()

    _run(
        """INSERT INTO group_warnings (chat_id, user_id, warn_count, last_reason, updated_at)
           VALUES (?, ?, 1, ?, ?)
           ON CONFLICT(chat_id, user_id) DO UPDATE SET
               warn_count = group_warnings.warn_count + 1,
               last_reason = CASE
                   WHEN excluded.last_reason != '' THEN excluded.last_reason
                   ELSE group_warnings.last_reason
               END,
               updated_at = excluded.updated_at""",
        (cid, uid, clean_reason, now),
    )
    row = _run(
        "SELECT warn_count FROM group_warnings WHERE chat_id = ? AND user_id = ?",
        (cid, uid),
        "one",
    )
    return int(row["warn_count"]) if row else 1


def reset_group_warnings(chat_id, user_id):
    init_warnings_table()
    _run(
        "DELETE FROM group_warnings WHERE chat_id = ? AND user_id = ?",
        (int(chat_id), int(user_id)),
    )


def get_group_warnings(chat_id, user_id):
    init_warnings_table()
    row = _run(
        "SELECT warn_count, last_reason FROM group_warnings WHERE chat_id = ? AND user_id = ?",
        (int(chat_id), int(user_id)),
        "one",
    )
    if not row:
        return 0, ""
    return int(row["warn_count"]), (row["last_reason"] or "")


def register_group_chat(chat_id):
    """يسجّل المجموعة في جدول الإعدادات إذا لم تكن موجودة مسبقاً."""
    init_group_settings_table()
    now = int(time.time())
    _run(
        """INSERT OR IGNORE INTO group_settings (
               chat_id, auto_schedule_enabled, close_hour, close_minute, open_hour, open_minute, updated_at
           ) VALUES (?, 1, 1, 0, 7, 0, ?)""",
        (int(chat_id), now),
    )


def get_known_group_ids():
    """يرجع قائمة بمعرفات المجموعات المسجلة."""
    init_group_settings_table()
    rows = _run("SELECT chat_id FROM group_settings", (), "all") or []
    return [int(r["chat_id"]) for r in rows]


def get_group_schedule(chat_id):
    """يرجع إعدادات الجدولة لمجموعة معينة (أو القيم الافتراضية)."""
    register_group_chat(chat_id)
    row = _run(
        """SELECT auto_schedule_enabled, close_hour, close_minute, open_hour, open_minute
           FROM group_settings
           WHERE chat_id = ?""",
        (int(chat_id),),
        "one",
    )
    if not row:
        return {
            "enabled": True,
            "close_hour": 1,
            "close_minute": 0,
            "open_hour": 7,
            "open_minute": 0,
        }
    return {
        "enabled": bool(row["auto_schedule_enabled"]),
        "close_hour": int(row["close_hour"]),
        "close_minute": int(row["close_minute"]),
        "open_hour": int(row["open_hour"]),
        "open_minute": int(row["open_minute"]),
    }


def set_group_schedule(chat_id, close_hour, close_minute, open_hour, open_minute, enabled=True):
    """يحدّث وقت الإغلاق والفتح وحالة الجدولة التلقائية لمجموعة معينة."""
    register_group_chat(chat_id)
    now = int(time.time())
    _run(
        """UPDATE group_settings
           SET auto_schedule_enabled = ?,
               close_hour = ?,
               close_minute = ?,
               open_hour = ?,
               open_minute = ?,
               updated_at = ?
           WHERE chat_id = ?""",
        (
            1 if enabled else 0,
            int(close_hour),
            int(close_minute),
            int(open_hour),
            int(open_minute),
            now,
            int(chat_id),
        ),
    )


# تهيئة الجداول تلقائياً عند استيراد الملف
init_db()