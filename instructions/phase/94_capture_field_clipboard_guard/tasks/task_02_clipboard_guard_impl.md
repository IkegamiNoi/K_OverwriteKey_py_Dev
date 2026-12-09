# task_02_clipboard_guard_impl

## 目的

正本 `instructions/common/spec_detail/key_input.md` §7.4「記録中の記録欄のクリップボード」（phase 94）を実装する。
記録の入口 #1・#2・#5・#6 の記録中だけ、記録欄の `ttk.Entry` で `<<Paste>>`・`<<Cut>>`・`<<Copy>>` の
標準の処理（`TEntry` クラスの bind = `ttk::entry::Paste` / `Cut` / `Copy`）を走らせない。
**presentation 限定・domain / application / infrastructure 不変・スキーマ不変。**

## 対象範囲（presentation 限定・新規 1 + 既存 4 + テスト新規 1）

### 新規 `keyseq/presentation/capture_field_clipboard.py`

記録欄の bindtags の先頭に専用の bindtag を出し入れする部品。

- 定数: bindtag 名 `"KeyseqCaptureClipboardGuard"`・対象の仮想イベント `("<<Paste>>", "<<Cut>>", "<<Copy>>")`
- `block_clipboard_events(widget) -> None`:
  - その bindtag に 3 つの仮想イベントを `widget.bind_class(tag, seq, lambda _e: "break")` で設定する（呼ぶたびに設定してよい。Tk のルートが複数作られるテストでもルートごとに効くように、事前の一回だけの設定にしない）
  - `widget.bindtags()` に tag が無ければ**先頭**に入れる（既にあれば何もしない = 開始の重複で重ねない）
- `unblock_clipboard_events(widget) -> None`: bindtags に tag があれば取り除く（無ければ何もしない = 終了の重複で落ちない）
- どちらも `widget` が `None` なら何もしない。`tk.TclError`（破棄済みのウィジェット）は吸収する（ログ不要）
- `key_capture_ime.py` には入れない・依存もしない（IME と記録用のフックの寿命の部品のため。phase 94 の確定事項）

### 既存 4 入口（記録の開始で block・終了で unblock）

開始は記録欄へ `focus_set` する箇所の直前（または直後）、終了は既存の終了の関数の中（`end_key_capture` の近く）。
すべての終了の経路（記録できた・Esc・ボタン・種類 / 対象の切替・排他・閉じる）は既存の終了の関数を通るので、そこに置けば足りる。

1. `keyseq/presentation/controllers/key_capture.py`（#1）: `start()` で `self._entry` を block、`stop()` で unblock。
   `register_widgets` で記録欄が差し替わり得るため、**block したウィジェットを覚えて、そのウィジェットを unblock する**
2. `keyseq/presentation/dialogs/trigger_dialog.py`（#2）: `_start_capture` で `self.key_entry` を block、`_stop_capture` で unblock
3. `keyseq/presentation/dialogs/action_dialog.py`（#5）: `_start_recording` で `self.value_entry` を block、`_stop_recording` で unblock
   （`_stop_recording` は先頭で `key_hold_fields.stop_recording()` を呼び、`_recording` が偽なら早期 return する。unblock は `_recording` を偽にした後の位置でよい）
4. `keyseq/presentation/dialogs/action_key_hold_fields.py`（#6）: `start_recording` で `self.key_entry` を block、`stop_recording` で unblock

### 新規テスト `tests_ui/test_capture_field_clipboard.py`

**本物のクリップボードを読み書きしない**（テストがユーザーのクリップボードを壊すため）。代わりに setUp で Tcl の
`::ttk::entry::Paste` / `Cut` / `Copy` を記録するだけの proc に差し替え（`rename` で退避）、tearDown で戻す。
例: `root.tk.eval("rename ::ttk::entry::Paste ::ttk::entry::__orig_Paste")` → `proc ::ttk::entry::Paste {w} {lappend ::kc_calls Paste}`。
仮想イベントは `entry.event_generate("<<Paste>>")` → `update()` で送る（フォーカスは不要）。

- 部品の単体（`ttk.Entry` 1 つ）:
  - block 前は 3 イベントとも記録用の proc が呼ばれる（差し替えが効いていることの確認）
  - block 中は 3 イベントとも呼ばれない / bindtags の先頭が tag
  - block を 2 回呼んでも tag は 1 つ / unblock 後は 3 イベントとも呼ばれる / unblock を 2 回呼んでも落ちない
  - 破棄済みのウィジェットに block / unblock しても例外にならない / `None` でも例外にならない
- 4 入口（`tests_ui/test_capture_ime_entries.py` の `setUp`（tracker の差し替え・`App()`）と I/O の patch を手本にする）:
  - #1 `app.stop_key_capture.start()` → 記録欄で Paste が呼ばれない → `stop(cancel=True)` 後は呼ばれる。記録できた経路（`on_keypress` で 1 キー）でも戻る
  - #2 `TriggerDialog`: `_start_capture()` → 呼ばれない → 記録できた / `_toggle_capture()`（ボタン）それぞれの後は呼ばれる
  - #5 `ActionDialog`: `_start_recording()` → `value_entry` で呼ばれない → `_on_key_press`（`"a"`）で記録できた後・`_stop_recording()` の後は呼ばれる
  - #6 `ActionDialog.key_hold_fields`（`type_var.set("key_hold")`）: `start_recording()` → `key_entry` で呼ばれない → 記録できた後・`stop_recording()` の後は呼ばれる
  - 記録の結果は変わらない: #5 で `_on_key_press` に `"a"` を渡すと `value_var` が `"a"`（既存の挙動の確認 1 件でよい）

### 設計メモ / 制約

