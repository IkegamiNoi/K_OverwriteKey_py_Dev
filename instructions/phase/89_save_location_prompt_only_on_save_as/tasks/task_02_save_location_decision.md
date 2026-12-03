# task_02_save_location_decision

## 目的

構成セットの保存で、保存場所の問いかけを出す条件・`split_base_dir`・付け替えの有無・書く記録を、暫定 68 §4 の表どおりに決める（§4・§5）。
上書き保存は task_01 の `ConfigService.read_child_save_location` で読んだ記録に従って問いかけを省き、名前を付けて保存と記録のない上書き保存だけ問いかける。
**付け替えの有無は「問いかけで nearby を選んだか」の 1 つの値から決め、`split_base_dir` の有無では決めない**（§4）。
**presentation 限定・application 不変（task_01 の口を使うだけ）・スキーマ不変（task_01 で追加済）**。

## 対象範囲（presentation 限定）

### 新規 `keyseq/presentation/controllers/config_io/save_location_decision.py`（純関数・Tk を使わない）

- 定数: `SAVE_LOCATION_NEARBY = "nearby"`・`SAVE_LOCATION_DEFAULT = "default"`（構成セット JSON の値と同じ文字列）・`SAVE_LOCATION_DISMISSED = "dismissed"`（× / Esc）・`SAVE_LOCATION_ABORT = "abort"`（選ばずに閉じた・中止）。
- `@dataclass(frozen=True) class SaveLocationDecision`: `split_base_dir: str`・`relocate: bool`・`record: str`（書く記録。`""` = 書かない）。
- `decide_save_location(save_path: str, *, within_config_root: bool, save_as: bool, recorded: str, ask: Callable[[], str]) -> SaveLocationDecision | None`:
  - `within_config_root` → `("", False, "")`。`ask` を呼ばない。
  - 上書き保存（`save_as=False`）で `recorded == "nearby"` → `(構成セットのフォルダ, False, "nearby")`。`recorded == "default"` → `("", False, "default")`。どちらも `ask` を呼ばない。
  - それ以外（名前を付けて保存・記録の無い上書き保存）は `ask()` を 1 回呼ぶ:
    `"nearby"` → `(構成セットのフォルダ, True, "nearby")` / `"default"` → `("", False, "default")` / `"dismissed"` → `("", False, recorded)` / `"abort"` → `None`。
  - 構成セットのフォルダ = `os.path.dirname(os.path.abspath(save_path))`（現行の `choose_split_base_dir_for_keymap_set` と同じ）。
  - `recorded` は呼び出し側が `"nearby"` / `"default"` / `""` に限って渡す前提（それ以外の値が来たら `""` と同じに扱う）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `choose_split_base_dir_for_keymap_set` を **`ask_save_location(self) -> str`** に置き換える（旧名は残さない）。`choice_dialog.ask_choice` の引数は現行のまま、
  `cancel` だけ `"default"` → `SAVE_LOCATION_DISMISSED`、`abort="abort"` は `SAVE_LOCATION_ABORT`。戻り値は押したボタン / × / 中止の id をそのまま返す。
  構成フォルダの中かの判定はこのメソッドから外す（`decide_save_location` 側）。
- `save_keymap_set_to(self, path, *, flash_message, show_success_dialog, save_as: bool = False)`。`save_as()` は `save_as=True` を渡す。`save_keymap_set()` は渡さない（上書き保存）。
- `save_keymap_set_to` の中で:
  - `recorded` = `within_config_root` でなければ `self._app.config_service.read_child_save_location(save_path)` を 1 回読み、`"nearby"` / `"default"` 以外は `""`（Mock 等の戻り値を含む）。構成フォルダの中なら読まない。
  - `decision = decide_save_location(save_path, within_config_root=self._app.paths.is_within_config_root(save_path), save_as=save_as, recorded=recorded, ask=self.ask_save_location)`。`None` なら現行の中止（`save_cancelled` の通知）。
  - `split_base_dir = decision.split_base_dir`。`relocation = resolve_relocation(...) if decision.relocate else None`（現行 `:130-133` の条件を置き換え）。
  - `_collect_child_save_plan` へは現行どおり `relocation` を渡す。`_blocked_parents(save_path, split_base_dir, save_plan, relocation=relocation)`。
  - `preview_child_payloads(..., relocate_existing=relocation is not None)`（現行 `:156` の `bool(split_base_dir)` を置き換え）。
  - `save_runtime_data(..., **({"relocate_existing": True} if relocation is not None else {}), child_save_location=decision.record)`（現行 `:173` を置き換え・記録を渡す）。

