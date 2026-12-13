import ctypes
import unittest
from collections import Counter
from unittest.mock import Mock, call, patch

from keyseq.infrastructure.os_backend.macos.ime_backend import MacImeBackend
from keyseq.infrastructure.os_backend.macos.input_source import InputSourceAPI


class Source:
    def __init__(self, identifier, ascii_capable):
        self.identifier = identifier
        self.ascii_capable = ascii_capable


class FakeInputSourceAPI:
    """Models Copy ownership and deferred main-queue selection."""

    def __init__(self, current, target, status=0, auto_select=True):
        self.current_source, self.target = current, target
        self.status, self.auto_select = status, auto_select
        self.selected, self.sync_selected, self.released = [], [], Counter()
        self.retained = Counter()
        self.pending = []

    def _copy(self, source):
        if source is not None:
            self.retained[source] += 1
        return source

    def current(self): return self._copy(self.current_source)
    def ascii_source(self): return self._copy(self.target)
    def is_ascii_capable(self, source): return source.ascii_capable
    def source_id(self, source): return source.identifier

    def retain(self, source):
        self.retained[source] += 1
        return source

    def select_later(self, source):
        self.retain(source)  # dispatch queue ownership
        self.selected.append(source)
        self.pending.append(source)

    def has_pending(self): return bool(self.pending)

    def run_pending(self):
        while self.pending:
            source = self.pending.pop(0)
            if self.status == 0 and self.auto_select:
                self.current_source = source
            self.release(source)

    def select(self, source):
        self.sync_selected.append(source)
        if self.status == 0:
            self.current_source = source
        return self.status

    def release(self, source):
        if source is not None:
            self.released[source] += 1

    def assert_balanced(self, test):
        test.assertEqual(self.retained, self.released)


