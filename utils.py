"""
utils.py - أدوات مساعدة: أمان HTML، طقس (Open-Meteo)، عملات رقمية (CoinGecko)،
أوقات الصلاة (AlAdhan)، الأذكار، حاسبة آمنة، توليد كلمات سر.
"""
import time
import ast
import html
import math
import operator
import random
import string
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

import config


def esc(text):
    """تهريب رموز HTML حتى لا ينكسر parse_mode='HTML'."""
    return html.escape(str(text or ""), quote=False)


def get_args(message):
    """يرجّع النص اللي بعد الأمر بدون اسم الأمر أو @botname."""
    parts = (message.text or "").split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""

# ----------------------------------------------------------------
# تحديد معدل الرسائل (Rate Limiter)
# ----------------------------------------------------------------
class _RateLimiter:
    def __init__(self):
        self._last_seen = {}

    def allow(self, user_id, min_interval):
        now = time.monotonic()
        last = self._last_seen.get(user_id)
        if last is not None and (now - last) < min_interval:
            return False
        self._last_seen[user_id] = now
        return True


limiter = _RateLimiter()
# ----------------------------------------------------------------
# الطقس (Open-Meteo - بدون مفتاح API)
# ----------------------------------------------------------------
WMO_AR = {
    0: "☀️ صافي",
    1: "🌤 أغلب الوقت صافي",
    2: "⛅ غائم جزئياً",
    3: "☁️ غائم",
    45: "🌫 ضباب",
    48: "🌫 ضباب متجمد",
    51: "🌦 رذاذ خفيف",
    53: "🌦 رذاذ متوسط",
    55: "🌧 رذاذ كثيف",
    61: "🌧 مطر خفيف",
    63: "🌧 مطر متوسط",
    65: "⛈ مطر غزير",
    71: "🌨 ثلج خفيف",
    73: "🌨 ثلج متوسط",
    75: "❄️ ثلج كثيف",
    80: "🌦 زخات مطر",
    81: "🌧 زخات مطر متوسطة",
    82: "⛈ زخات مطر قوية",
    95: "⛈ عاصفة رعدية",
    96: "⛈ عاصفة رعدية مع بَرَد",
    99: "⛈ عاصفة رعدية شديدة مع بَرَد",
}

WMO_EN = {
    0: "☀️ Clear sky",
    1: "🌤 Mainly clear",
    2: "⛅ Partly cloudy",
    3: "☁️ Overcast",
    45: "🌫 Fog",
    48: "🌫 Rime fog",
    51: "🌦 Light drizzle",
    53: "🌦 Moderate drizzle",
    55: "🌧 Dense drizzle",
    61: "🌧 Slight rain",
    63: "🌧 Moderate rain",
    65: "⛈ Heavy rain",
    71: "🌨 Slight snow",
    73: "🌨 Moderate snow",
    75: "❄️ Heavy snow",
    80: "🌦 Rain showers",
    81: "🌧 Moderate showers",
    82: "⛈ Violent showers",
    95: "⛈ Thunderstorm",
    96: "⛈ Thunderstorm with hail",
    99: "⛈ Severe thunderstorm with hail",
}


def get_weather(city, lang="ar"):
    """يرجّع dict فيه معلومات الطقس أو None إذا المدينة ما انوجدت."""
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "language": lang},
        timeout=config.HTTP_TIMEOUT,
    )
    geo.raise_for_status()
    results = (geo.json() or {}).get("results") or []
    if not results:
        return None

    place = results[0]
    w = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        },
        timeout=config.HTTP_TIMEOUT,
    )
    w.raise_for_status()
    cur = (w.json() or {}).get("current") or {}
    code = int(cur.get("weather_code", -1))
    table = WMO_EN if lang == "en" else WMO_AR
    desc = table.get(code) or ("🌡 Weather" if lang == "en" else "🌡 طقس")

    return {
        "city": place.get("name", city),
        "country": place.get("country", ""),
        "desc": desc,
        "temp": cur.get("temperature_2m"),
        "feels": cur.get("apparent_temperature"),
        "hum": cur.get("relative_humidity_2m"),
        "wind": cur.get("wind_speed_10m"),
    }


# ----------------------------------------------------------------
# العملات الرقمية (CoinGecko - بدون مفتاح API)
# ----------------------------------------------------------------
COINS = {
    "btc": ("bitcoin", "Bitcoin (BTC)"),
    "eth": ("ethereum", "Ethereum (ETH)"),
    "bnb": ("binancecoin", "BNB"),
    "sol": ("solana", "Solana (SOL)"),
    "xrp": ("ripple", "XRP"),
    "ada": ("cardano", "Cardano (ADA)"),
    "doge": ("dogecoin", "Dogecoin (DOGE)"),
    "ton": ("the-open-network", "Toncoin (TON)"),
    "ltc": ("litecoin", "Litecoin (LTC)"),
    "trx": ("tron", "TRON (TRX)"),
    "dot": ("polkadot", "Polkadot (DOT)"),
}


