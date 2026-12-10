# task_02_presentation_apply_environment_settings

## 目的

`App.data` に新しい runtime を入れるすべての経路で、その前に `_startup_settings` の 5 つの値（task_01 の `ConfigService.apply_environment_settings`）を当てる。
Welcome で選んだ配列は `_startup_settings` に入れて config.json へ書く。「サンプル設定に戻す」の配列の特別扱いを消す（暫定 74 §4・受け入れ条件 4・6・8・9）。
**presentation 限定。application・domain は不変（task_01 の API を使う）。操作の書き込み先の変更（配列の選択・追加 / 削除・物理キー名・選んでから実行）は task_03。**

## 対象範囲（presentation 限定）

### `keyseq/presentation/app.py`

- 新メソッド `App.replace_runtime_data(self, data: dict[str, Any]) -> None`:
  `self.config_service.apply_environment_settings(data, self._startup_settings, config_root=self.config_root)` を呼んでから `self.data = data`。
  **本番のコードで `App.data` に新しい runtime を入れる箇所はすべてこれを通す**（下記の 9 か所）。`data` を property にはしない（テストが直接代入した値を上書きしないため）。
- 初期化 174 行 `self.data = self.config_service.new_base_data()` → `self.replace_runtime_data(...)`（`UiVars` の作成〔179 行〕より前のまま）。
- Welcome:
  - `_prepare_first_launch`（428 行付近）: `result.layout_id` を `self._startup_settings["keyboard_layout"]` に、`external_keyboard_layouts` を JIS なら `[{"path": JIS_LAYOUT_PATH}]`・それ以外は `[]` にして入れる（`ui_language` と同じ扱い・174 行より前に呼ばれるので E1 から効く）。
  - `_finish_first_launch`（449 行付近）: `start_empty` に配列の引数を渡さない。`write_startup` に渡す dict に `keyboard_layout` と `external_keyboard_layouts`（`_startup_settings` の値）を足す（1 回の書き込み）。
  - 書き込みが失敗しても `_startup_settings` は選んだ値のまま（その起動中は選んだ配列で動く・暫定 74 §4）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `start_empty` / `_start_new_data`（82-97 行）: 引数 `layout_id`・`external_layout_path` と 88-91 行を削除。86・92 行の代入を `replace_runtime_data` に（92 行の `normalize_runtime_data` の結果を入れる 1 回にまとめてよい）。
- 構成セットの保存（199 行）: `self._app.data, startup_payload = ...` を、戻り値を受けてから `self._app.replace_runtime_data(saved)` に（`startup_payload` を `_startup_settings` に入れる 215 行より**後**で当てる＝新しい `_startup_settings` の値で当てる。順序を入れ替えてよい）。
- 構成セットの読込（313 行）・Import（374 行）・サンプル設定に戻す（432 行）・起動時に読む構成セットの指定（466 行）: `replace_runtime_data` に。
- サンプル設定に戻す（425-434 行）: `layout_settings` の退避と `update` を削除（適用で同じ結果になる）。

### `keyseq/presentation/controllers/config_io/startup_io.py`

- 起動時の読込（27 行）・空のデータ（39 行）: `replace_runtime_data` に。

### テスト（追加・修正）

- 新規 `tests_ui/test_environment_settings_apply.py`（App を作るなら `tests_ui/test_keymap_set_history_flow.py:17-34` の ExitStack 手法で実の `config/` を汚さない・import 直後に `fix_language("ja")`）:
  - `_startup_settings` に 5 つの値を入れた状態で、新規作成・サンプル設定に戻す・Import・構成セットの読込（5 キーに別の値を持つファイル）・起動時に読む構成セットの指定（`write_startup` が失敗する場合を含む）・起動時の読込の後に、runtime の 5 つの値と画面のチェック（`select_before_run_var`・`keyboard_show_physical_key_labels_var`）が `_startup_settings` の値（受け入れ条件 4・9）。
  - 構成セットの保存・名前を付けて保存の直後も 5 つの値・チェックが保存前と同じ（受け入れ条件 8）。
  - Welcome: JIS を選ぶと `_startup_settings` と書かれた config.json の `keyboard_layout` = jis の id・`external_keyboard_layouts` = `[{"path": "user/keylayout/jis.json"}]`。サンプル入り・空の両方（受け入れ条件 6）。`tests_ui/test_first_launch_flow.py` に足してもよい（reviewer の task_01 の参考指摘: JIS のサンプル経路に配列の検証が無い）。
- **既存のテストの修正**: `start_empty` の引数・サンプル設定に戻すの配列の保持・`replace_runtime_data` を持たない偽の app（`SimpleNamespace` / `Mock`）で `keymap_set_io`・`startup_io` を通すテストは、偽の app に最小限の `replace_runtime_data`（`app.data = data` と適用）を足して直す。**期待の値を弱めて通さない**。直したテストは報告に列挙する。
  手掛かり: `grep -rln "start_empty\|restore_default\|_start_new_data\|set_startup_keymap_set\|load_startup" tests tests_ui`。

## 設計メモ / 制約

- 5 つの値の正は `_startup_settings`。runtime だけを書き換えて `_startup_settings` に書かない経路を作らない（task_03 で操作側を直すまで、今の操作は runtime を書き換えるが、次の差し替えで `_startup_settings` の値に戻る＝中間状態として受容）。
- `layout_controller` の今の読み方（`self._app.data.get("keyboard_layout")`・登録の無い id を既定へ落として runtime に書く）は変えない（暫定 74 §3「落とした値は書き戻さない」）。
- 既存のテストの途中に新しいテストを差し込まない。編集は apply_patch で行い、Python で編集しない。互換のための getattr / inspect の逃げ道を本番のコードに足さない。

## 読むファイル

- `instructions/history/74_settings_out_of_keymap_set.md` §4
- `keyseq/presentation/app.py:150-185・425-465・870-890`
- `keyseq/presentation/controllers/config_io/keymap_set_io.py:80-100・155-220・300-320・360-380・415-450・452-505`
- `keyseq/presentation/controllers/config_io/startup_io.py:15-60`
- `keyseq/application/config_service/environment_settings.py`（task_01 の API）
- `tests_ui/test_first_launch_flow.py`・`tests_ui/test_keymap_set_history_flow.py:17-34`（手本）

## 含まない

- 配列の選択・外部配列の追加 / 削除・物理キー名の表示・全トリガーを選んでから実行の書き込み先を config.json へ・失敗の戻し・未保存にしない（task_03）。
- 正本の改訂・codebase_map（task_04）。
- 起動時に読む構成セットの指定の、5 キー以外の値の順序（スコープ外）。

## 確認

- `-m compileall -q keyseq tests tests_ui main.py` が clean。
- 新規 `tests_ui/test_environment_settings_apply.py`・`tests_ui/test_first_launch_flow.py` と、修正した既存のテストのモジュールが pass。
- `tests` 全体の失敗が既知の 39 件だけ。`tests_ui` 全体の失敗が既知の 2 件（`test_save_nearby_relocation_rows`）だけ。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて実施。
