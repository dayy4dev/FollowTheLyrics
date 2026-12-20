import contextlib
import json
import logging
import os
import sys
import tempfile
from typing import Any

logger = logging.getLogger(__name__)

APP_NAME = "FollowTheLyrics"
OVERLAY_TITLE = APP_NAME + " Overlay"
OLD_NAMES = ("LyricsOverlay", "Lyrics Overlay")
PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(os.path.dirname(PACKAGE_DIR))
FROZEN = bool(getattr(sys, "frozen", False))
CYBER = FROZEN and os.path.basename(sys.executable).lower().startswith(
    "followthecyber"
)
CYBER_DEV = not FROZEN or "dev" in os.path.basename(sys.executable).lower()
CYBER_BETA = "1.0"
CYBER_NAME = f"FollowTheCyber {CYBER_BETA}"
SHOWN_NAME = CYBER_NAME if CYBER else APP_NAME


def _user_config_root():
    if sys.platform == "win32":
        return os.environ.get("APPDATA") or os.path.expanduser("~")
    if sys.platform == "darwin":
        return os.path.join(
            os.path.expanduser("~"), "Library", "Application Support"
        )
    return os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )


def _data_dir():
    if not FROZEN:
        return os.environ.get("FTL_DATA_DIR") or PROJECT_ROOT
    base = _user_config_root()
    path = os.path.join(base, APP_NAME)
    old = os.path.join(base, "LyricsOverlay")
    try:
        if os.path.isdir(old) and not os.path.exists(path):
            os.rename(old, path)
    except OSError:
        pass
    with contextlib.suppress(OSError):
        os.makedirs(path, exist_ok=True)
    return path


DATA_DIR = _data_dir()
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")

MODES = {
    "classic": (
        "Classique",
        "Les lignes défilent dans un coin, comme sur Spotify.",
    ),
    "edit": ("Edit", "Chaque ligne surgit à un endroit différent de l'écran."),
    "typewriter": (
        "Machine à écrire",
        "Les lettres s'écrivent au fil du chant.",
    ),
}
POSITIONS = {"left": "Gauche", "center": "Centre", "right": "Droite"}
COLORS = {"album": "Couleurs de l'album", "white": "Blanc lumineux"}
STYLES = {"kinetic": "Cinétique", "karaoke": "Karaoké", "simple": "Simple"}
TITLE_DROP = {"always": "Toujours", "desktop": "Hors jeu", "never": "Jamais"}
HOME_VISUALIZER_MODES = {"bars": "Bars", "wave": "Wave", "off": "Off"}
HOME_VISUALIZER_SPEEDS = {
    "calm": "Calm",
    "normal": "Normal",
    "lively": "Lively",
}
HOME_PROGRESS_STYLES = {
    "smooth": "Smooth",
    "minimal": "Minimal",
    "segments": "Segments",
}
HOME_TIME_DISPLAYS = {
    "elapsed": "Elapsed / total",
    "remaining": "Remaining / total",
    "off": "Hidden",
}
LYRIC_SOURCES = {
    "auto": "Automatique",
    "lrclib": "LRCLIB",
    "netease": "NetEase",
}
TRANSLATION_TARGETS = {
    "auto": "Suivre la langue de l'appli",
    "id": "Bahasa Indonesia",
    "en": "English",
    "fr": "Français",
    "es": "Español",
    "zh-CN": "中文",
    "ru": "Русский",
    "ja": "日本語",
}


