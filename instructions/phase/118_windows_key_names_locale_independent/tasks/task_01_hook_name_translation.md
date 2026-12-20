# task_01_hook_name_translation

## 目的

Windows のフックが付ける特殊キー・修飾キーの名前を、入力配列の言語に依らず今の JIS / US の名前に揃える（暫定 83 §3）。

## 対象範囲（Windows の backend + テスト）

### `keyseq/infrastructure/os_backend/windows/`（`keyboard_backend.py` または隣の新規ファイル）

- 暫定 83 §3.1 の表を置く。各行 = VK・拡張ビット（実際のイベントのもの: 右 Ctrl 0xA3・右 Alt 0xA5・0x21〜0x28・0x2C・0x2D・0x2E・0x5B・0x5C・0x5D = 1、0xA0・0xA1・0xA2・0x14・0x91 = 0）・揃えた名前。
- **逆引きの表を作る関数**: 各行について 走査コード = `MapVirtualKeyExW(vk, MAPVK_VK_TO_VSC_EX)` の下位 8 ビット、keyboard の名前 = `keyboard._winkeyboard.get_event_names(走査コード, vk, 拡張ビット, ())` の先頭を `keyboard._canonical_names.normalize_name`、で **(走査コード, 名前) → 揃えた名前** を作る。2 行が同じ組になったらその組を入れない。名前が取れない行は入れない。例外のときは空の表にしてログに 1 回残す。名前の付け方（`get_event_names` / `MapVirtualKeyExW`）はテストで差し替えられるようにする。
- **`register_global_hook`**: 逆引きの表を**作り終えてから** `keyboard.hook` を呼ぶ。アプリの callback へは、下の置き換えを済ませたイベントを渡す。
  - 走査コード 541 は置き換えない。
  - (event.scan_code, event.name) が表にあれば、`name` だけを表の名前にした**複製**を渡す（`event_type`・`scan_code`・`is_keypad`・`time`・`device`・`modifiers` 等は元のまま。元のイベントは変えない）。
  - `scan_code` が負（`-vk`）のときは VK = `-scan_code` が表の VK なら表の名前の複製。
  - 表に無ければ元のイベントをそのまま渡す。
  - アプリの callback の戻り値（抑止の判定）をそのまま keyboard へ返す。
  - `unregister_hook` が今までどおり外せること（`keyboard.hook` の戻り値の扱い）。
- フックのスレッドでの処理は表の参照だけにする。

## 対象外

- `tk_key_translator`・`contracts.py`・`presentation/`・application 層・macOS・送信（task_02 以降・暫定 83 §5）。
- 表に無いキー・テンキー・Num Lock・Pause・IME のキーの名前。

## テスト（追加・新規 `tests/test_windows_hook_key_names.py`）

- 名前の付け方を差し替え、ドイツ語・フランス語の名前（例 `strg` / `strg-rechts` / `umschalt` / `nach-links` / `einfg` / `rollen-feststell`・暫定 83 §1 の表）を返したとき、callback に渡る名前が §3.1 の表の名前になる（左右の Ctrl・左右の Shift・右 Alt・矢印・Insert・Scroll Lock）。
- JIS / US の名前（今と同じ）なら名前が変わらない。
- 走査コード 541 の `alt gr`・表に無いキー・負の走査コードが表に無い VK のときは元のまま。負の走査コードが表の VK なら表の名前。
- 同じ組になる 2 行は表に入らない。名前の付け方が例外を出すと空の表で、元の名前のまま。
- 逆引きの表が `keyboard.hook` を呼ぶ前にできている（呼び出しの順序）。
- 元のイベントの `name` が変わらない。

## 完了条件

- 上のテストを含む Windows の tests が既知の失敗以外通る（verifier）。
- `reviewer` のレビュー。