### `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`

- 付け替えの有無を `split_base_dir` から決めている箇所を、すべて `relocation is not None` で決める:
  `_blocked_parents`（`:115-119`）・`_collect_rows_and_targets`（`:140`・`:151`）・`_rebuild_plan_with_targets`（`:198`）・`_trigger_target_changed`（`:359`）。
- `relocation` を受け取っていないメソッド（`_blocked_parents`・`_rebuild_plan_with_targets`・`_trigger_target_changed`）にキーワード引数 `relocation: RelocationPlan | None = None` を足し、
  呼び出し元（`:51`・`:70`・`:101`・`:159`・`:231`・`:243`・`keymap_set_io.py:145`）から今持っている `relocation` を渡す（`_confirm_recalculated_overwrites` は既に受け取っている）。
- `_collect_rows_and_targets` の `:151` は `**({"relocation": relocation, "relocate_existing": True} if relocation is not None else {})` とする。

### テスト

- 新規 `tests/test_save_location_decision.py`（Tk なし）: `decide_save_location` の表の全行
  （中・上書き nearby・上書き default・上書き未記録で nearby / default / dismissed / abort・名前を付けて保存で nearby / default / dismissed〔recorded あり・なし〕/ abort・`ask` を呼ぶ回数〔0 / 1〕・不正な recorded）。
- 既存テストの置き換え（`choose_split_base_dir_for_keymap_set` の差し替え → `ask_save_location` の差し替え。値の対応: `split_base`〔= `os.path.dirname(save_path)`〕→ `"nearby"`・`""` → `"default"`・`None` → `"abort"`）:
  - `tests_ui/test_save_nearby_relocation_rows.py:220,255,298,374,420,468,515,546,617,684`。`split_base` が `os.path.join(root, "nearby")` のケース（`:406`・`:500` 付近）は、
    保存先を `<root>/nearby/<名前>.json` にするなど `os.path.dirname(save_path)` と一致するように準備を直す（検証する挙動は変えない）。
  - `tests_ui/test_keymap_set_history_record.py:226`（`"split"` → `"nearby"`）・`tests_ui/test_child_save_dialog.py:372`・`tests_ui/test_app_ui_flows.py:2286,2323,2356`・`tests_ui/test_orphan_sweep_flow.py:378`・
    `tests_ui/test_config_io_characterization_keymap_set_startup.py:315,419,445,490,541,569,1606,1636`・`tests_ui/test_config_io_characterization.py:930,973,1023,1186,1273,1326`・`tests_ui/test_keymap_set_save_abort.py:87,96`。
- 期待値を変える既存テスト（問いかけの関数そのもののテスト）:
  - `tests_ui/test_config_io_characterization_keymap_set_startup.py:583-612`（中なら空・nearby なら dir・default なら空）→ `ask_save_location` が ask_choice の id をそのまま返すこと（`nearby` / `default` / `dismissed` / `abort`）へ。
    `_SPLIT_BASE_DIR_CHOICE_KWARGS`（`:49-`）の `cancel` を `"dismissed"` に。中かの判定のテストは `decide_save_location` 側（新規テスト）へ移す。
  - `tests_ui/test_keymap_set_save_abort.py:36-50`（`cancel == "default"`・戻り値が dir / "" / None）→ `cancel == "dismissed"`・戻り値が id。`:180` の `assertIsNone(result)` → `"abort"`。
