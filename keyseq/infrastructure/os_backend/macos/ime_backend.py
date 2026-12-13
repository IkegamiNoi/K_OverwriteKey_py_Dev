from __future__ import annotations

import logging

from .input_source import InputSourceAPI


_LOG = logging.getLogger(__name__)


class MacImeBackend:
    def __init__(self, *, tis=None) -> None:
        self._tis = tis
        self._load_failure_logged = False
        self._capture: tuple[object, bool | None, object] | None = None
        self._requested: tuple[object, bool | None] | None = None

    def _native_api(self):
        if self._tis is None:
            try:
                self._tis = InputSourceAPI()
            except Exception:
                if not self._load_failure_logged:
                    _LOG.exception("Could not load keyboard input source API")
                    self._load_failure_logged = True
                return None
        return self._tis

    def disable_for_text(self): return None
    def restore_after_text(self, reservation, character_count): pass
    def restore_ime_now(self): pass

    def get_own_open_status(self, window) -> bool | None:
        try:
            tis = self._native_api()
            if tis is None: return None
            if self._requested is not None and tis.has_pending():
                return self._requested[1]
            self._release_requested(tis)
            source = tis.current()
            if source is None: return None
            try:
                if self._capture is not None and not self._matches_target(tis, source):
                    self._release_capture(tis)
                return self._open_status(tis, source)
            finally:
                self._release_source(tis, source)
        except Exception:
            _LOG.exception("Could not read keyboard input source")
            return None

    def set_own_open_status(self, window, is_open: bool) -> bool:
        try:
            tis = self._native_api()
            if tis is None: return False
            if is_open:
                return self._restore_capture_source(tis)
            return self._begin_capture(tis)
        except Exception:
            _LOG.exception("Could not switch keyboard input source")
            return False

    def _begin_capture(self, tis) -> bool:
        original = target = None
        try:
            if self._requested is not None and tis.has_pending():
                original = tis.retain(self._requested[0])
                status = self._requested[1]
            else:
                self._release_requested(tis)
                original = tis.current()
                status = None if original is None else self._open_status(tis, original)
            target = tis.ascii_source()
            if original is None or target is None: return False
            self._release_capture(tis)
            self._request(tis, target, False)
            self._capture = (original, status, target)
            original = target = None  # Copy / retain の所有権を _capture へ移す。
            return True
        finally:
            self._release_source(tis, original)
            self._release_source(tis, target)

    def _restore_capture_source(self, tis) -> bool:
        if self._capture is None: return False
        if not tis.has_pending():
            self._release_requested(tis)
            if not self._current_matches_target(tis):
                self._release_capture(tis)
                return False
        original, status, _target = self._capture
        self._request(tis, original, status)
        self._release_capture(tis)
        return True

    def finish_own_open_switch(self) -> None:
        if self._capture is None and self._requested is None: return
        tis = None
        try:
            tis = self._native_api()
            if tis is None: return
            pending = tis.has_pending()
            source = None
            if self._capture is not None:
                if pending or self._current_matches_target(tis):
                    source = self._capture[0]
            elif pending and self._requested is not None:
                source = self._requested[0]
            if source is not None:
                tis.select(source)
        except Exception:
            _LOG.exception("Could not finish keyboard input source switch")
        finally:
            if tis is not None:
                self._release_capture(tis)
                self._release_requested(tis)

    def _request(self, tis, source, status: bool | None) -> None:
        requested = tis.retain(source)
        try:
            tis.select_later(source)
        except Exception:
            self._release_source(tis, requested)
            raise
        self._release_requested(tis)
        self._requested = (requested, status)

    def _open_status(self, tis, source) -> bool | None:
        ascii_capable = tis.is_ascii_capable(source)
        return None if ascii_capable is None else not ascii_capable

    def _matches_target(self, tis, source) -> bool:
        return tis.source_id(source) == tis.source_id(self._capture[2])

    def _current_matches_target(self, tis) -> bool:
        current = tis.current()
        if current is None: return False
        try:
            return self._matches_target(tis, current)
        finally:
            self._release_source(tis, current)

    def _release_source(self, tis, source) -> None:
        if source is None: return
        try:
            tis.release(source)
        except Exception:
            _LOG.exception("Could not release keyboard input source")

    def _release_capture(self, tis) -> None:
        capture, self._capture = self._capture, None
        if capture is not None:
            self._release_source(tis, capture[0])
            self._release_source(tis, capture[2])

    def _release_requested(self, tis) -> None:
        requested, self._requested = self._requested, None
        if requested is not None:
            self._release_source(tis, requested[0])
