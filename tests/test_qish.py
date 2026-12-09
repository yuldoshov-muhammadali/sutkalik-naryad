"""25-bosqich: qishki bezak (CLAUDE.md 74-band) — mavsum sanalari, sozlama, sahifalar, PDF o'zgarmaydi."""

from __future__ import annotations

import datetime as dt

import pytest
from django.core.cache import cache
from django.urls import reverse

from naryad import winter
from naryad.models import Setting, User

PASSWORD = "Kuchli-parol-2026"
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clean_cache():
    cache.delete(winter.CACHE_KEY)
    yield
    cache.delete(winter.CACHE_KEY)


def on(monkeypatch, day: dt.date):
    monkeypatch.setattr(winter.timezone, "localdate", lambda: day)


@pytest.mark.parametrize("day, snow, festive", [
    (dt.date(2026, 11, 30), False, False),
    (dt.date(2026, 12, 1), True, True),
    (dt.date(2026, 12, 31), True, True),
    (dt.date(2027, 1, 15), True, True),
    (dt.date(2027, 1, 16), True, False),
    (dt.date(2027, 2, 28), True, False),
    (dt.date(2027, 3, 1), False, False),
    (dt.date(2027, 7, 10), False, False),
])
def test_season_dates(day, snow, festive):
    assert winter.season(day) == (snow, festive)


def test_login_page_festive(client, db, monkeypatch):
    on(monkeypatch, dt.date(2026, 12, 20))
    html = client.get(reverse("login")).content.decode()
    assert "css/qish.css" in html
    for testid in ("qish-qor", "qish-telpak", "qish-chana", "qish-gulchambar"):
        assert f'data-testid="{testid}"' in html, testid
    assert html.count('data-testid="qish-telpak"') == 2  # sarlavha va katta emblema
    assert "<script>" not in html.split("</head>")[1]  # faqat CSS/SVG — inline JavaScript yo'q


def test_after_new_year_only_snow(client, db, monkeypatch):
    on(monkeypatch, dt.date(2027, 1, 20))
    html = client.get(reverse("login")).content.decode()
    assert "css/qish.css" in html and 'data-testid="qish-qor"' in html
    assert "qish-telpak" not in html and "qish-chana" not in html and "qish-gulchambar" not in html


def test_summer_nothing_and_no_query(client, db, monkeypatch):
    on(monkeypatch, dt.date(2027, 6, 1))
    monkeypatch.setattr(winter, "enabled", lambda: pytest.fail("mavsumdan tashqarida sozlama o'qilmasin"))
    html = client.get(reverse("login")).content.decode()
    assert "css/qish.css" not in html and 'data-testid="qish-' not in html


def test_admin_can_turn_off(client, db, monkeypatch):
    on(monkeypatch, dt.date(2026, 12, 20))
    assert "qish-telpak" in client.get(reverse("login")).content.decode()
    setting = Setting.load()
    setting.winter_decor_enabled = False
    setting.save()  # kesh tozalanadi — darhol o'chadi
    html = client.get(reverse("login")).content.decode()
    assert "css/qish.css" not in html and 'data-testid="qish-' not in html


def test_staff_home_and_inner_pages(client, db_cadets, monkeypatch):
    on(monkeypatch, dt.date(2026, 12, 20))
    admin = User.objects.create_user("kursboshligi", password=PASSWORD, role="admin")
    client.force_login(admin)
    home = client.get(reverse("home")).content.decode()
    assert home.count('data-testid="qish-telpak"') == 2 and 'data-testid="qish-chana"' in home  # sarlavha + banner
    weeks = client.get(reverse("week_list")).content.decode()
    assert 'data-testid="qish-gulchambar"' in weeks and "qish-chana" not in weeks  # ichki sahifalarda faqat sarlavha


def test_pdf_unchanged(db_cadets, monkeypatch):
    from naryad import days, pdf, services
    from naryad.models import DutyWeek, InitialRotation, Post, StudyGroup

    from .conftest import INITIAL_ROTATION

    on(monkeypatch, dt.date(2026, 12, 20))
    for code, group in INITIAL_ROTATION.items():
        InitialRotation.objects.create(post=Post.objects.get(code=code), group=StudyGroup.objects.get(code=group))
    sunday = dt.date(2026, 12, 13)
    DutyWeek.objects.create(start_date=sunday)
    admin = User.objects.create_user("kursboshligi", password=PASSWORD, role="admin")
    day = services.generate_draft(sunday, admin)
    days.approve(sunday, admin, day.version)
    html = pdf.render_html([day])
    assert "qish" not in html and "telpak" not in html
