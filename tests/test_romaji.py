import itertools
import json
import random
import types

import numpy as np
import pytest
from PyQt6.QtGui import QBrush
from PyQt6.QtGui import QColor
from PyQt6.QtGui import QImage
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QApplication

from followthelyrics import desktop
from followthelyrics.config import games
from followthelyrics.config import settings
from followthelyrics.lyrics import model
from followthelyrics.lyrics import romaji
from followthelyrics.overlay import effects
from followthelyrics.overlay import window


def test_is_japanese_song_distinguishes_kana_from_chinese_and_latin():
    jp = [model.Line(1.0, "音を上げて"), model.Line(2.0, "I love you")]
    zh = [model.Line(1.0, "你好世界"), model.Line(2.0, "再见")]
    en = [model.Line(1.0, "Turn up the sound")]

    assert romaji.is_japanese_song(jp) is True
    assert romaji.is_japanese_song(zh) is False
    assert romaji.is_japanese_song(en) is False


def test_romaji_spans_align_with_japanese_characters_only():
    text = "Hello world、世界\uff01"
    spans = romaji.romaji_spans(text)

    assert len(spans) == 1
    start, end, reading = spans[0]
    assert text[start:end] == "世界"
    assert reading == "sekai"


def test_romaji_spans_split_mixed_japanese_line():
    text = "音を上げて"
    spans = romaji.romaji_spans(text)

    assert [(text[s:e], r) for s, e, r in spans] == [
        ("音", "oto"),
        ("を", "o"),
        ("上げ", "age"),
        ("て", "te"),
    ]


def test_romaji_handles_context_kanji_sokuon_and_particles():
    text = "素敵な人に出会って"
    spans = romaji.romaji_spans(text)

    assert [(text[s:e], r) for s, e, r in spans] == [
        ("素敵", "suteki"),
        ("な", "na"),
        ("人", "hito"),
        ("に", "ni"),
        ("出会って", "deatte"),
    ]
    assert romaji.to_romaji("君の名は\u3002") == "kimi no na wa."
    assert romaji.to_romaji("ちょっと待って") == "chotto matte"


def test_to_romaji_converts_japanese_and_skips_latin_only():
    out = romaji.to_romaji("音を上げて")

    assert "oto" in out
    assert "age" in out
    assert "te" in out
    assert romaji.to_romaji("I love you") == ""
    assert romaji.to_romaji("") == ""


def test_to_romaji_cleans_punctuation_spacing():
    assert romaji.to_romaji("Hello world、世界\uff01") == "Hello world, sekai!"
    assert romaji.to_romaji("夢灯籠 (feat. test)") == "yume tourou (feat. test)"


def test_fill_romaji_skips_chinese_and_populates_japanese_only():
    zh = [model.Line(1.0, "你好世界")]
    assert romaji.fill_romaji(zh) == 0
    assert zh[0].romaji == ""
    assert zh[0].romaji_spans is None

    jp = [
        model.Line(1.0, "夜に駆ける"),
        model.Line(2.0, "Yeah"),
    ]
    assert romaji.fill_romaji(jp) == 1
    assert "yoru" in jp[0].romaji
    assert jp[0].romaji_spans
    assert jp[1].romaji == ""
    assert jp[1].romaji_spans == []