def get_crypto(symbol):
    key = (symbol or "").strip().lower()
    if key not in COINS:
        return None
    cg_id, title = COINS[key]
    r = requests.get(
        "https://api.coingecko.com/api/v3/simple/price",
        params={"ids": cg_id, "vs_currencies": "usd", "include_24hr_change": "true"},
        timeout=config.HTTP_TIMEOUT,
    )
    r.raise_for_status()
    row = (r.json() or {}).get(cg_id)
    if not row or "usd" not in row:
        return None
    return {
        "name": title,
        "price": row["usd"],
        "change": row.get("usd_24h_change") or 0.0,
    }


# ----------------------------------------------------------------
# أوقات الصلاة (AlAdhan - بدون مفتاح API)
# ----------------------------------------------------------------
def get_prayer_times(city="Homs", country="Syria"):
    """يرجّع dict بأوقات الصلاة لليوم الحالي أو None."""
    r = requests.get(
        "https://api.aladhan.com/v1/timingsByCity",
        params={"city": city, "country": country, "method": 4},
        timeout=config.HTTP_TIMEOUT,
    )
    r.raise_for_status()
    payload = r.json()
    if payload.get("code") != 200 or "data" not in payload:
        return None
    data = payload["data"]
    timings = data["timings"]
    date_info = data["date"]
    hijri = date_info.get("hijri", {})
    hijri_str = f"{hijri.get('day', '')} {hijri.get('month', {}).get('ar', '')} {hijri.get('year', '')}".strip()
    return {
        "city": city,
        "date": date_info.get("readable", ""),
        "hijri": hijri_str,
        "Fajr": timings["Fajr"].split()[0],
        "Sunrise": timings["Sunrise"].split()[0],
        "Dhuhr": timings["Dhuhr"].split()[0],
        "Asr": timings["Asr"].split()[0],
        "Maghrib": timings["Maghrib"].split()[0],
        "Isha": timings["Isha"].split()[0],
    }


# ----------------------------------------------------------------
# الأذكار وتنبيهات الصلاة
# ----------------------------------------------------------------
ADHKAR_CATEGORIES = {
    "morning": {
        "ar_title": "أذكار الصباح",
        "en_title": "Morning Adhkar",
        "ar": [
            "أَصْبَحْنَا وَأَصْبَحَ الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ.",
            "اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ.",
            "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ: عَدَدَ خَلْقِهِ، وَرِضَا نَفْسِهِ، وَزِنَةَ عَرْشِهِ، وَمِدَادَ كَلِمَاتِهِ.",
        ],
        "en": [
            "We have reached the morning and at this very time all sovereignty belongs to Allah, and all praise is for Allah.",
            "O Allah, by Your leave we have reached the morning and by Your leave we have reached the evening.",
            "Glory is to Allah and praise is to Him, by the multitude of His creation and His pleasure.",
        ],
    },
    "evening": {
        "ar_title": "أذكار المساء",
        "en_title": "Evening Adhkar",
        "ar": [
            "أَمْسَيْنَا وَأَمْسَى الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ.",
            "أَعُوذُ بِكَلِمَاتِ اللَّهِ التَّامَّاتِ مِنْ شَرِّ مَا خَلَقَ.",
            "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ.",
        ],
        "en": [
            "We have reached the evening and at this very time all sovereignty belongs to Allah.",
            "I seek refuge in the Perfect Words of Allah from the evil of what He has created.",
            "O Allah, I ask You for pardon and well-being in this world and the next.",
        ],
    },
    "sleep": {
        "ar_title": "أذكار النوم",
        "en_title": "Sleep Adhkar",
        "ar": [
            "بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا.",
            "اللَّهُمَّ قِنِي عَذَابَكَ يَوْمَ تَبْعَثُ عِبَادَكَ.",
            "سُبْحَانَ اللَّهِ (33)، وَالْحَمْدُ لِلَّهِ (33)، وَاللَّهُ أَكْبَرُ (34).",
        ],
        "en": [
            "In Your name O Allah, I die and I live.",
            "O Allah, protect me from Your punishment on the day You resurrect Your servants.",
            "SubhanAllah (33), Alhamdulillah (33), Allahu Akbar (34).",
        ],
    },
    "after_prayer": {
        "ar_title": "أذكار بعد الصلاة",
        "en_title": "After-Prayer Adhkar",
        "ar": [
            "أَسْتَغْفِرُ اللَّهَ (ثلاثاً)، اللَّهُمَّ أَنْتَ السَّلَامُ وَمِنْكَ السَّلَامُ، تَبَارَكْتَ يَا ذَا الْجَلَالِ وَالْإِكْرَامِ.",
            "لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ.",
            "اللَّهُمَّ أَعِنِّي عَلَى ذِكْرِكَ، وَشُكْرِكَ، وَحُسْنِ عِبَادَتِكَ.",
        ],
        "en": [
            "I seek the forgiveness of Allah (three times). O Allah, You are Peace and from You comes peace.",
            "None has the right to be worshipped but Allah alone, without partner.",
            "O Allah, help me to remember You, to thank You, and to worship You in the best manner.",
        ],
    },
}

