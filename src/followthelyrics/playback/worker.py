import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import QThread
from PyQt6.QtCore import pyqtSignal

from followthelyrics import i18n
from followthelyrics.lyrics import cache
from followthelyrics.lyrics import local
from followthelyrics.lyrics import providers
from followthelyrics.playback import sites

logger = logging.getLogger(__name__)

RADIO_APP = "cyberpunk-radio"


class MediaWorker(QThread):
    track = pyqtSignal(object)
    lyrics = pyqtSignal(object, object)
    translated = pyqtSignal(object)
    cover = pyqtSignal(object, object)
    sources = pyqtSignal(object)
    browsers = pyqtSignal(object)
    upgrading = pyqtSignal(object, bool)
    COVER_READS = (0.8, 3.5)
    MAX_DURATION = 20 * 60
    READ_GRACE = 1.0
    RETRY_DELAYS = (10, 30, 60, 120, 300)
    UPGRADE_TRIES = 2
    UPGRADE_WAIT = 12.0

    def __init__(
        self,
        media,
        titles,
        blocked=(),
        sites_off=(),
        sites_other=False,
        upgrade=False,
        translate=True,
        translate_lang="auto",
    ):
        super().__init__()
        self.upgrade = bool(upgrade)
        self.lyrics_source = "auto"
        self.translate = bool(translate)
        self.translate_lang = translate_lang
        self._reload = False
        self._asked: set = set()
        self._upgrade_lock = threading.Lock()
        self._upgrades = ThreadPoolExecutor(max_workers=1)
        self._playing_key = None
        self.media = media
        self.radio = None
        self.guard = sites.SiteGuard(sites_off, sites_other, titles)
        self._stop = False
        self._cache = {}
        self._retry = {}
        self._pending = set()
        self.blocked = set(blocked)

    def run(self):
        if self.media is None:
            return
        try:
            session = self.media.open()
        except Exception:
            logger.warning("run failed", exc_info=True)
            return
        try:
            self._poll(session)
        finally:
            session.close()

    def _poll(self, session):
        pool = ThreadPoolExecutor(max_workers=2)
        last_key = None
        last_sources = None
        last_seen = None
        changed_at, cover_step, last_cover = 0.0, 0, None
        last_np = None
        while not self._stop:
            blocked = frozenset(self.blocked)
            try:
                np = session.now_playing(blocked, self.guard)
                if np is not None and np.read_at is None:
                    np.read_at = time.monotonic()
                last_np = np
            except Exception:
                logger.debug("run failed", exc_info=True)
                np = self._still_fresh(last_np)
            np = self._with_radio(np)
            self.track.emit(np)
            seen = dict(self.guard.seen)
            if seen != last_seen:
                last_seen = seen
                self.browsers.emit(seen)
            src = session.sources()
            if src != last_sources:
                last_sources = src
                self.sources.emit(src)
            now = time.monotonic()
            if np and (np.key != last_key or self._reload):
                self._reload = False
                last_key = np.key
                self._playing_key = np.key
                changed_at, cover_step = now, 0
                if np.key in self._cache:
                    self.lyrics.emit(np.key, self._cache[np.key])
                    self.translated.emit(np.key)
                elif np.key not in self._pending:
                    self._pending.add(np.key)
                    pool.submit(self._fetch, np)
            elif (
                np
                and np.key in self._retry
                and np.key not in self._pending
                and now >= self._retry[np.key][0]
            ):
                self._pending.add(np.key)
                pool.submit(self._fetch, np)
            if (
                np
                and np.key == last_key
                and np.app != RADIO_APP
                and cover_step < len(self.COVER_READS)
                and now - changed_at >= self.COVER_READS[cover_step]
            ):
                cover_step += 1
                try:
                    data = session.cover(blocked, self.guard)
                except Exception:
                    logger.debug("run failed", exc_info=True)
                    data = None
                if data and data != last_cover:
                    last_cover = data
                    self.cover.emit(np.key, data)
            time.sleep(0.4)
        pool.shutdown(wait=False)

    def _with_radio(self, np):
        if self.radio is None or (np is not None and np.playing):
            return np
        try:
            radio = self.radio()
        except Exception:
            logger.debug("radio failed", exc_info=True)
            return np
        return radio if radio is not None else np

    def _still_fresh(self, np):
        if np is None or np.read_at is None:
            return None
        if time.monotonic() - np.read_at > self.READ_GRACE:
            return None
        return np

    def _fetch(self, np):
        try:
            self._fetch_inner(np)
        finally:
            self._pending.discard(np.key)

    def _fetch_inner(self, np):
        if np.duration and np.duration > self.MAX_DURATION:
            self._cache[np.key] = None
            self.lyrics.emit(np.key, None)
            return
        mine = self._local(np)
        if mine:
            self._retry.pop(np.key, None)
            self._cache[np.key] = mine
            self.lyrics.emit(np.key, mine)
            self._asked.add(np.key)
            self._translate(mine)
            self.translated.emit(np.key)
            return
        found, lines = cache.cache_load(np.title, np.artist, np.duration)
        if found:
            self._cache[np.key] = lines
            self.lyrics.emit(np.key, lines)
            target = self._target_lang()
            cached_lang = cache.cache_translation_lang(np.title, np.artist)
            needs_translate = self.translate and (
                not any(line.translation for line in lines or [])
                or cached_lang != target
            )
            if lines and np.key not in self._asked and needs_translate:
                if cached_lang != target:
                    for line in lines:
                        line.translation = ""
                self._asked.add(np.key)
                if self._translate(lines):
                    cache.cache_save(
                        np.title,
                        np.artist,
                        np.duration,
                        lines,
                        final=cache.cache_is_final(np.title, np.artist),
                        tr_lang=target,
                    )
            self.translated.emit(np.key)
            if not cache.cache_is_final(np.title, np.artist):
                self._queue_upgrade(np, lines)
            return
        try:
            lines, reliable = providers.fetch_lyrics_ex(
                np.title,
                np.artist,
                np.album,
                np.duration,
                self.lyrics_source,
            )
        except Exception:
            logger.warning("_fetch_inner failed", exc_info=True)
            lines, reliable = None, False
        if not reliable:
            n = self._retry.get(np.key, (0, 0))[1]
            if n < len(self.RETRY_DELAYS):
                self._retry[np.key] = (
                    time.monotonic() + self.RETRY_DELAYS[n],
                    n + 1,
                )
            else:
                self._retry.pop(np.key, None)
            self.lyrics.emit(np.key, None)
            return
        self._retry.pop(np.key, None)
        self._cache[np.key] = lines
        self.lyrics.emit(np.key, lines)
        translated_ok = True
        if lines:
            self._asked.add(np.key)
            translated_ok = self._translate(lines)
            self.translated.emit(np.key)
        if translated_ok:
            cache.cache_save(
                np.title,
                np.artist,
                np.duration,
                lines,
                final=providers.has_words(lines),
                tr_lang=(
                    self._target_lang() if (self.translate and lines) else ""
                ),
            )
        self._queue_upgrade(np, lines)

    def _local(self, np):
        path = getattr(np, "path", "")
        paths, dirs = ([path] if path else []), []
        finder = getattr(self.media, "player_files", None)
        if not paths and finder is not None:
            try:
                paths, dirs = finder(np.app)
            except Exception:
                logger.debug("_local failed", exc_info=True)
        try:
            lines = local.find(np.title, np.artist, paths, dirs)
        except Exception:
            logger.warning("_local failed", exc_info=True)
            return None
        if not lines:
            return None
        logger.info("local lyrics for %s", np.title)
        return providers.tidy(lines, np.title, np.artist)

    def _queue_upgrade(self, np, lines):
        if not self.upgrade or providers.has_words(lines):
            return
        self.upgrading.emit(np.key, True)
        self._upgrades.submit(self._upgrade_then_report, np, lines)

    def _upgrade_then_report(self, np, lines):
        try:
            self._upgrade(np, lines)
        finally:
            self.upgrading.emit(np.key, False)

    def _upgrade(self, np, lines):
        if not self.upgrade or providers.has_words(lines):
            return
        if np.key != self._playing_key:
            return
        better, settled = None, False
        with self._upgrade_lock:
            for attempt in range(self.UPGRADE_TRIES):
                if self._stop or not self.upgrade:
                    return
                if np.key != self._playing_key:
                    return
                try:
                    better, settled = providers.fetch_liriqo(
                        np.title,
                        np.artist,
                        np.duration,
                        want_words=bool(lines),
                    )
                except Exception:
                    logger.warning("_upgrade failed", exc_info=True)
                    better, settled = None, False
                if settled:
                    break
                if attempt + 1 < self.UPGRADE_TRIES:
                    self._sleep(self.UPGRADE_WAIT)
        if not settled:
            return
        if not better:
            cache.cache_save(
                np.title, np.artist, np.duration, lines, final=True
            )
            return
        self._cache[np.key] = better
        self.lyrics.emit(np.key, better)
        translated_ok = self._translate(better)
        self.translated.emit(np.key)
        cache.cache_save(
            np.title,
            np.artist,
            np.duration,
            better,
            final=True,
            tr_lang=(
                self._target_lang()
                if (self.translate and translated_ok)
                else ""
            ),
        )

    def _sleep(self, seconds):
        until = time.monotonic() + seconds
        while not self._stop and time.monotonic() < until:
            time.sleep(0.2)

    def _target_lang(self) -> str:
        if self.translate_lang and self.translate_lang != "auto":
            return self.translate_lang
        return i18n.translate_target()

    def _translate(self, lines) -> bool:
        if not self.translate or not lines:
            return True
        try:
            return (
                providers.translate_lines(lines, self._target_lang())
                is not None
            )
        except Exception:
            logger.warning("_translate failed", exc_info=True)
            return False

    def retranslate(self):
        self._cache.clear()
        self._asked.clear()
        self._reload = True

    def stop(self):
        self._stop = True
        self._upgrades.shutdown(wait=False, cancel_futures=True)
        self.wait(2000)


class BeatBridge(QThread):
    beat = pyqtSignal(float)
