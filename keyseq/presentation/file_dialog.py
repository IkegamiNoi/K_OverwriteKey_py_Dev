"""File dialog entry points with open-count tracking."""

from tkinter import filedialog as _filedialog

from keyseq.presentation import modal


def _show(name: str, **options):
    modal.enter_file_dialog()
    try:
        return getattr(_filedialog, name)(**options)
    finally:
        modal.leave_file_dialog()


def askopenfilename(**options):
    return _show("askopenfilename", **options)


def asksaveasfilename(**options):
    return _show("asksaveasfilename", **options)


def askdirectory(**options):
    return _show("askdirectory", **options)
