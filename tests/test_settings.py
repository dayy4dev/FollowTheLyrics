import json
import os

import pytest

from followthelyrics.config import settings


def test_write_json_replaces_the_file_atomically(tmp_path):
    target = tmp_path / "config.json"
    target.write_text('{"old": true}', encoding="utf-8")

    settings.write_json(str(target), {"new": "é"})

    assert json.loads(target.read_text(encoding="utf-8")) == {"new": "é"}
    assert os.listdir(tmp_path) == ["config.json"]


def test_write_json_keeps_the_old_file_when_serialising_fails(tmp_path):
    target = tmp_path / "config.json"
    target.write_text('{"old": true}', encoding="utf-8")

    with pytest.raises(TypeError):
        settings.write_json(str(target), {"bad": object()})

    assert json.loads(target.read_text(encoding="utf-8")) == {"old": True}
    assert os.listdir(tmp_path) == ["config.json"]


@pytest.fixture
def config_path(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", str(path))
    return path


def test_load_config_returns_defaults_without_a_file(config_path):
    assert settings.load_config() == settings.DEFAULTS


def test_load_config_repairs_invalid_values(config_path):
    config_path.write_text(
        json.dumps(
            {
                "mode": "nope",
                "style": "pop",
                "scale": 9,
                "sites_off": "youtube",
                "theme": "dark",
                "font": "Impact",
            }
        ),
        encoding="utf-8",
    )

    cfg = settings.load_config()

    assert cfg["mode"] == settings.DEFAULTS["mode"]
    assert cfg["style"] == "kinetic"
    assert cfg["scale"] == 1.6
    assert cfg["sites_off"] == []
    assert "theme" not in cfg
    assert cfg["font"] == "Impact"


def test_load_config_resets_unreadable_numbers(config_path):
    config_path.write_text(json.dumps({"offset": "abc"}), encoding="utf-8")

    cfg = settings.load_config()

    assert (cfg["scale"], cfg["offset"]) == (1.0, 0.0)


def test_save_then_load_round_trips(config_path):
    cfg = settings.load_config()
    cfg["position"] = "right"

    settings.save_config(cfg)

    assert settings.load_config()["position"] == "right"


@pytest.mark.parametrize(
    ("app_id", "label"),
    [
        ("Spotify.exe", "Spotify"),
        ("Chrome", "Google Chrome"),
        ("C:\\Apps\\Foobar2000.exe", "Foobar2000"),
        ("Some.App!Main", "Some.App"),
    ],
)
def test_app_label(app_id, label):
    assert settings.app_label(app_id) == label


def test_load_config_validates_translation_lang(config_path):
    config_path.write_text(
        json.dumps({"translation_lang": "id"}), encoding="utf-8"
    )
    assert settings.load_config()["translation_lang"] == "id"

    config_path.write_text(
        json.dumps({"translation_lang": "xx"}), encoding="utf-8"
    )
    assert settings.load_config()["translation_lang"] == "auto"


def test_load_config_validates_appearance_settings(config_path):
    config_path.write_text(
        json.dumps(
            {
                "shadow_enabled": "no",
                "shadow_opacity": 9.0,
                "shadow_blur": -1.0,
                "shadow_offset_x": 99,
                "shadow_offset_y": -99,
                "shadow_color": "#1122aa",
                "outline_width": 10.0,
                "outline_color": "invalid",
                "romaji_scale": 0.05,
                "romaji_gap": 40,
                "translation_opacity": 0.01,
                "card_blur": "yes",
                "card_blur_radius": 99,
                "card_opacity": 0.1,
                "card_frost": 2.0,
                "card_duration": 99.0,
                "card_always": "yes",
            }
        ),
        encoding="utf-8",
    )

    cfg = settings.load_config()

    assert cfg["shadow_enabled"] is True
    assert cfg["shadow_opacity"] == 1.0
    assert cfg["shadow_blur"] == 0.0
    assert cfg["shadow_offset_x"] == 16
    assert cfg["shadow_offset_y"] == -16
    assert cfg["shadow_color"] == "#1122AA"
    assert cfg["outline_width"] == 4.0
    assert cfg["outline_color"] == "#000000"
    assert cfg["romaji_scale"] == 0.2
    assert cfg["romaji_gap"] == 16
    assert cfg["translation_opacity"] == 0.2
    assert cfg["card_blur"] is True
    assert cfg["card_blur_radius"] == 32
    assert cfg["card_opacity"] == 0.35
    assert cfg["card_frost"] == 0.4
    assert cfg["card_duration"] == 15.0
    assert cfg["card_always"] is False
