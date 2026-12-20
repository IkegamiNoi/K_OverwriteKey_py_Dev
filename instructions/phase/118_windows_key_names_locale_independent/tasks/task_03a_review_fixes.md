# task_03a: 完了判定レビューの指摘の修正（Print Screen・走査コード 0・表を 1 回だけ作る）

- 起票元: phase 118 task_03 の完了判定レビュー（deep-reviewer 指摘 1・2・4 / Codex 敵対的レビュー medium 2 件）。ユーザー判断 2026-12-21「推奨どおり直す」。
- 実装エージェント: `codex-implementer`（`windows/keyboard_backend.py` と 2 テストファイルに閉じる）

## 対象範囲

`keyseq/infrastructure/os_backend/windows/keyboard_backend.py`

1. **Print Screen**: 物理キーは走査コード `0x37`・拡張ビット 1 で届く（実測: `get_event_names(0x37, 0x2C, 1)` = `['Prnt Scrn', 'print screen']`）。`MapVirtualKeyExW` は `0x54` を返す（Alt との同時押しの走査コード）。VK `0x2C` は **`0x37`（拡張 1）と `MapVirtualKeyExW` の結果の両方**で項を作る（表の行に追加の走査コードを持たせる等、最小の形で）。`0x37` の非拡張はテンキーの `*` で、拡張ビットで名前が分かれる。
2. **走査コード 0 の項を作らない**: `MapVirtualKeyExW` が 0 を返す行（JIS の Caps Lock 等）は `(scan, 名前)` の項を作らない（keyboard は走査コード 0 のイベントを `-vk` で渡すため引かれない）。`(-vk, None)` の項は従来どおり全行に作る。
3. **表は 1 回だけ作る**: 最初の `register_global_hook` でフックの登録前に作り、`WindowsKeyboardBackend` のインスタンスに保持して以後の登録で使い回す（keyboard の `get_event_names` は共有のバッファとキー状態〔`_winkeyboard.py:348-350`〕を使い、受信スレッドと重なると名前が混ざり得るため）。作るのに失敗した場合も空の表を保持し、ログは 1 回。

## テスト（`tests/test_windows_hook_key_names.py`）

- Print Screen: 走査コード `0x37` で配列の言語の名前（例 `impr.ecran`）のイベントが `print screen` になる・`0x37` の `*`（テンキー）は置き換わらない。
- 走査コード 0 の行は `(0, 名前)` の項を作らず、`(-vk, None)` は作る。
- 表は 2 回目の登録で作り直さない（`get_event_names` の呼び出し回数）・失敗時のログは 1 回。
- 偽の `get_event_names` が拡張ビットを見る形にし、同じ走査コードで左右が分かれる Ctrl（`0x1D` 非拡張 = `ctrl`・拡張 = `right ctrl`）を確かめる（deep-reviewer 指摘 4）。
- フックの経路で、テンキー・レイアウトの `scan_code` の解決が置き換えた名前より先に使われることを、既存の解決の関数を通して 1 件確かめる（受け入れ条件 2。難しければ報告）。

## 対象外

- 走査コード 0 の合成入力で JIS でも名前が変わり得る件（受容・正本に書く。task_03 で扱う）
- 契約 `contracts.py` への注記（保留）・フランス語のテスト（保留）
- 記録側（task_02）・macOS