def app_label(app_id: str) -> str:
    low = app_id.lower()
    for needle, name in (
        ("spotify", "Spotify"),
        ("operagx", "Opera GX"),
        ("opera", "Opera"),
        ("chrome", "Google Chrome"),
        ("msedge", "Microsoft Edge"),
        ("firefox", "Firefox"),
        ("brave", "Brave"),
        ("deezer", "Deezer"),
        ("applemusic", "Apple Music"),
        ("itunes", "iTunes"),
        ("zunemusic", "Lecteur multimédia"),
        ("vlc", "VLC"),
        ("musicbee", "MusicBee"),
        ("aimp", "AIMP"),
        ("winamp", "Winamp"),
        ("mediamonkey", "MediaMonkey"),
        ("tidal", "Tidal"),
        ("amazon", "Amazon Music"),
        ("discord", "Discord"),
        ("riotclient", "Riot Client"),
    ):
        if needle in low:
            return name
    name = app_id.split("!", maxsplit=1)[0].rsplit("\\", maxsplit=1)[-1]
    return name[:-4] if name.lower().endswith(".exe") else name


RECOMMENDED_FONTS = [
    "Segoe UI Variable Display",
    "Bahnschrift",
    "Segoe UI Black",
    "Arial Black",
    "Impact",
    "Franklin Gothic Heavy",
    "Gill Sans Ultra Bold",
    "Montserrat",
    "Poppins",
    "Inter",
    "Ink Free",
    "Segoe Print",
    "Cascadia Code",
    "Consolas",
    "Courier New",
    "Georgia",
    "Trebuchet MS",
]

DEFAULTS: dict[str, Any] = {
    "mode": "edit",
    "position": "left",
    "color": "album",
    "font": "Segoe UI Variable Display",
    "style": "kinetic",
    "scale": 1.0,
    "offset": 0.0,
    "translation": False,
    "translation_lang": "auto",
    "romaji": False,
    "shadow_enabled": True,
    "shadow_opacity": 0.7,
    "shadow_blur": 0.6,
    "shadow_offset_x": 0,
    "shadow_offset_y": 1,
    "shadow_color": "#000000",
    "glow_enabled": True,
    "glow_intensity": 0.8,
    "outline_enabled": False,
    "outline_width": 1.5,
    "outline_color": "#000000",
    "romaji_scale": 0.32,
    "romaji_gap": 1,
    "romaji_opacity": 0.8,
    "romaji_italic": False,
    "romaji_color": "#FFFFFF",
    "romaji_shadow": True,
    "translation_scale": 0.5,
    "translation_gap": 2,
    "translation_opacity": 0.82,
    "translation_italic": True,
    "translation_color": "#FFFFFF",
    "translation_shadow": True,
    "card_blur": True,
    "card_blur_radius": 18,
    "card_opacity": 0.78,
    "card_frost": 0.1,
    "card_duration": 5.0,
    "card_always": False,
    "lang": "en",
    "liriqo": True,
    "lyrics_source": "auto",
    "beat": True,
    "card": True,
    "particles": True,
    "tilt": True,
    "stack": True,
    "title_drop": "always",
    "sources_blocked": [],
    "sites_off": [],
    "sites_other": False,
    "welcomed": False,
    "glass": True,
    "modern_ui": False,
    "screen": "",
    "home_visualizer": "bars",
    "home_visualizer_speed": "normal",
    "home_progress_style": "smooth",
    "home_progress_time": "elapsed",
}


APPEARANCE_KEYS = (
    "shadow_enabled",
    "shadow_opacity",
    "shadow_blur",
    "shadow_offset_x",
    "shadow_offset_y",
    "shadow_color",
    "glow_enabled",
    "glow_intensity",
    "outline_enabled",
    "outline_width",
    "outline_color",
    "romaji_scale",
    "romaji_gap",
    "romaji_opacity",
    "romaji_italic",
    "romaji_color",
    "romaji_shadow",
    "translation_scale",
    "translation_gap",
    "translation_opacity",
    "translation_italic",
    "translation_color",
    "translation_shadow",
    "card_blur",
    "card_blur_radius",
    "card_opacity",
    "card_frost",
    "card_duration",
    "card_always",
)


