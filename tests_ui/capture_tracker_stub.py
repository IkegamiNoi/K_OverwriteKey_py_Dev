from keyseq.presentation import key_capture_ime


def use_stub_capture_tracker() -> None:
    """Mac の入力ソース切替は非同期で、テスト終了時に英字のまま残りうるため切り替えない。"""
    key_capture_ime._default_tracker = key_capture_ime.KeyCaptureImeTracker(
        get_open=lambda _window: False,
        set_open=lambda _window, _is_open: True,
    )
