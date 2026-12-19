# idea_98_partial_dialog_on_suspend_failure.md

## 概要

**窓（`tk.Toplevel`）を作ってから一時停止するダイアログで、一時停止の停止処理が例外になると、途中まで作った窓が残る**のを防ぐ。残った窓を閉じると、まだ作っていない欄を触って例外になり（例: `ActionDialog.destroy` → `_stop_recording` → `key_hold_fields`）、App の終了の破棄も中断し得る。

## 起票経緯（2026-12-19）

phase 113（[phase.md](../phase/113_suspend_rollback_on_stop_failure/phase.md)）の完了判定の Codex 敵対的レビュー high・deep-reviewer L1。phase 113 より前からある動き（phase 113 では一時停止の数は戻るようになった）。直すと 10 種以上のダイアログに及ぶため、ユーザー判断で分離。

## 現状

* 窓を作った後に `suspend_hook_for_dialog(self)` を呼ぶ: `keyseq/presentation/dialogs/` の 10 種（`action_dialog.py:57` ほか）・`controllers/config_io/io_dialogs.py:50-53`・`choice_dialog.py:68`・`help/version_dialog.py:16`
* 例外でコンストラクタを抜けると窓は破棄されず、呼び出し元にも返らない。`action_dialog.py:544-547` の `destroy` は `_stop_recording`（479 行）で `key_hold_fields` を参照し `AttributeError`。`orphan_sweep_dialog.py:70-72` の `destroy` も未作成の `listbox` を参照する

## 提案（方向性・要設計）

* 一時停止に失敗したら作った窓を破棄してから例外を上へ送る（各ダイアログ、または共通の入口）
* `destroy` を途中まで初期化された窓でも通るようにする（未作成の属性を見ない）
* 窓を作る前に一時停止する形へ寄せる（窓の破棄での解除の登録と両立させる要設計）

## 想定スコープ

* 含む: 上の呼び出し元の失敗時の後片付け / 影響レイヤ = presentation
* 含まない: 一時停止の数の巻き戻し（phase 113 で済み）
* 仕様変更: `key_input.md` §7.2（phase 113 の新項）の呼び出し元の列挙に足す見込み
