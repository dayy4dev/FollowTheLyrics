import logging
import re
from collections.abc import Sequence
from typing import Any

from followthelyrics.lyrics import model

logger = logging.getLogger(__name__)

_KANA = re.compile(r"[\u3040-\u309f\u30a0-\u30ff]")
_JAPANESE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?)\]}>…])")
_SPACE_AFTER_OPEN = re.compile(r"([(\[{<])\s+")
_MULTI_SPACE = re.compile(r"\s+")
_PARTICLES = {"は": "wa", "へ": "e", "を": "o"}
_JP_PUNCT = str.maketrans(
    {
        "\u3001": ",",
        "\u3002": ".",
        "\uff01": "!",
        "\uff1f": "?",
    }
)

_tagger: Any = None
_tagger_tried = False
_converter: Any = None
_converter_tried = False


def _get_tagger() -> Any:
    global _tagger, _tagger_tried
    if not _tagger_tried:
        _tagger_tried = True
        try:
            import fugashi  # noqa: PLC0415

            try:
                import unidic_lite  # noqa: PLC0415

                _tagger = fugashi.Tagger(f'-d "{unidic_lite.DICDIR}"')
            except Exception:  # noqa: BLE001
                _tagger = fugashi.Tagger()
        except Exception:
            logger.warning("fugashi initialization failed", exc_info=True)
            _tagger = None
    return _tagger


def _get_converter() -> Any:
    global _converter, _converter_tried
    if not _converter_tried:
        _converter_tried = True
        try:
            import pykakasi  # noqa: PLC0415

            _converter = pykakasi.kakasi()
        except Exception:
            logger.warning("pykakasi fallback unavailable", exc_info=True)
            _converter = None
    return _converter


def has_kana(text: str) -> bool:
    return bool(_KANA.search(text))


def has_japanese(text: str) -> bool:
    return bool(_JAPANESE.search(text))


def is_japanese_song(lines: Sequence[model.Line]) -> bool:
    return any(has_kana(line.text) for line in lines if line.text)


def _kata_to_romaji(kana: str) -> str:
    import jaconv  # noqa: PLC0415

    # Clean leftover xtsu if a small tsu ends a phrase with no following kana.
    return jaconv.kata2alphabet(kana).replace("xtsu", "t").strip()


def _fugashi_tokens(text: str) -> list[tuple[int, int, str, str]]:
    """Return merged (start, end, surface, reading) tuples for Japanese runs."""
    tagger = _get_tagger()
    if tagger is None:
        return []
    raw: list[tuple[int, int, str, str, bool]] = []
    pos = 0
    for word in tagger(text):
        surface = word.surface
        if not surface:
            continue
        if text.startswith(surface, pos):
            start = pos
        else:
            found = text.find(surface, pos)
            if found < 0:
                continue
            start = found
        end = start + len(surface)
        pos = end
        feat = word.feature
        is_particle = getattr(feat, "pos1", "") == "助詞"
        kana = getattr(feat, "kana", None) or ""
        if is_particle and surface in _PARTICLES:
            reading = _PARTICLES[surface]
        elif kana and has_japanese(surface):
            reading = kana
        else:
            reading = ""
        raw.append(
            (
                start,
                end,
                surface,
                reading,
                is_particle and surface in _PARTICLES,
            )
        )

    merged: list[tuple[int, int, str, str]] = []
    i = 0
    while i < len(raw):
        start, end, surface, reading, is_part = raw[i]
        # Merge trailing sokuon (ッ) with the next token for geminates
        # (e.g. 出会っ + て -> deatte, 待っ + て -> matte).
        while (
            reading
            and not is_part
            and reading.endswith("ッ")
            and i + 1 < len(raw)
            and raw[i + 1][3]
            and raw[i + 1][0] == end
        ):
            _nxt_s, nxt_e, nxt_surf, nxt_read, nxt_part = raw[i + 1]
            if nxt_part:
                break
            end = nxt_e
            surface += nxt_surf
            reading += nxt_read
            i += 1
        if reading and not is_part:
            roma = _kata_to_romaji(reading)
        else:
            roma = reading
        merged.append((start, end, surface, roma))
        i += 1
    return merged


def _kakasi_spans(text: str) -> list[tuple[int, int, str]]:
    converter = _get_converter()
    if converter is None:
        return []
    spans: list[tuple[int, int, str]] = []
    pos = 0
    for item in converter.convert(text):
        orig = item.get("orig") or ""
        if not orig:
            continue
        if text.startswith(orig, pos):
            start = pos
        else:
            found = text.find(orig, pos)
            if found < 0:
                continue
            start = found
        end = start + len(orig)
        pos = end
        stripped = orig.strip()
        if not stripped or not has_japanese(stripped):
            continue
        reading = (item.get("hepburn") or "").strip()
        if not reading or reading.lower() == stripped.lower():
            continue
        lead = len(orig) - len(orig.lstrip())
        trail = len(orig) - len(orig.rstrip())
        spans.append((start + lead, end - trail, reading))
    return spans


def romaji_spans(text: str) -> list[tuple[int, int, str]]:
    if not text or not has_japanese(text):
        return []
    tokens = _fugashi_tokens(text)
    if tokens:
        out: list[tuple[int, int, str]] = []
        for start, end, surface, reading in tokens:
            stripped = surface.strip()
            if (
                not stripped
                or not has_japanese(stripped)
                or not reading
                or reading.lower() == stripped.lower()
            ):
                continue
            lead = len(surface) - len(surface.lstrip())
            trail = len(surface) - len(surface.rstrip())
            out.append((start + lead, end - trail, reading))
        return out
    return _kakasi_spans(text)


def to_romaji(text: str) -> str:
    if not text or not has_japanese(text):
        return ""
    tokens = _fugashi_tokens(text)
    if tokens:
        parts = [
            (reading or surface).strip()
            for _, _, surface, reading in tokens
            if (reading or surface).strip()
        ]
    else:
        converter = _get_converter()
        if converter is None:
            return ""
        parts = [
            (item.get("hepburn") or item.get("orig") or "").strip()
            for item in converter.convert(text)
            if (item.get("hepburn") or item.get("orig") or "").strip()
        ]
    if not parts:
        return ""
    joined = " ".join(parts).translate(_JP_PUNCT)
    joined = _SPACE_BEFORE_PUNCT.sub(r"\1", joined)
    joined = _SPACE_AFTER_OPEN.sub(r"\1", joined)
    joined = _MULTI_SPACE.sub(" ", joined).strip()
    if not joined or joined.lower() == model.norm_text(text).lower():
        return ""
    return joined


def fill_romaji(lines: Sequence[model.Line]) -> int:
    if not is_japanese_song(lines):
        return 0
    count = 0
    for line in lines:
        if not line.text:
            continue
        if line.romaji_spans is None:
            line.romaji_spans = romaji_spans(line.text)
        if not line.romaji:
            line.romaji = to_romaji(line.text)
        if line.romaji_spans or line.romaji:
            count += 1
    return count