CATEGORY_ALIASES = {
    "morning": "morning",
    "الصباح": "morning",
    "صباح": "morning",
    "evening": "evening",
    "المساء": "evening",
    "مساء": "evening",
    "sleep": "sleep",
    "النوم": "sleep",
    "نوم": "sleep",
    "after_prayer": "after_prayer",
    "after": "after_prayer",
    "الصلاة": "after_prayer",
    "بعد_الصلاة": "after_prayer",
}

PRAYER_NAMES_AR = {
    "Fajr": "الفجر",
    "Dhuhr": "الظهر",
    "Asr": "العصر",
    "Maghrib": "المغرب",
    "Isha": "العشاء",
}


def get_adhkar_by_category(category_key=None, lang="ar"):
    """يرجّع (title, items_list) لفئة معينة أو نصاً منسقاً لجميع الفئات."""
    lang = "en" if lang == "en" else "ar"
    if category_key:
        cat = ADHKAR_CATEGORIES.get(category_key)
        if not cat:
            return None
        title = cat["ar_title"] if lang == "ar" else cat["en_title"]
        return title, cat.get(lang) or cat["ar"]

    lines = []
    for cat in ADHKAR_CATEGORIES.values():
        title = cat["ar_title"] if lang == "ar" else cat["en_title"]
        items = cat.get(lang) or cat["ar"]
        lines.append(f"<b>{esc(title)}</b>:")
        for idx, item in enumerate(items, 1):
            lines.append(f"{idx}. {esc(item)}")
        lines.append("")
    header = "📿 <b>الأذكار المتنوعة</b>\n\n" if lang == "ar" else "📿 <b>Adhkar Collection</b>\n\n"
    return header + "\n".join(lines).strip()


def get_random_adhkar(lang="ar"):
    """يرجّع ذكراً عشوائياً مع اسم فئته."""
    lang = "en" if lang == "en" else "ar"
    key = random.choice(list(ADHKAR_CATEGORIES.keys()))
    cat = ADHKAR_CATEGORIES[key]
    title = cat["ar_title"] if lang == "ar" else cat["en_title"]
    text = random.choice(cat.get(lang) or cat["ar"])
    return title, text


def get_upcoming_prayer_alert(timings_dict, minutes_before=10, tz_name="Asia/Damascus"):
    """
    يتحقق إذا تبقى على إحدى الصلوات الخمس عدد دقائق يطابق نافذة التنبيه
    قبل الأذان بـ minutes_before دقائق (بتوقيت دمشق/حمص).
    يرجّع (prayer_key, prayer_time_str, remaining_mins, day_str) أو None.
    """
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    day_str = now.strftime("%Y-%m-%d")

    for p_key in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"):
        raw_time = timings_dict.get(p_key)
        if not raw_time:
            continue
        hh, mm = map(int, raw_time.split(":")[:2])
        prayer_dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if prayer_dt < now - timedelta(minutes=2):
            continue
        diff_seconds = (prayer_dt - now).total_seconds()
        target_seconds = minutes_before * 60
        if (target_seconds - 45) <= diff_seconds <= (target_seconds + 45):
            rem_mins = max(1, round(diff_seconds / 60))
            return p_key, f"{hh:02d}:{mm:02d}", rem_mins, day_str
    return None


# ----------------------------------------------------------------
# آلة حاسبة آمنة (بدون eval)
# ----------------------------------------------------------------
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_NAMES = {
    "pi": math.pi,
    "e": math.e,
    "sqrt": math.sqrt,
    "sin": lambda x: math.sin(math.radians(x)),
    "cos": lambda x: math.cos(math.radians(x)),
    "tan": lambda x: math.tan(math.radians(x)),
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "round": round,
}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _NAMES and not callable(_NAMES[node.id]):
        return _NAMES[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _NAMES:
        fn = _NAMES[node.func.id]
        if not callable(fn) or node.keywords:
            raise ValueError("bad call")
        return fn(*(_eval_node(a) for a in node.args))
    raise ValueError("disallowed expression")


def safe_calc(expr):
    tree = ast.parse(expr.strip(), mode="eval")
    val = _eval_node(tree)
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            raise ValueError("math domain error")
        return f"{val:.10g}"
    return str(val)


# ----------------------------------------------------------------
# توليد كلمة سر
# ----------------------------------------------------------------
def make_password(length=16):
    length = max(8, min(int(length), 64))
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    while True:
        pw = "".join(random.choice(alphabet) for _ in range(length))
        if (
            any(c.islower() for c in pw)
            and any(c.isupper() for c in pw)
            and any(c.isdigit() for c in pw)
            and any(c in "!@#$%^&*" for c in pw)
        ):
            return pw