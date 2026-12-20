import random
import types

import numpy as np
import pytest
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication

from followthelyrics import desktop
from followthelyrics import i18n
from followthelyrics.addons import manager as addon_mgr
from followthelyrics.config import games
from followthelyrics.config import settings
from followthelyrics.overlay import effects
from followthelyrics.overlay import window
from followthelyrics.ui import panel


class DummyApp:
    def __init__(self, cfg, overlay):
        self.cfg = cfg
        self.overlay = overlay
        self.profiles = games.DEFAULT_PROFILES
        self.demo = False
        self.cyber = None
        self.sources = []
        self.browsers = {}
        self.hotkeys_failed = []
        self.addons = addon_mgr.AddonManager(settings.DATA_DIR)
        self.desktop = desktop.current()
        self.startup = types.SimpleNamespace(
            enabled=lambda: False,
            set=lambda v: None,
            supports_autostart=False,
        )
        self.installation = types.SimpleNamespace(
            supported=lambda: False, installed=lambda: False
        )
        self.hotkeys = types.SimpleNamespace(
            available=False,
            pretty=lambda a: "",
            pause=lambda: None,
            resume=lambda: None,
        )
        self.worker = types.SimpleNamespace(
            sources=None, browsers=None, retranslate=lambda: None
        )

    def __getattr__(self, name):
        return lambda *a, **kw: None

    def set_cfg(self, key, value):
        self.cfg[key] = value
        if key == "romaji" and value:
            self.overlay.ensure_romaji()


@pytest.fixture
def style_env():
    app = QApplication.instance() or QApplication([])
    i18n.set_language("en")
    cfg = dict(settings.DEFAULTS, romaji=True, translation=True, hotkeys={})
    clock = {"t": 0.0}
    o = window.Overlay(
        cfg,
        games.DEFAULT_PROFILES,
        desktop.current().windowing,
        clock=lambda: clock["t"],
        rng=random.Random(3),
    )
    o.timer.stop()
    o.top_timer.stop()
    o.setGeometry(0, 0, 960, 720)
    fa = DummyApp(cfg, o)
    p = panel.Panel(fa)
    p.resize(900, 760)
    p.stack.setCurrentWidget(p.pages["style"])
    p.sync_from_cfg()
    app.processEvents()
    yield app, p, o, cfg, clock
    p.close()
    o.close()
    app.processEvents()


def _img_diff(img1, img2):
    a1 = (
        effects.image_rows(img1)[:, : img1.width() * 4]
        .reshape(img1.height(), img1.width(), 4)
        .astype(int)
    )
    a2 = (
        effects.image_rows(img2)[:, : img2.width() * 4]
        .reshape(img2.height(), img2.width(), 4)
        .astype(int)
    )
    return int((np.abs(a2 - a1).sum(axis=2) > 5).sum())


def test_slider_percent_labels_are_scaled_correctly(style_env):
    app, p, _, _, _ = style_env
    cases = {
        "shadow_opacity": (70, "70 %"),
        "shadow_blur": (150, "150 %"),
        "glow_intensity": (200, "200 %"),
        "romaji_scale": (32, "32 %"),
        "romaji_opacity": (80, "80 %"),
        "translation_scale": (50, "50 %"),
        "translation_opacity": (82, "82 %"),
        "card_opacity": (78, "78 %"),
        "card_frost": (20, "20 %"),
        "outline_width": (25, "2.5 px"),
        "shadow_offset_y": (-4, "-4 px"),
        "card_duration": (75, "7.5 s"),
    }
    for key, (raw, expected) in cases.items():
        slider, lbl, *_ = p._fx_sliders[key]
        slider.setValue(raw)
        app.processEvents()
        assert lbl.text() == expected, key


def test_dependent_rows_toggle_enabled_state(style_env):
    app, p, _, _, _ = style_env
    checks = [
        (
            "shadow_enabled",
            [
                "shadow_opacity",
                "shadow_blur",
                "shadow_offset_x",
                "shadow_offset_y",
                "shadow_color",
            ],
            False,
        ),
        ("glow_enabled", ["glow_intensity"], False),
        ("outline_enabled", ["outline_width", "outline_color"], False),
        ("card_blur", ["card_blur_radius", "card_frost"], False),
        ("card_always", ["card_duration"], True),
    ]
    for toggle_key, rows, disable_when_checked in checks:
        p.opt[toggle_key].setChecked(disable_when_checked)
        app.processEvents()
        for r in rows:
            assert p._fx_rows[r].isEnabled() is False, (toggle_key, r)
        p.opt[toggle_key].setChecked(not disable_when_checked)
        app.processEvents()
        for r in rows:
            assert p._fx_rows[r].isEnabled() is True, (toggle_key, r)


def test_preview_theme_button_switches_role_and_keeps_height(style_env):
    app, p, _, _, _ = style_env
    pv = p.preview
    pv.resize(700, 176)
    app.processEvents()
    assert pv.theme_btn.property("role") == "ghost"
    assert pv.theme_btn.height() >= 30
    assert pv.theme_btn.text() == "Light bg"

    pv._toggle_bg()
    app.processEvents()
    assert pv.theme_btn.property("role") == "preview_light"
    assert pv.theme_btn.height() >= 30
    assert pv.theme_btn.text() == "Dark bg"


def test_preview_pixels_change_for_glow_shadow_and_outline(style_env):
    app, p, o, _, _ = style_env
    o.accent = [QColor("#ff8060"), QColor("#ff40a0"), QColor("#40c0ff")]
    pv = p.preview
    pv.resize(700, 176)
    app.processEvents()

    if app.platformName() == "offscreen":
        pytest.skip("requires system CJK font metrics")

    p.opt["glow_enabled"].setChecked(False)
    p._fx_sliders["glow_intensity"][0].setValue(200)
    app.processEvents()
    no_glow = pv.grab().toImage()

    p.opt["glow_enabled"].setChecked(True)
    app.processEvents()
    with_glow = pv.grab().toImage()
    assert _img_diff(no_glow, with_glow) > 1000

    p.opt["shadow_enabled"].setChecked(False)
    app.processEvents()
    no_shadow = pv.grab().toImage()
    assert _img_diff(with_glow, no_shadow) > 500

    p.opt["outline_enabled"].setChecked(True)
    app.processEvents()
    with_outline = pv.grab().toImage()
    assert _img_diff(no_shadow, with_outline) > 500


def test_reset_appearance_restores_all_defaults(style_env):
    app, p, _, cfg, _ = style_env
    p._fx_sliders["glow_intensity"][0].setValue(200)
    p._fx_sliders["card_blur_radius"][0].setValue(30)
    p.opt["outline_enabled"].setChecked(True)
    p.opt["card_always"].setChecked(True)
    app.processEvents()

    p._reset_appearance()
    app.processEvents()
    for key in settings.APPEARANCE_KEYS:
        assert cfg[key] == settings.DEFAULTS[key], key


def test_preview_card_raises_overlay_alpha_even_when_idle(style_env):
    _, _, o, _, clock = style_env
    o.track = None
    o.playing = False
    o.state = "idle"
    o.alpha = 0.0

    o.preview_card()
    for i in range(1, 12):
        clock["t"] = i * 0.05
        o.tick(0.05)

    assert o.track is not None
    assert o.card_visible() is True
    assert o.alpha > 0.5
