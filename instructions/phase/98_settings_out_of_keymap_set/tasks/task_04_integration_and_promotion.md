# task_04_integration_and_promotion

## 目的

phase 98 の統合の確認（deep-reviewer + codex-reviewer・2026-12-11 実施済）の採否（Q1〜Q6・ユーザー 2026-12-11 推奨どおり・`decisions.md` phase 98 節）を反映し、
暫定 74 §11 に従って正本へ昇格・凍結してフェーズを締める。
修正は presentation と tests のみ（domain / application の本体は不変・スキーマ不変）。

## 対象範囲

### A. 統合レビューの採否の反映（実装 = Codex）

- **Q1** `keyseq/presentation/controllers/layout_controller.py` `refresh_keyboard_window`: `show_physical_key_labels` を
  `ui_vars.keyboard_show_physical_key_labels_var` ではなく `bool(self._app.data.get("keyboard_show_physical_key_labels", False))`
  （runtime = config.json の適用済みの値）から読む。既定値は `normalize_environment_settings` の既定（bool 以外は False）と揃える。
  保存に失敗したとき、キーボードUIが却下された値で描かれたまま残らないこと（暫定 74 §5）。
  テスト: `tests/test_layout_controller_physical_labels.py` に「Var と `App.data` がずれていても `App.data` の値で描く」を 1 件。
- **Q3** `tests_ui/test_environment_settings_write.py` の `setUpClass` で `app_module.install_bundled_layouts` を差し替える
  （`tests_ui/test_environment_settings_apply.py:28` と同じ。apply 側は差し替え済みのため変更しない）。
- **Q4** `tests/test_environment_settings.py` に受け入れ条件 8 の前半のテストを 1 件: 一時フォルダで `save_runtime_data` を
  `startup_data` に 5 キー（手書きの `debug_jis_special_key_events: True` を含む）を入れて実行し、書かれた config.json
  （と戻り値の startup payload）に 5 キーが同じ値で残ることを確かめる。
- **Q5** `tests_ui/test_environment_settings_apply.py` `test_save_applies_returned_startup_payload_before_replacing_runtime`
  末尾の Var の assert 2 行（`select_before_run_var` / `keyboard_show_physical_key_labels_var`）を消す（起きない入力で Var と runtime のずれを期待値に固定しているため）。
- Q2 = 受容（記録のみ）/ Q6 = 保留（refactor_check で判断）: 変更しない。

### B. 正本反映（メイン）

- 暫定 74 §11 の各箇所 + 統合レビュー M1 の追加箇所（`data_schema.md:64・83-90・275・408`・`features.md:359-361・525・1080・1083`・`key_input.md:396`）。
- `codebase_map.md`: 5 つの値の置き場と適用点・`App.data` への代入は `replace_runtime_data` を通す（L6）・layout_controller の書き込み先。

### C. 締め（メイン）

暫定 74 の凍結・`instructions/history/README.md`・`decisions_archive/98_settings_out_of_keymap_set.md` + 索引・
`current.md` の完了記載・idea_91 を `INDEX_done.md` へ・`/refactor_check`・実機目視・`/save_state` → `/save_handoff`。

## 読むファイル

- `keyseq/presentation/controllers/layout_controller.py:195-230`（`refresh_keyboard_window`）
- `keyseq/application/config_service/environment_settings.py`（既定値）
- `tests/test_layout_controller_physical_labels.py`（手本の fake app）
- `tests/test_environment_settings.py:163-215`（保存のテストの手本）
- `tests_ui/test_environment_settings_write.py:27-45` / `tests_ui/test_environment_settings_apply.py:20-45・239-260`

## 含まない

- Q2 の runtime `keyboard_layout` の扱いの変更・Q6 の `set_keyboard_layout_selection` の削除
- A 以外の本体の変更

## 確認

- verifier: `compileall keyseq` / 関連モジュール（`tests.test_layout_controller_physical_labels`・`tests.test_environment_settings`・
  `tests_ui.test_environment_settings_write`・`tests_ui.test_environment_settings_apply`）全 pass /
  `unittest discover -s tests`・`-s tests_ui` が既知の失敗（tests 39・tests_ui 2）のみ。

## 完了条件

- 上記確認 pass・A の差分に reviewer 採用。
- 正本反映後、ユーザーの Windows 実機目視 OK（本タスクで実施）。