class MacImeBackendTests(unittest.TestCase):
    def setUp(self):
        self.original = Source("original", False)
        self.target = Source("ascii", True)
        self.api = FakeInputSourceAPI(self.original, self.target)
        self.backend = MacImeBackend(tis=self.api)

    def test_status_reads_ascii_capability(self):
        self.assertIs(self.backend.get_own_open_status(None), True)
        self.api.current_source = Source("ascii", True)
        self.assertIs(self.backend.get_own_open_status(None), False)
        self.api.assert_balanced(self)

    def test_switch_queues_without_readback_and_restores(self):
        self.assertTrue(self.backend.set_own_open_status(None, False))
        self.assertEqual(self.api.selected, [self.target])
        self.assertEqual(self.api.current_source, self.original)  # request is deferred
        self.api.run_pending()
        self.assertTrue(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target, self.original])
        self.api.run_pending()
        self.assertEqual(self.api.current_source, self.original)
        self.assertIs(self.backend.get_own_open_status(None), True)
        self.api.assert_balanced(self)

    def test_switch_fails_without_record_when_id_unchanged_or_select_fails(self):
        self.api.auto_select = False
        self.assertTrue(self.backend.set_own_open_status(None, False))
        self.api.run_pending()
        self.assertFalse(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target])
        self.backend.finish_own_open_switch()
        self.api.assert_balanced(self)

        api = FakeInputSourceAPI(self.original, self.target, status=1)
        backend = MacImeBackend(tis=api)
        self.assertTrue(backend.set_own_open_status(None, False))
        api.run_pending()
        self.assertFalse(backend.set_own_open_status(None, True))
        backend.finish_own_open_switch()
        api.assert_balanced(self)

    def test_restore_only_if_current_id_is_capture_target(self):
        self.assertTrue(self.backend.set_own_open_status(None, False))
        self.api.run_pending()
        self.api.current_source = Source("user-choice", False)
        self.assertFalse(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target])
        self.assertIn(self.original, self.api.released)
        self.assertIn(self.target, self.api.released)
        self.backend.finish_own_open_switch()
        self.api.assert_balanced(self)

    def test_exceptions_return_none_or_false(self):
        class Broken(FakeInputSourceAPI):
            def current(self): raise RuntimeError("unavailable")
        api = Broken(self.original, self.target)
        backend = MacImeBackend(tis=api)
        self.assertIsNone(backend.get_own_open_status(None))
        self.assertFalse(backend.set_own_open_status(None, False))
        api.assert_balanced(self)

    def test_native_api_load_failure_logs_once(self):
        backend = MacImeBackend()
        with patch("keyseq.infrastructure.os_backend.macos.ime_backend.InputSourceAPI", side_effect=OSError("missing")), \
             patch("keyseq.infrastructure.os_backend.macos.ime_backend._LOG.exception") as log:
            self.assertIsNone(backend.get_own_open_status(None))
            self.assertFalse(backend.set_own_open_status(None, False))
            self.assertEqual(log.call_count, 1)

    def test_start_then_stop_before_queue_runs_preserves_request_order(self):
        self.assertTrue(self.backend.set_own_open_status(None, False))
        self.assertTrue(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target, self.original])
        self.api.run_pending()
        self.assertEqual(self.api.current_source, self.original)
        self.assertIs(self.backend.get_own_open_status(None), True)
        self.api.assert_balanced(self)

    def test_start_after_stop_before_queue_runs_restores_first_original(self):
        self.backend.set_own_open_status(None, False)
        self.backend.set_own_open_status(None, True)
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.assertEqual(self.api.current_source, self.target)
        self.assertTrue(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target, self.original, self.target, self.original])
        self.api.run_pending()
        self.assertEqual(self.api.current_source, self.original)
        self.backend.get_own_open_status(None)
        self.api.assert_balanced(self)

    def test_repeated_start_stop_cycles_return_to_first_source(self):
        for _ in range(3):
            self.assertTrue(self.backend.set_own_open_status(None, False))
            self.api.run_pending()
            self.assertTrue(self.backend.set_own_open_status(None, True))
            self.api.run_pending()
            self.assertEqual(self.api.current_source, self.original)
        self.backend.get_own_open_status(None)
        self.api.assert_balanced(self)

    def test_status_during_pending_uses_last_requested_state(self):
        self.backend.set_own_open_status(None, False)
        self.assertIs(self.backend.get_own_open_status(None), False)
        self.backend.set_own_open_status(None, True)
        self.assertIs(self.backend.get_own_open_status(None), True)
        self.api.run_pending()
        self.api.current_source = self.target
        self.assertIs(self.backend.get_own_open_status(None), False)
        self.api.assert_balanced(self)

    def test_user_change_during_capture_is_not_restored(self):
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        user_source = Source("user-choice", False)
        self.api.current_source = user_source
        self.assertFalse(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target])
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.current_source, user_source)
        self.api.assert_balanced(self)

    def test_read_after_user_change_discards_capture_for_finish(self):
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.api.current_source = Source("user-choice", False)
        self.assertIs(self.backend.get_own_open_status(None), True)
        # A later matching identifier must not resurrect the discarded capture.
        self.api.current_source = self.target
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [])
        self.assertEqual(self.api.current_source, self.target)
        self.api.assert_balanced(self)

        self.api.current_source = self.original
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.api.assert_balanced(self)

    def test_failed_deferred_switch_is_not_restored(self):
        self.api.auto_select = False
        self.assertTrue(self.backend.set_own_open_status(None, False))
        self.api.run_pending()
        self.assertFalse(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target])
        self.backend.finish_own_open_switch()
        self.api.assert_balanced(self)

    def test_finish_restores_active_capture_synchronously_once(self):
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.backend.finish_own_open_switch()
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.assertEqual(self.api.current_source, self.original)
        self.api.assert_balanced(self)

    def test_finish_restores_active_capture_while_request_is_pending(self):
        self.backend.set_own_open_status(None, False)
        self.assertTrue(self.api.has_pending())
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.assertEqual(self.api.current_source, self.original)
        self.api.run_pending()
        self.api.assert_balanced(self)

    def test_finish_completes_pending_last_request_when_capture_ended(self):
        self.backend.set_own_open_status(None, False)
        self.backend.set_own_open_status(None, True)
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.assertEqual(self.api.current_source, self.original)
        self.api.run_pending()
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.api.assert_balanced(self)

    def test_finish_with_no_work_does_nothing(self):
        self.backend.finish_own_open_switch()
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [])
        self.api.assert_balanced(self)

        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.api.assert_balanced(self)

    def test_finish_select_exception_releases_capture_and_second_call_is_noop(self):
        self.backend.set_own_open_status(None, False)
        self.api.run_pending()
        self.api.select = Mock(side_effect=RuntimeError("select failed"))
        self.backend.finish_own_open_switch()
        self.backend.finish_own_open_switch()
        self.api.select.assert_called_once_with(self.original)
        self.api.assert_balanced(self)

    def test_missing_sources_releases_any_copy_already_acquired(self):
        for original, target in ((self.original, None), (None, self.target)):
            with self.subTest(original=original, target=target):
                api = FakeInputSourceAPI(original, target)
                self.assertFalse(MacImeBackend(tis=api).set_own_open_status(None, False))
                api.assert_balanced(self)

    def test_ascii_source_exception_releases_current_copy(self):
        class BrokenTarget(FakeInputSourceAPI):
            def ascii_source(self): raise RuntimeError("no ASCII source")
        api = BrokenTarget(self.original, self.target)
        self.assertFalse(MacImeBackend(tis=api).set_own_open_status(None, False))
        api.assert_balanced(self)

    def test_deferred_request_exception_releases_temporary_references(self):
        class BrokenQueue(FakeInputSourceAPI):
            def select_later(self, source): raise RuntimeError("queue unavailable")
        api = BrokenQueue(self.original, self.target)
        backend = MacImeBackend(tis=api)
        self.assertFalse(backend.set_own_open_status(None, False))
        api.assert_balanced(self)

    def test_three_pending_cycles_use_sync_select_only_at_finish(self):
        for _ in range(3):
            self.assertTrue(self.backend.set_own_open_status(None, False))
            self.assertTrue(self.backend.set_own_open_status(None, True))
        self.assertEqual(self.api.selected, [self.target, self.original] * 3)
        self.assertEqual(self.api.sync_selected, [])
        self.backend.finish_own_open_switch()
        self.assertEqual(self.api.sync_selected, [self.original])
        self.api.run_pending()
        self.assertEqual(self.api.current_source, self.original)
        self.api.assert_balanced(self)


