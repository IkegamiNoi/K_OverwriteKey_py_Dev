"""記録中の入力欄で標準のクリップボード処理を止める。"""

import tkinter as tk


CAPTURE_CLIPBOARD_TAG = "KeyseqCaptureClipboardGuard"
CLIPBOARD_EVENTS = ("<<Paste>>", "<<Cut>>", "<<Copy>>")


def _guard_tag(class_name: str) -> str:
    return f"{CAPTURE_CLIPBOARD_TAG}{class_name}"


def block_clipboard_events(widget: tk.Misc | None) -> None:
    if widget is None:
        return
    try:
        class_name = widget.winfo_class()
        tag = _guard_tag(class_name)
        tags = widget.bindtags()
        if tag in tags:
            return
        script = (
            f"foreach s [bind {class_name}] {{ "
            f"if {{$s ni {{{' '.join(CLIPBOARD_EVENTS)}}}}} {{ "
            f"bind {tag} $s [bind {class_name} $s] }} }}"
        )
        widget.tk.eval(script)
        widget.bindtags(tuple(tag if item == class_name else item for item in tags))
    except tk.TclError:
        pass


def unblock_clipboard_events(widget: tk.Misc | None) -> None:
    if widget is None:
        return
    try:
        class_name = widget.winfo_class()
        tag = _guard_tag(class_name)
        tags = widget.bindtags()
        if tag in tags:
            widget.bindtags(tuple(class_name if item == tag else item for item in tags))
    except tk.TclError:
        pass
