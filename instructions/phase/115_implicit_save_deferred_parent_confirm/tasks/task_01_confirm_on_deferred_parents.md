# task_01_confirm_on_deferred_parents

## 目的

保存確認（`confirm_save_if_dirty`）から走った保存のあと、依存確認で「保存しない」にして保存を見送った親（未解消の見送り）が残っていれば、操作へ進む前に「続ける / やめる」を確かめる（暫定 80 §3〜§5・§7）。
見送った親は未解消として持ち越し、親が未保存でなくなる・画面のデータから消える・画面のデータ全体を置き換えるまで残す（§3-1）。

**presentation 限定（`keymap_set_io.py` と locales）。domain / application・保存の形・依存確認の 4 択・`save_keymap_set` / `save_as` / `save_keymap_set_to` の戻り値（bool）は変えない。**

## 対象範囲（presentation・`keymap_set_io.py` と locales とテストのみ）

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

1. **未解消の見送り**: `KeymapSetIo.__init__` で `(種類, キー)` の集合（挿入順を保つ。`dict` か `list` で）を空で持つ（§4）。
2. **見送りの記録**: `save_keymap_set_to` が成功で戻る直前（今の `return True` の前）に、`deferred_index` が真なら `deferred_parents` の `(kind, key)` を未解消へ加える（既にあれば順を変えない）。
   あわせて、その保存で最後にフラッシュへ出した内容（`completion_message`。履歴の記録に失敗したときはその `reason` と `auto_clear=False`）を、「やめる」のときに出し直せるよう覚えておく（§3-4）。
3. **解けたものを除く**: 未解消から次を除く関数を設ける（§3-1）。
   - キーマップ `(CHILD_KEYMAP, id)`: `self._app.data["keymaps"]` に `id` のキーマップが無い、または `ConfigService.INTERNAL_KEYMAP_DIRTY` が偽。
   - トリガーセット `(CHILD_TRIGGER_SET, key)`: `trigger_set_members(self._app.data, key)` が空、または先頭のメンバーの `INTERNAL_TRIGGER_SET_DIRTY`（`keyseq.domain.keymap_triggers`）が偽。
4. **データ全体の置き換えで空にする**（§3-1）: `_start_new_data`（新規・起動時の空）・`apply_loaded_data_to_ui`（読み込み・インポート・起動時に読む構成セットの変更・履歴から開く・起動時の読み込み）・`restore_default`（`replace_runtime_data` の直後）で未解消を空にする。
5. **`confirm_save_if_dirty`**: 保存（`save_keymap_set` / `save_as`）が真のとき、未解消から解けたものを除き、残りがあれば確認を出す（§3-2）。
   - 確認は `choice_dialog.ask_choice(self._app, title=…, message=…, choices=[("continue", 続ける), ("abort", やめる)], default="abort", cancel="abort")`（§3-3・§4）。
   - 「やめる」: 覚えておいたフラッシュを出し直し（§3-4）、偽を返す。「続ける」: 真を返す。
   - 保存が偽のとき、残りが無いとき、最初の未保存確認で「いいえ」「キャンセル」のときは今のまま（§3-6）。`parent` 引数は今どおり最初の `askyesnocancel` だけに使う。
6. **確認の本文の名前**（§4・§5）: 未解消の順に 1 行 1 件、「名前（保存先）」。
   - 名前: キーマップ = `label`（空なら id）。トリガーセット = `tr("config_io.child_save.name.trigger_set", name=<キー〔代表キーマップの id〕のキーマップの label、空なら id>)`（`keymap_set_child_save_collection.py:448-460` と同じ決まり）。
   - 保存先: キーマップ = `ConfigService.INTERNAL_KEYMAP_SOURCE_PATH`、トリガーセット = 先頭メンバーの `ConfigService.INTERNAL_TRIGGER_SET_SOURCE_PATH`。`self._app.config_service.to_config_relative_or_absolute(path, self._app.config_root)` で表す。**空なら名前だけ**にする。

### `keyseq/shared/i18n/locales/{ja,en,de}.json`

- 新しいキーを 3 つ足す（キー名は `config_io.keymap_set.` の下に置く。例: `deferred_parent_confirm_prompt`・`deferred_parent_continue`・`deferred_parent_abort`）。
- ja の本文は暫定 80 §5 のとおり（`{action}` に操作名・`{parents}` に名前の一覧）。ボタンは「続ける」「やめる」。en / de は同じ趣旨で訳す。タイトルは既存の `config_io.keymap_set.unsaved_title` を使う。
- 文言の決まりは `instructions/common/rules_detail/pitfalls/ui_text.md` に従う。

