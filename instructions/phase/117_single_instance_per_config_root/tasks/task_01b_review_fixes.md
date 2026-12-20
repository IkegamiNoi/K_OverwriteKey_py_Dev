# task_01b_review_fixes

## 目的

完了判定のレビュー（deep-reviewer・Codex 敵対的）でユーザーが直すと決めた 3 点を直す（ユーザー判断 2026-12-20）。
- B（Codex medium）: `python -m keyseq.presentation.app` の直接起動がロックを通らない → 入口を `main.py` だけにする。
- L3（deep 低）: `App()` や `mainloop()` が例外を出したときにロックを解放するテストが無い。
- C（deep M1）: 知らせの言語の解決が `App` と共通の関数になっていない（暫定 82 §3.4「`App` と共通の関数にまとめ、重複させない」）。
**presentation と main.py のテストだけ。os_backend・挙動・文言・スキーマは変えない。**

## 対象範囲（presentation + テスト）

### `keyseq/presentation/app.py`

- 末尾の `if __name__ == "__main__":` の 3 行（`app.py:1091-1093`）を消す（B）。
- `ConfigPaths` の組み立てと起動設定の読込・言語の決定を、下の 2 つの共通の関数で行う（C）。`self.base_dir` / `self.config_root` / `self.user_root` / `self.paths` / `self.startup_path` / `self._startup_settings` の値と、`ensure_split_config_dirs`・見本のコピー・読込失敗の警告の順序は今と同じにする。

### `keyseq/presentation/config_paths.py`

- `ConfigPaths.for_config_root(config_root: str, config_service) -> ConfigPaths`（classmethod）を足す。`base_dir` = `config_root` の親・`user_root` = `config_root/user`（今の `app.py:142-155` の組み立てと同じ）。`App` と `already_running.py` の両方がこれを使う。

### `keyseq/presentation/startup_settings.py`

- `load_startup_language(config_service, startup_path, *, on_read_error) -> tuple[dict, str]` を足す。`load_startup_settings` の結果と `resolve_language(settings.get("ui_language"))` を返す。`App`（`set_language` に渡す）と `already_running.py` の両方がこれを使う。

### `keyseq/presentation/already_running.py`

- 上の 2 つを使う形に直す（`ConfigPaths(...)` の手組みと `resolve_language` の直呼びを消す）。挙動は同じ（何も書かない・読込失敗はログだけ）。

### テスト

- `tests/test_main_restart.py`: `App()` が例外を出したとき、`mainloop()` が例外を出したときの両方で `release()` が 1 回呼ばれ、例外が上へ伝わり、`relaunch` が呼ばれないことを確かめる（L3。既存の `test_switch_finish_is_skipped_when_mainloop_raises` の形を手本にする）。
- `tests/test_config_paths.py` に `for_config_root` の値の確認・`startup_settings` の新しい関数の確認（言語の既定 `en`・`ui_language` の反映・読込失敗で `on_read_error`）を足す（置き場所は既存のテストファイルでよい）。
- 既存の `tests/test_already_running.py` は通るように直す（期待値は変えない）。

## 読むファイル

1. `keyseq/presentation/app.py:125-175`・`1085-1093`
2. `keyseq/presentation/config_paths.py:1-62`・`keyseq/presentation/startup_settings.py`・`keyseq/presentation/already_running.py`
3. `tests/test_main_restart.py`・`tests/test_already_running.py`・`tests/test_config_paths.py:1-30`

## 含まない

- Codex 指摘 A（Export でロックファイルを置き換える経路）= 受容として記録（task_02）
- deep の L1・L2・L4・L6（参考・任意）
- 正本・暫定 82 の改訂（task_02）

## 確認（verifier が実測）

- `tests` 全体・`compileall`・smoke が通る
- `tests_ui` の起動まわり（`tests_ui.test_startup_dir_skeleton`・`tests_ui.test_destination_kind_confirm`）が通る

## 完了条件

- 上記確認 pass・reviewer 採用。実機目視は task_02 でまとめて依頼する。
