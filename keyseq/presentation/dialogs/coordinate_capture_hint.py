"""画面の座標を取得するボタンの下に置く説明欄（ActionDialog の各欄で共用）。"""

import tkinter as tk

from keyseq.presentation.fixed_hint import FixedHint
from keyseq.shared.i18n import tr


def coordinate_capture_hint(parent: tk.Misc) -> FixedHint:
    """取得の前・最中・後のどの文言でも大きさが変わらない説明欄を作る。"""
    return FixedHint(parent, texts=[
        tr("action_dialog.coordinates.capture_hint"),
        tr("action_dialog.mouse.capture_in_progress"),
        # 桁数の多い座標で測る。
        tr("action_dialog.mouse.capture_completed", x=-99999, y=-99999),
    ])
