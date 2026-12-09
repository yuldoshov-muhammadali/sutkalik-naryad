"""Qishki bezak (25-bosqich, CLAUDE.md 74-band).

- 1-dekabrdan fevral oxirigacha — qor: sarlavhada, bosh sahifa bannerida va kirish sahifasida;
- 1-dekabrdan 15-yanvargacha (Yangi yil) — emblemalarda Qorboboning qizil telpagi, sarlavha ostida gulchambar,
  kirish sahifasi va bosh sahifa bannerida kiyiklar tortgan chanada Qorbobo.

Hammasi faqat CSS (`static/css/qish.css`) va SVG bilan — JavaScript yo'q, CSP o'zgarmaydi. Admin Sozlamalarda
o'chirib qo'yishi mumkin (`Setting.winter_decor_enabled`). Rasmiy PDF va boshqaruv paneli o'zgarmaydi.
Mavsumdan tashqarida bazaga so'rov ham yuborilmaydi; mavsumda sozlama 60 soniya keshda turadi.
"""

from __future__ import annotations

import datetime as dt

from django.core.cache import cache
from django.utils import timezone

CACHE_KEY = "naryad:qishki_bezak"
CACHE_SECONDS = 60
SNOW_MONTHS = (12, 1, 2)
FESTIVE_LAST_JANUARY_DAY = 15

# Qor uchqunlari soni (static/css/qish.css dagi nth-child qoidalari 60 tagacha)
FLAKES = {"header": 18, "hero": 40, "page": 50}


def season(today: dt.date) -> tuple[bool, bool]:
    """(qor, Yangi yil bezagi) — faqat sanaga qarab."""
    snow = today.month in SNOW_MONTHS
    festive = today.month == 12 or (today.month == 1 and today.day <= FESTIVE_LAST_JANUARY_DAY)
    return snow, festive


def enabled() -> bool:
    """Sozlamadagi belgi (keshda). Sozlama saqlanganda kesh tozalanadi (`Setting.save`)."""
    value = cache.get(CACHE_KEY)
    if value is None:
        from .models import Setting

        value = Setting.objects.filter(pk=Setting.SINGLETON_PK).values_list("winter_decor_enabled", flat=True).first()
        value = True if value is None else bool(value)
        cache.set(CACHE_KEY, value, CACHE_SECONDS)
    return value


def context(today: dt.date | None = None) -> dict:
    snow, festive = season(today or timezone.localdate())
    if snow and not enabled():
        snow = festive = False
    return {
        "snow": snow,
        "festive": festive,
        "header": range(FLAKES["header"]) if snow else (),
        "hero": range(FLAKES["hero"]) if snow else (),
        "page": range(FLAKES["page"]) if snow else (),
    }


def forget() -> None:
    cache.delete(CACHE_KEY)
