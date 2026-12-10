"""簡易表示のキーマップ一覧の保存値と高さ（tkinter 非依存）。"""

COMPACT_KEYMAP_VIEW_KEY = "compact_keymap_view"


def parse_compact_keymap_view(raw: object) -> int | None:
    if not isinstance(raw, dict):
        return None
    height = raw.get("height")
    if isinstance(height, bool) or not isinstance(height, int) or height < 1:
        return None
    return height


def fit_keymap_list_height(desired: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(desired, maximum))