- instance の `widget.bind("<<Paste>>", ...)` + `unbind(seq, funcid)` は使わない（既存の instance の bind と混ざる・Python の版で `unbind` の funcid の扱いが違う）。bindtags の出し入れにする
- 窓の `<KeyPress>` の記録の処理・`"break"` の返し方は変えない
- 関数は 30 行以内・新規ファイルは 300 行以内（`.claude/rules/implementation.md`）

## 読むファイル

- `keyseq/presentation/controllers/key_capture.py`（全体・203 行）
- `keyseq/presentation/dialogs/trigger_dialog.py:85-115`（`_start_capture` / `_stop_capture`）
- `keyseq/presentation/dialogs/action_dialog.py:435-470`（`_start_recording` / `_stop_recording`）
- `keyseq/presentation/dialogs/action_key_hold_fields.py:210-260`（`start_recording` / `stop_recording`）
- `tests_ui/test_capture_ime_entries.py:1-80`（setUp / tearDown の手本）・`:224-260`（ActionDialog / key_hold の駆動の手本）
- 正本 `instructions/common/spec_detail/key_input.md` §7.4 の「記録中の記録欄のクリップボード」の項（`grep -n "記録欄のクリップボード"`）

## 含まない

- `codebase_map.md` の更新・decisions_archive・current.md の完了記載（task_03）
- #3・#4・#7・#8 の入口・記録欄以外の入力欄（正本の対象外）
- 既存のテストの期待値の変更（無い想定。変える必要が出たら止めて報告する）
- テストの実行（Codex は python を起動できない。実測は verifier）

## 確認（verifier が `.venv` で実行・Mac はモジュール指定）

- `python -m compileall -q keyseq tests_ui`
- `python -m unittest tests_ui.test_capture_field_clipboard` pass
- 回帰: `python -m unittest tests_ui.test_capture_ime_entries tests_ui.test_capture_hook_entries` pass・`python -m unittest discover -s tests` pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（ユーザー・本タスクで実施）: 大きなクリップボード（例: 数 MB の文字列をコピー）でアクションの hotkey の記録中に ⌘V を押し、固まらずに `command+v` が記録される / 記録の終了後に記録欄で ⌘V が普通に貼り付けられる。

## 修正（実機目視の指摘・2026-12-09）

### 指摘

ユーザーの実機目視（macOS）で、アクションの hotkey の記録で ⌘C / ⌘V / ⌘X が**記録できなくなった**（⌘A・⌘T は記録できる）。
原因（メインが実測）: 先頭の bindtag で `<<Paste>>` 等に `"break"` を返すと、Tk はそこで後続の bindtag の処理をやめるため、
窓（トップレベル）の `<KeyPress>` の記録の処理まで届かない。既存のテストは仮想イベントを直接送っていたためこの経路を見ていなかった。

実測（`event_generate("<KeyPress>", keysym="v", state=8)`・⌘）: 先頭に break の tag → 窓の `<KeyPress>` に `v` が届かない /
**クラスの tag（`TEntry`）を、3 つの仮想イベントを除いた写しの tag に差し替える → 窓に `v` が届き、`ttk::entry::Paste` は呼ばれない**。

### 方式の変更（`keyseq/presentation/capture_field_clipboard.py`）

- 先頭へ tag を足して `"break"` する方式をやめる
- `block_clipboard_events(widget)`: ウィジェットのクラス名 `cls = widget.winfo_class()`（例 `TEntry`）から写しの tag 名
  `f"KeyseqCaptureClipboardGuard{cls}"` を作る。Tcl で `bind <cls>` の全シーケンスのうち `<<Paste>>`・`<<Cut>>`・`<<Copy>>` 以外を
  写しの tag へ同じスクリプトで設定し（呼ぶたびに設定してよい・ルートごとに効く）、bindtags の `cls` を写しの tag に**同じ位置で置き換える**。
  既に写しの tag が入っていれば何もしない（重ねない）
  - 例: `widget.tk.eval(f'foreach s [bind {cls}] {{ if {{$s ni {{<<Paste>> <<Cut>> <<Copy>>}}}} {{ bind {tag} $s [bind {cls} $s] }} }}')`
- `unblock_clipboard_events(widget)`: bindtags の写しの tag を元のクラス名へ同じ位置で戻す（無ければ何もしない）
- `None`・破棄済み（`tk.TclError`）の扱いは今どおり
- 4 入口の呼び出し側は変えない

### テストの追加・変更（`tests_ui/test_capture_field_clipboard.py`）

- 部品の単体の「block 中は bindtags の先頭が tag」を「クラスの tag が写しの tag に置き換わり、元の位置にある / unblock で元の bindtags に戻る」へ変える
- **追加（今回の退行の防止）**: 物理キーの経路。記録欄にフォーカスを置き（`tests_ui.escape_delivery.acquire_focus` 等）、
  `entry.event_generate("<KeyPress>", keysym="v", state=<コマンドの修飾>, when="now")`（macOS は `state=8`〔Mod1 = ⌘〕・Windows は `state=4`〔Control〕・`sys.platform` で選ぶ）を送る:
  - 部品の単体: トップレベルに付けた `<KeyPress>` の記録用ハンドラに `v` が届く / 記録用の Paste の proc は呼ばれない（`c`→Copy・`x`→Cut も同様）
  - #5 `ActionDialog`: `_start_recording()` 後に `value_entry` へ ⌘V（Windows は Ctrl+V）を送ると記録が終わり、`value_var` が `v` を含む値になる / Paste の proc は呼ばれない
  - 送った物理キーが仮想イベントへ変換されること（`event_info("<<Paste>>")` にその修飾の組が含まれること）を前提として確認するか、含まれない環境では skip する
