"""
handlers/fun.py - التسلية: اقتباس.
"""
import random

import database as db
from guard import guard
from utils import esc

QUOTES = {
    "ar": [
        "«ليس الفخر ألا نسقط أبداً، بل أن ننهض كلما سقطنا.» - كونفوشيوس",
        "«العلم يرفع بيوتاً لا عماد لها، والجهل يهدم بيت العز والكرم.»",
        "«اطلبوا العلم من المهد إلى اللحد.»",
        "«من جدّ وجد، ومن زرع حصد.»",
        "«النجاح هو أن تنهض أكثر مما سقطت.»",
    ],
    "en": [
        "“The only way to do great work is to love what you do.” - Steve Jobs",
        "“It always seems impossible until it's done.” - Nelson Mandela",
        "“Whether you think you can or you think you can't, you're right.” - Henry Ford",
        "“Stay hungry, stay foolish.” - Stewart Brand",
        "“Well done is better than well said.” - Benjamin Franklin",
    ],
}


def register(bot):
    @bot.message_handler(commands=["quote"])
    @guard
    def cmd_quote(m):
        lang = db.get_lang(m.from_user.id)
        pool = QUOTES.get(lang) or QUOTES["ar"]
        bot.send_message(m.chat.id, esc(random.choice(pool)))