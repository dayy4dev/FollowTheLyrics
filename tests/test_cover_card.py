import random
import types

import pytest
from PyQt6.QtGui import QColor
from PyQt6.QtGui import QImage
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QApplication

from followthelyrics import desktop
from followthelyrics.config import games
from followthelyrics.config import settings
from followthelyrics.overlay import effects
from followthelyrics.overlay import window


@pytest.fixture
def overlay():
    app = QApplication.instance() or QApplication([])
    o = window.Overlay(
        dict(settings.DEFAULTS, card=True),
        games.DEFAULT_PROFILES,
        desktop.current().windowing,
        clock=lambda: 1.0,
        rng=random.Random(3),
    )
    o.timer.stop()
    o.top_timer.stop()
    o.setGeometry(0, 0, 960, 720)
    o.alpha = 1.0
    o.card_since = 0.0
    o.track = types.SimpleNamespace(
        title="Kawaikutegomen (feat. capi)",
        artist="HoneyWorks",
        duration=210.0,
    )
    o.state = "ok"
    o.word_sync = True
    yield o
    o.close()
    app.processEvents()


def _render_card(o):
    img = QImage(960, 220, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    o.draw_card(p)
    p.end()
    return effects.image_rows(img)[:, : 960 * 4].reshape(220, 960, 4)


def test_cover_card_renders_placeholder_vinyl(overlay):
    overlay.cover_img = None

    arr = _render_card(overlay)

    assert int(arr[:, :, 3].max()) > 200
    assert overlay.card_rect().top() == 0.0
    assert overlay.card_rect().height() == pytest.approx(108.0)


def test_cover_card_crops_non_square_cover_and_progress(overlay):
    cover = QImage(320, 180, QImage.Format.Format_ARGB32_Premultiplied)
    cover.fill(QColor("#E85D75"))
    overlay.cover_img = cover
    overlay.accent = [QColor("#E85D75"), QColor("#6C63FF"), QColor("#FFD166")]
    overlay.playback.reset(63.0, True, 1.0)

    arr = _render_card(overlay)

    assert int(arr[:, :, 3].max()) > 200
    assert overlay._fmt_time(23) == "0:23"
    assert overlay._fmt_time(248) == "4:08"


def test_dynamic_island_centered_and_morphs_expand_and_collapse(overlay):
    rect = overlay.card_rect()
    assert rect.center().x() == pytest.approx(overlay.width() / 2, abs=1.0)
    assert rect.top() == 0.0

    r_start, _, ear_start, _, content_start = overlay._island_state(rect, 0.04)
    r_mid, _, ear_mid, _, content_mid = overlay._island_state(rect, 1.5)
    r_end, _, _, _, content_end = overlay._island_state(rect, 4.9)

    assert r_start.width() < rect.width()
    assert r_start.height() < rect.height()
    assert content_start == 0.0
    assert ear_start > 0
    assert r_mid.width() == pytest.approx(rect.width())
    assert ear_mid > 0
    assert content_mid == 1.0
    assert r_end.width() < rect.width()
    assert content_end == 0.0


def test_card_always_and_preview_card(overlay):
    overlay.cfg["card_always"] = True
    overlay.card_since = -100.0
    assert overlay.card_visible() is True
    r_always, _, _, _, content_always = overlay._island_state(
        overlay.card_rect(), 100.0
    )
    assert r_always.width() == pytest.approx(overlay.card_rect().width())
    assert content_always == 1.0

    overlay.cfg["card_always"] = False
    overlay.track = None
    overlay.preview_card()
    assert overlay.track is not None
    assert overlay.card_visible() is True


def test_frosted_cover_is_cached_and_respects_blur_toggle(overlay):
    cover = QImage(160, 120, QImage.Format.Format_ARGB32_Premultiplied)
    cover.fill(QColor("#E85D75"))
    overlay.cover_img = cover
    overlay.cfg["card_blur"] = True
    overlay.cfg["card_blur_radius"] = 20

    first = overlay._frosted_cover(20)
    second = overlay._frosted_cover(20)
    assert first is not None
    assert first is second

    overlay.cfg["card_blur"] = False
    solid = _render_card(overlay)
    overlay.cfg["card_blur"] = True
    overlay.cfg["card_opacity"] = 0.72
    frosted = _render_card(overlay)
    assert int(solid[:, :, 3].max()) > 180
    assert int(frosted[:, :, 3].max()) > 150
    assert not (solid == frosted).all()