class InputSourceAPITests(unittest.TestCase):
    def test_select_later_retains_selects_then_releases_on_same_queue(self):
        events = []

        class NativeFunction:
            def __init__(self, name):
                self.name = name
                self.argtypes = None
                self.restype = None

        class Library:
            pass

        api = object.__new__(InputSourceAPI)
        api._carbon, api._cf, api._dispatch = Library(), Library(), Library()
        api._carbon.TISSelectInputSource = NativeFunction("select")
        api._cf.CFRelease = NativeFunction("release")
        api._cf.CFRetain = lambda source: events.append(("retain", source)) or source
        api._dispatch.dispatch_group_async_f = lambda *args: events.append(("async", *args))
        api._group, api._main_queue = 11, 22
        native_pointers = {"select": ctypes.c_void_p(101), "release": ctypes.c_void_p(202)}

        def fake_cast(function, pointer_type):
            if pointer_type is not ctypes.c_void_p:
                raise AssertionError("native function addresses must be c_void_p pointers")
            return native_pointers[function.name]

        with patch("keyseq.infrastructure.os_backend.macos.input_source.ctypes.cast", side_effect=fake_cast) as cast:
            api.select_later(33)

        self.assertEqual(len(events), 3)
        self.assertEqual(events[0], ("retain", 33))
        self.assertEqual(events[1][0:4], ("async", 11, 22, 33))
        self.assertEqual(events[1][4].value, 101)
        self.assertEqual(events[2][0:4], ("async", 11, 22, 33))
        self.assertEqual(events[2][4].value, 202)
        self.assertEqual(cast.call_args_list, [
            call(api._carbon.TISSelectInputSource, ctypes.c_void_p),
            call(api._cf.CFRelease, ctypes.c_void_p),
        ])
        self.assertTrue(all(event[1:3] == (11, 22) for event in events[1:]))

        waits = []
        api._dispatch.dispatch_group_wait = lambda group, timeout: waits.append((group, timeout)) or 7
        self.assertTrue(api.has_pending())
        api._dispatch.dispatch_group_wait = lambda group, timeout: waits.append((group, timeout)) or 0
        self.assertFalse(api.has_pending())
        self.assertEqual(waits, [(11, 0), (11, 0)])


if __name__ == "__main__":
    unittest.main()