- 新規の流れのテスト（既存の `tests_ui/test_save_nearby_relocation_rows.py` に**末尾へ**追加。手本は同ファイル `:216-260` の準備）:
  1. 構成フォルダの外へ `save_keymap_set_to(..., save_as=True)` で `ask_save_location` が `"nearby"` → 構成セット JSON の `child_save_location == "nearby"`。
  2. 記録 nearby の構成セット JSON を置いて上書き保存（`save_as` なし）→ `ask_save_location` が呼ばれない・新しい子（source_path なし）は構成セットのフォルダの下・既存の子（構成セットのフォルダの外の source_path）は source_path のまま・`child_save_location == "nearby"` のまま・子ファイル保存ダイアログの行に移す子が無い。
  3. 記録 default の上書き保存 → 呼ばれない・記録は default のまま。
  4. 記録なしの上書き保存で `"nearby"` → 既存の子が移る（現行の付け替え）・記録が nearby になる。
  5. `"dismissed"`: 記録 default のファイルへ名前を付けて保存 → 記録は default のまま・default で保存。記録なしの上書き保存 → キーは書かれない。
  6. 構成フォルダの中への保存 → 呼ばれない・キーが無い（既存の記録があっても消える）。
  7. 子ファイル保存ダイアログで中止 → 記録が変わらない。

### 設計メモ / 制約

- 呼び出し元（`app.py`・`confirm_save_if_dirty`・`layout_controller.py:308`・`reference_cleanup_io.py:24`・`orphan_sweep_io.py:88-89`）は変えない。`save_keymap_set` 経由はすべて上書き保存として扱う（§4）。
- 記録は保存の開始時に 1 回だけ読む（§3）。書く値は `decision.record` のまま渡す（上書き保存で記録を保つため、読んだ値を渡し直す）。
- `save_path != self._app.keymap_set_path`（`:151`）の分岐は変えない（区別には使わない）。
- 文言は変えない（`ja.json` / `en.json` 不変・§6）。
- `keymap_set_io.py` は既に 300 行を超えているため、判定のロジックは新規モジュールへ置き、`keymap_set_io.py` に足すのは呼び出しだけにする。

## 読むファイル

1. `instructions/history/68_save_location_prompt_only_on_save_as.md` §3〜§5・§8（仕様）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象・`:88-224`・`:458-476`）
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`（編集対象・`:33-205`・`:326-365`）
4. `keyseq/application/config_service/__init__.py` の `read_child_save_location`・`save_runtime_data` の引数（task_01 で追加）
5. 手本: `tests_ui/test_save_nearby_relocation_rows.py:200-262`（保存の流れのテストの準備）・`tests_ui/test_keymap_set_save_abort.py:20-60`
6. 置き換え対象のテストの各行（上の列挙）

## 含まない

- application 層の変更（task_01 で完了。必要と判断したら実装せず報告する）。
- 統合確認（tests_ui 全体・smoke）・Windows / macOS の目視・統合レビュー（task_03）。
- 正本の改訂・`codebase_map.md`（task_04）。
- idea_80〜82 の内容（保存先のずれの再確認・起動設定の失敗後・暗黙の保存の親）。

## 確認

- verifier（Mac は `../../../.venv/bin/python`・tests_ui はモジュール指定）:
  - `-m compileall -q keyseq tests tests_ui` clean
  - `-m unittest tests.test_save_location_decision -v` 全 pass
  - `-m unittest discover -s tests` 全 pass（task_01 後の基準: 2347 件・skip 35 に新規分を加える）
  - tests_ui のモジュール指定: `test_save_nearby_relocation_rows`・`test_keymap_set_save_abort`・`test_keymap_set_history_record`・`test_child_save_dialog`・`test_app_ui_flows`・`test_orphan_sweep_flow`・
    `test_config_io_characterization_keymap_set_startup`・`test_config_io_characterization` が pass（既存の失敗は phase 88 時点の基準と比べて切り分ける）
- `grep -rn choose_split_base_dir_for_keymap_set keyseq tests tests_ui` が 0 件。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて実施。
