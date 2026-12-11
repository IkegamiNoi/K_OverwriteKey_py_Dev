"""文言を切り替えても要求サイズが変わらない説明欄。"""

from tkinter import font as tkfont, ttk
from typing import Sequence


class FixedHint(ttk.Label):
    """取りうる文言の最大サイズを確保した、折り返しつきの説明欄。"""

    def __init__(self, parent, *, texts: Sequence[str], wrap_chars: int = 60) -> None:
        super().__init__(parent, width=wrap_chars, justify="left", anchor="nw")
        font_spec = self.cget("font") or ttk.Style(self).lookup(
            self.cget("style") or "TLabel", "font"
        )
        font = tkfont.Font(root=self, font=font_spec or "TkDefaultFont")
        self.configure(wraplength=font.measure("0") * wrap_chars)
        self._max_height = 0
        for text in texts:
            self.show(text)
        self.show(texts[0])

    def show(self, text: str) -> None:
        """下側の余白で最大の高さを保ち、未登録の長文では高さを広げる。"""
        # ここで update_idletasks を呼ばない（余白を足す前の大きさで窓が一度縮んで見える）。
        self.configure(text=text, padding=0)
        height = self.winfo_reqheight()
        self._max_height = max(self._max_height, height)
        self.configure(padding=(0, 0, 0, self._max_height - height))
