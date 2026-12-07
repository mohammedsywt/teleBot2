"""
handlers/tools.py - الأدوات: طقس، عملات رقمية، آلة حاسبة، كلمة سر، QR، أوقات الصلاة، أذكار.
"""
import logging
from urllib.parse import quote

import requests

import config
import database as db
from guard import guard
from i18n import t
from utils import (
    CATEGORY_ALIASES,
    esc,
    get_adhkar_by_category,
    get_args,
    get_crypto,
    get_prayer_times,
    get_weather,
    make_password,
    safe_calc,
)

logger = logging.getLogger(__name__)


def register(bot):
    @bot.message_handler(commands=["weather"])
    @guard
    def cmd_weather(m):
        lang = db.get_lang(m.from_user.id)
        city = get_args(m)
        if not city:
            bot.send_message(m.chat.id, t(lang, "weather_usage"))
            return
        try:
            data = get_weather(city, lang)
        except requests.RequestException:
            bot.send_message(m.chat.id, t(lang, "net_error"))
            return
        except Exception:
            logger.exception("Error in cmd_weather for city=%s", city)
            bot.send_message(m.chat.id, t(lang, "error"))
            return

        if not data:
            bot.send_message(m.chat.id, t(lang, "weather_notfound"))
            return

        country = (
            f"، {esc(data['country'])}"
            if data.get("country") and lang == "ar"
            else (f", {esc(data['country'])}" if data.get("country") else "")
        )
        bot.send_message(
            m.chat.id,
            t(
                lang,
                "weather_result",
                city=esc(data["city"]),
                country=country,
                desc=data["desc"],
                temp=data["temp"],
                feels=data["feels"],
                hum=data["hum"],
                wind=data["wind"],
            ),
        )

    @bot.message_handler(commands=["crypto"])
    @guard
    def cmd_crypto(m):
        lang = db.get_lang(m.from_user.id)
        symbol = get_args(m).split(" ")[0] if get_args(m) else ""
        if not symbol:
            bot.send_message(m.chat.id, t(lang, "crypto_usage"))
            return
        try:
            data = get_crypto(symbol)
        except requests.RequestException:
            bot.send_message(m.chat.id, t(lang, "net_error"))
            return
        except Exception:
            logger.exception("Error in cmd_crypto for symbol=%s", symbol)
            bot.send_message(m.chat.id, t(lang, "error"))
            return

        if not data:
            bot.send_message(m.chat.id, t(lang, "crypto_unknown"))
            return

        change = round(data["change"], 2)
        bot.send_message(
            m.chat.id,
            t(
                lang,
                "crypto_result",
                name=data["name"],
                price=f"{data['price']:,}",
                arrow="🟢⬆️" if change >= 0 else "🔴⬇️",
                change=change,
            ),
        )

    @bot.message_handler(commands=["calc"])
    @guard
    def cmd_calc(m):
        lang = db.get_lang(m.from_user.id)
        expr = get_args(m)
        if not expr:
            bot.send_message(m.chat.id, t(lang, "calc_usage"))
            return
        try:
            res = safe_calc(expr)
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError):
            bot.send_message(m.chat.id, t(lang, "calc_bad"))
            return
        bot.send_message(m.chat.id, t(lang, "calc_result", expr=esc(expr), res=esc(res)))

    @bot.message_handler(commands=["password"])
    @guard
    def cmd_password(m):
        lang = db.get_lang(m.from_user.id)
        arg = get_args(m)
        length = int(arg) if arg.isdigit() else 16
        pw = make_password(length)
        bot.send_message(m.chat.id, t(lang, "password_result", pw=esc(pw)))

    @bot.message_handler(commands=["qr"])
    @guard
    def cmd_qr(m):
        lang = db.get_lang(m.from_user.id)
        text = get_args(m)
        if not text:
            bot.send_message(m.chat.id, t(lang, "qr_usage"))
            return
        qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={quote(text)}"
        try:
            bot.send_photo(m.chat.id, qr_url)
        except Exception:
            logger.exception("Error in cmd_qr for text=%s", text)
            bot.send_message(m.chat.id, t(lang, "net_error"))

    @bot.message_handler(commands=["prayer"])
    @guard
    def cmd_prayer(m):
        lang = db.get_lang(m.from_user.id)
        try:
            data = get_prayer_times(city=config.PRAYER_CITY, country=config.PRAYER_COUNTRY)
        except requests.RequestException:
            bot.send_message(m.chat.id, t(lang, "net_error"))
            return
        except Exception:
            logger.exception("Error in cmd_prayer")
            bot.send_message(m.chat.id, t(lang, "error"))
            return

        if not data:
            bot.send_message(m.chat.id, t(lang, "net_error"))
            return

        bot.send_message(
            m.chat.id,
            t(
                lang,
                "prayer_result",
                date=esc(data["date"]),
                hijri=esc(data["hijri"]),
                fajr=data["Fajr"],
                sunrise=data["Sunrise"],
                dhuhr=data["Dhuhr"],
                asr=data["Asr"],
                maghrib=data["Maghrib"],
                isha=data["Isha"],
            ),
        )

    @bot.message_handler(commands=["adhkar"])
    @guard
    def cmd_adhkar(m):
        lang = db.get_lang(m.from_user.id)
        raw_arg = get_args(m).strip()
        if not raw_arg:
            bot.send_message(m.chat.id, get_adhkar_by_category(None, lang))
            return

        cat_key = CATEGORY_ALIASES.get(raw_arg.lower()) or CATEGORY_ALIASES.get(raw_arg)
        if not cat_key:
            bot.send_message(m.chat.id, t(lang, "adhkar_usage"))
            return

        title, items = get_adhkar_by_category(cat_key, lang)
        header = f"📿 <b>{esc(title)}</b>\n\n"
        body = "\n".join(f"• {esc(x)}" for x in items)
        bot.send_message(m.chat.id, header + body)