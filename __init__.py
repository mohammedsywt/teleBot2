"""
handlers/__init__.py - يسجّل كل ملفات الأوامر.
الترتيب مهم: الأوامر المخصصة والرد الافتراضي لازم يكونوا آخر شي.
"""
from . import admin, basic, custom, fun, groups, tools


def register_all(bot):
    basic.register(bot)
    groups.register(bot)
    tools.register(bot)
    fun.register(bot)
    admin.register(bot)
    custom.register(bot)   # لازم آخر واحد (بيلتقط الأوامر غير المعروفة والنصوص العادية)