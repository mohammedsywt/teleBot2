"""
keyboards.py - كل الأزرار (Inline Keyboards).
"""
from telebot import types

from i18n import t


def main_menu(lang):
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        types.InlineKeyboardButton(t(lang, "btn_tools"), callback_data="menu:tools"),
        types.InlineKeyboardButton(t(lang, "btn_fun"), callback_data="menu:fun"),
    )
    m.add(
        types.InlineKeyboardButton(t(lang, "btn_help"), callback_data="menu:help"),
        types.InlineKeyboardButton(t(lang, "btn_lang"), callback_data="menu:lang"),
    )
    return m


def back_button(lang):
    m = types.InlineKeyboardMarkup()
    m.add(types.InlineKeyboardButton(t(lang, "btn_back"), callback_data="menu:back"))
    return m


def lang_menu():
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        types.InlineKeyboardButton("🇸🇾 العربية", callback_data="lang:ar"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang:en"),
    )
    return m


def url_buttons(rows):
    """rows = [["نص الزر", "https://..."], ...] -> أزرار روابط (للأوامر المخصصة)."""
    m = types.InlineKeyboardMarkup()
    for label, url in rows:
        m.add(types.InlineKeyboardButton(label, url=url))
    return m