def test_settings_repairs_non_bool_romaji(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", str(path))
    path.write_text(json.dumps({"romaji": "yes"}), encoding="utf-8")

    assert settings.load_config()["romaji"] is False


@pytest.fixture
def make_overlay():
    app = QApplication.instance() or QApplication([])
    created = []

    def _make(**overrides):
        cfg = dict(settings.DEFAULTS, card=False, **overrides)
        o = window.Overlay(
            cfg,
            games.DEFAULT_PROFILES,
            desktop.current().windowing,
            clock=lambda: 0.0,
            rng=random.Random(3),
        )
        o.timer.stop()
        o.top_timer.stop()
        o.setGeometry(0, 0, 960, 720)
        created.append(o)
        return o

    yield _make
    for o in created:
        o.close()
    app.processEvents()


def test_ruby_items_place_readings_left_to_right_without_overlap(make_overlay):
    o = make_overlay(romaji=True)
    text = "心の中に光が差す"
    line = model.Line(1.0, text, romaji_spans=romaji.romaji_spans(text))
    font = o.main_font()
    rfont = o.romaji_font()
    rows, _, _ = o.wrap_text(text, font, 600)

    items = o.ruby_items(rows[0][0], 0.0, font, rfont, line)

    assert len(items) == len(line.romaji_spans)
    for prev, curr in itertools.pairwise(items):
        assert curr[1] >= prev[1] + prev[2]


def test_overlay_stacks_ruby_romaji_and_translation(make_overlay):
    base = make_overlay(romaji=False, translation=False)
    only_romaji = make_overlay(romaji=True, translation=False)
    both = make_overlay(romaji=True, translation=True)
    text = "音を上げて"
    line = model.Line(
        1.0,
        text,
        romaji="oto wo age te",
        romaji_spans=romaji.romaji_spans(text),
        translation="Turn it up",
    )

    h_base = base.block_size(line, 300)[1]
    h_romaji = only_romaji.block_size(line, 300)[1]
    h_both = both.block_size(line, 300)[1]

    assert h_romaji > h_base
    assert h_both > h_romaji


def test_overlay_on_lyrics_and_ensure_romaji(make_overlay):
    off = make_overlay(romaji=False)
    off.track_key = ("t", "a")
    off.on_lyrics(("t", "a"), [model.Line(0.0, "音を上げて")])
    assert off.lines[0].romaji == ""
    assert off.lines[0].romaji_spans is None

    off.cfg["romaji"] = True
    off.ensure_romaji()
    assert "oto" in off.lines[0].romaji
    assert off.lines[0].romaji_spans

    on = make_overlay(romaji=True)
    on.track_key = ("t2", "a2")
    on.on_lyrics(("t2", "a2"), [model.Line(0.0, "夜に駆ける")])
    assert "yoru" in on.lines[0].romaji
    assert on.lines[0].romaji_spans


@pytest.mark.parametrize(
    ("mode", "style"),
    [
        ("classic", "kinetic"),
        ("classic", "karaoke"),
        ("classic", "simple"),
        ("typewriter", "kinetic"),
    ],
)
def test_draw_block_renders_ruby_across_modes(make_overlay, mode, style):
    o = make_overlay(romaji=True, mode=mode, style=style, translation=True)
    text = "音を上げて"
    line = model.Line(
        0.0,
        text,
        chars=[(i * 0.2, (i + 1) * 0.2) for i in range(len(text))],
        romaji="oto wo age te",
        romaji_spans=romaji.romaji_spans(text),
        translation="Turn it up",
    )
    o.track_key = ("t", "a")
    o.on_lyrics(("t", "a"), [line])
    pl = o.place_line(line, [])
    o.cur = {"idx": 0, "place": pl}
    img = QImage(640, 240, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    painter = QPainter(img)
    painter.translate(320, 120)

    o.draw_block(painter, line, pl, "current", 2.0)

    painter.end()
    assert img.pixelColor(320, 120).isValid()


@pytest.mark.parametrize("px", [10, 17, 34])
def test_halo_center_aligns_with_glyph_path(make_overlay, px):
    o = make_overlay()
    font = o.main_font()
    font.setPixelSize(px)
    text = "bertemu orang yang baik"
    x, base_y = 60.0, 80.0
    glyph_img = QImage(500, 160, QImage.Format.Format_ARGB32_Premultiplied)
    glyph_img.fill(0)
    gp = QPainter(glyph_img)
    gp.fillPath(o.text_path(text, font).translated(x, base_y), QColor("#fff"))
    gp.end()
    ga = (
        effects.image_rows(glyph_img)[:, : 500 * 4]
        .reshape(160, 500, 4)[:, :, 3]
        .astype(np.float32)
    )
    xs = np.arange(500, dtype=np.float32)
    ys = np.arange(160, dtype=np.float32)
    glyph_cx = float((ga.sum(axis=0) * xs).sum() / ga.sum())
    glyph_cy = float((ga.sum(axis=1) * ys).sum() / ga.sum())

    halo_img = QImage(500, 160, QImage.Format.Format_ARGB32_Premultiplied)
    halo_img.fill(0)
    hp = QPainter(halo_img)
    o.blit_halo(
        hp, text, font, x, base_y, QColor("#000"), px * 0.08, 1.8, 1.0, dy=0.0
    )
    hp.end()
    ha = (
        effects.image_rows(halo_img)[:, : 500 * 4]
        .reshape(160, 500, 4)[:, :, 3]
        .astype(np.float32)
    )
    halo_cx = float((ha.sum(axis=0) * xs).sum() / ha.sum())
    halo_cy = float((ha.sum(axis=1) * ys).sum() / ha.sum())

    assert abs(halo_cx - glyph_cx) < 1.5
    assert abs(halo_cy - glyph_cy) < 1.5


def test_draw_text_fx_respects_shadow_glow_and_outline_settings(make_overlay):
    o = make_overlay(
        shadow_enabled=True,
        shadow_blur=0.0,
        shadow_offset_x=4,
        shadow_offset_y=2,
        glow_enabled=False,
        outline_enabled=True,
        outline_width=2.0,
    )
    img = QImage(300, 120, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    o.draw_text_fx(p, "Test", o.main_font(), 30.0, 80.0, QBrush(QColor("#fff")))
    p.end()

    arr = effects.image_rows(img)[:, : 300 * 4].reshape(120, 300, 4)
    assert int(arr[:, :, 3].max()) > 0


def test_block_size_only_adds_ruby_height_for_rows_with_romaji(make_overlay):
    o = make_overlay(romaji=True, translation=False)
    text = "Good bye boogie dance 小粋なサヨナラ"
    line = model.Line(1.0, text, romaji_spans=romaji.romaji_spans(text))
    rows, lh, _ = o.wrap_text(text, o.main_font(), 140)
    ruby_h = o.romaji_height(line)
    ruby_rows = sum(1 for row, _ in rows if o.row_has_romaji(row, line))

    assert len(rows) > 1
    assert ruby_rows < len(rows)
    _, total_h = o.block_size(line, 140)
    assert total_h == pytest.approx(lh * len(rows) + ruby_h * ruby_rows)


def test_dirty_region_expands_for_long_rotated_adlib(make_overlay):
    o = make_overlay(mode="edit", scale=0.7)
    o.track = types.SimpleNamespace(title="t", artist="a", duration=100.0)
    o.playing = True
    o.state = "ok"
    o.alpha = 1.0
    plain = model.Line(0.0, "時が止まるまで")
    with_adlib = model.Line(
        0.0, "時が止まるまで", adlib="I want you, I need your love, you and me"
    )
    o.lines = [plain]
    o.times = [0.0]
    pl = o.place_line(plain, [])
    o.cur = {"idx": 0, "place": pl, "since": -10.0}
    o.tick(0.016)
    plain_box = o.last_region.boundingRect()

    o.lines = [with_adlib]
    o.tick(0.016)
    adlib_box = o.last_region.boundingRect()

    assert adlib_box.top() < plain_box.top()
    assert adlib_box.right() > plain_box.right()