### テスト（新規 `tests_ui/test_keymap_set_deferred_parent_confirm.py`・必要なら `tests/test_per_keymap_bulk_save.py` に 1〜2 件）

`tests_ui/test_config_io_characterization_keymap_set_startup.py:146-160`・`360-384` と同じ形（App を 1 つ共有し、保存の下流は差し替え）。`choice_dialog.ask_choice` は差し替える。各テストの前後で未解消を空にする（App を共有するため・§7）。

- 保存の中で見送りが出た（差し替えた `save_keymap_set` が未解消を加えて真を返す）→ 確認が 1 回出る。「やめる」→ 偽・フラッシュが出し直される・未解消が残る。「続ける」→ 真。
- **持ち越し**: 未解消が残り、その親がまだ未保存のとき、次の保存確認（見送りを加えない保存）でも確認が出る。
- 解ける場合: 親の未保存の印が偽になった・親が `data` から消えた・`apply_loaded_data_to_ui`・`_start_new_data`・`restore_default` の後は確認が出ない（`restore_default` は呼び出しの前後を差し替えて、未解消が空になることだけ確かめてよい）。
- 確認が出ない場合: 未保存確認で「いいえ」・「キャンセル」・保存が偽・未解消なし。
- 本文: キーマップとトリガーセットが「名前（保存先）」で並ぶ。同じ label のキーマップ 2 つが 2 行になる。保存先が空なら名前だけ。
- `save_keymap_set_to` の単位（`tests/test_per_keymap_bulk_save.py` の `_make_keymap_set_io` の形・`:266` `test_keymap_skip_keeps_old_trigger_set_path_and_dirty_mark` 付近が手本）: 見送りがあった保存で未解消に `(種類, キー)` が入り、戻り値は `True` のまま。見送りの無い保存では入らない。

### 設計メモ / 制約

- 戻り値の型を変えない（`orphan_sweep_io.py:87-89`・`reference_cleanup_io.py:24`・`tests/test_per_keymap_bulk_save.py:932` が bool として使う）。
- `has_unsaved_changes()` で判定しない（子の「保存しない」まで拾う）。
- `messagebox.askyesno` を使わない（Windows で Esc・×が効かない）。
- 未解消はメモリ上だけ（再起動をまたがない）。
- 関数はおおむね 30 行以内。名前の組み立て・解けたものを除く処理は小さな私的メソッドに分ける。

## 読むファイル

1. `instructions/history/80_implicit_save_deferred_parent_confirm.md` §3〜§5・§7（主入力）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象・全体）
3. `keyseq/presentation/controllers/config_io/choice_dialog.py:13-30`（`ask_choice` の引数）
4. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:448-466`（名前の決まり）
5. `keyseq/presentation/controllers/dirty_state.py:1-60`・`88-110`（未保存の印）
6. `keyseq/shared/i18n/locales/ja.json` の `config_io.keymap_set.` の並び（`grep -n "config_io.keymap_set\." `）
7. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`
8. `tests_ui/test_config_io_characterization_keymap_set_startup.py:1-40`・`140-160`・`340-384`（テストの手本）
9. `tests/test_per_keymap_bulk_save.py` の `_make_keymap_set_io` と `:266-300`（`save_keymap_set_to` の単位の手本）

## 含まない

- 正本 `spec_detail/` の改訂・暫定 80 の凍結・判断の記録・全体テスト・完了判定のレビュー（task_02）
- 未使用ファイルの整理・参照元の掃除の前の保存（暫定 80 §3-9）・子の「保存しない」の確認（§3-7）
- `"Import"` の操作名・`data_schema.md:244` の食い違い（§8）
- `keymap_set_io.py` 以外の本体ファイルの変更（`startup_io.py`・`keymap_set_history_io.py`・`trigger_set_file_io.py`・`app.py` は読むだけ）

## 確認

- verifier（`.venv`）: `../../../.venv/bin/python -m compileall -q keyseq`（Windows は `..\..\..\.venv\Scripts\python.exe`）
- verifier: 新規 `tests_ui.test_keymap_set_deferred_parent_confirm`・`tests_ui.test_config_io_characterization_keymap_set_startup`・`tests.test_app_on_close`・`tests.test_per_keymap_bulk_save` が pass
- verifier: `tests` 全体が pass（i18n のキーの揃いのテストを含む）
- 上の「テスト」の各場合がテストに 1 件以上ある

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（既定・Enter・×・Esc が「やめる」）は task_02 でユーザーへ依頼する。