def _valid_hex_color(value: object, fallback: str) -> str:
    if (
        isinstance(value, str)
        and len(value) == 7
        and value[0] == "#"
        and all(c in "0123456789abcdefABCDEF" for c in value[1:])
    ):
        return value.upper()
    return fallback


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            saved = json.load(f)
        cfg.update(saved)
        if "lang" not in saved:
            cfg["lang"] = "fr"
    except (OSError, ValueError, TypeError):
        pass
    if cfg.get("lang") not in ("en", "fr", "es", "zh", "ru", "ja"):
        cfg["lang"] = DEFAULTS["lang"]
    if cfg.get("style") == "pop":
        cfg["style"] = "kinetic"
    for key in ("sources_blocked", "sites_off"):
        if not isinstance(cfg.get(key), list):
            cfg[key] = []
    for key, allowed in (
        ("mode", MODES),
        ("position", POSITIONS),
        ("color", COLORS),
        ("style", STYLES),
        ("translation_lang", TRANSLATION_TARGETS),
        ("title_drop", TITLE_DROP),
        ("home_visualizer", HOME_VISUALIZER_MODES),
        ("home_visualizer_speed", HOME_VISUALIZER_SPEEDS),
        ("home_progress_style", HOME_PROGRESS_STYLES),
        ("home_progress_time", HOME_TIME_DISPLAYS),
    ):
        if cfg.get(key) not in allowed:
            cfg[key] = DEFAULTS[key]
    try:
        cfg["scale"] = min(1.6, max(0.7, float(cfg["scale"])))
        cfg["offset"] = float(cfg["offset"])
    except (TypeError, ValueError):
        cfg["scale"], cfg["offset"] = 1.0, 0.0
    if not isinstance(cfg.get("romaji"), bool):
        cfg["romaji"] = False
    for key in (
        "shadow_enabled",
        "glow_enabled",
        "outline_enabled",
        "romaji_italic",
        "romaji_shadow",
        "translation_italic",
        "translation_shadow",
        "card_blur",
        "card_always",
    ):
        if not isinstance(cfg.get(key), bool):
            cfg[key] = DEFAULTS[key]
    for key, low, high in (
        ("shadow_opacity", 0.0, 1.0),
        ("shadow_blur", 0.0, 2.0),
        ("glow_intensity", 0.0, 2.0),
        ("outline_width", 0.5, 4.0),
        ("romaji_scale", 0.2, 0.6),
        ("romaji_opacity", 0.2, 1.0),
        ("translation_scale", 0.3, 0.8),
        ("translation_opacity", 0.2, 1.0),
        ("card_opacity", 0.35, 1.0),
        ("card_frost", 0.0, 0.4),
        ("card_duration", 2.0, 15.0),
    ):
        try:
            cfg[key] = min(high, max(low, float(cfg[key])))
        except (TypeError, ValueError):
            cfg[key] = DEFAULTS[key]
    for key, low, high in (
        ("shadow_offset_x", -16, 16),
        ("shadow_offset_y", -16, 16),
        ("romaji_gap", -6, 16),
        ("translation_gap", -4, 24),
        ("card_blur_radius", 0, 32),
    ):
        try:
            cfg[key] = min(high, max(low, round(float(cfg[key]))))
        except (TypeError, ValueError):
            cfg[key] = DEFAULTS[key]
    for key in (
        "shadow_color",
        "outline_color",
        "romaji_color",
        "translation_color",
    ):
        cfg[key] = _valid_hex_color(cfg.get(key), DEFAULTS[key])
    if not isinstance(cfg.get("modern_ui"), bool):
        cfg["modern_ui"] = False
    if not isinstance(cfg.get("screen"), str):
        cfg["screen"] = ""
    for old in ("theme",):
        cfg.pop(old, None)
    return cfg


def write_json(path, data, indent=2):
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise


def save_config(cfg):
    try:
        write_json(CONFIG_PATH, cfg)
    except OSError:
        logger.warning("save_config failed", exc_info=True)
