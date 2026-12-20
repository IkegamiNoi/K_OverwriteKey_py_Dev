# task_01_instance_lock

## 目的

同じ設定のルートで 2 つ目を起動したら知らせて終了する（暫定 82 §3・§4）。
**レイヤ: infrastructure の `os_backend`（ロックの口と OS ごとの実装）・presentation（設定のルートを求める関数・2 つ目の知らせ）・`main.py`。domain / application・config.json のスキーマは変えない。**

## 対象範囲（infrastructure の os_backend + presentation + main.py）

### `keyseq/infrastructure/os_backend/contracts.py`

- `InstanceLockStatus`（Enum: `ACQUIRED` / `HELD_ELSEWHERE` / `UNAVAILABLE`）と結果の型（`status` と `release()`）を足す（暫定 82 §3.2）。
- `AppIdentity` に `acquire_instance_lock(self, lock_path: Path) -> <結果の型>` を足す。

### `keyseq/infrastructure/os_backend/windows/`・`macos/`

- 各 OS の `AppIdentity` 実装（`windows/backend.py` の該当クラス・`macos/app_identity.py`）に `acquire_instance_lock` を足す。ロックの処理が長くなるなら同じフォルダに `instance_lock.py` を置いてよい。
- 共通: `lock_path.parent` を作る → ファイルを開く（無ければ作る・中身は空でよい）→ 排他ロック。例外は投げず、結果で返す。`release()` は何度呼んでもよく、失敗はログに残すだけ。ファイルは消さない（暫定 82 §3.1）。
- Windows: `seek(0)` → `msvcrt.locking(fd, LK_NBLCK, 1)`。`OSError` の `errno.EACCES` だけ `HELD_ELSEWHERE`、それ以外の errno と、作る・開く・seek の失敗は `UNAVAILABLE`（原因をログ）。解放は `seek(0)` → `LK_UNLCK` → 閉じる。
- macOS: `fcntl.flock(fd, LOCK_EX | LOCK_NB)`。`BlockingIOError` = `HELD_ELSEWHERE`・ほかの `OSError` と作る・開くの失敗 = `UNAVAILABLE`。`lockf` は使わない。解放は `LOCK_UN` → 閉じる。
- `msvcrt` の import は `windows/`、`fcntl` は `macos/` に閉じる（`sys.platform` の分岐を足さない・暫定 82 §3.2）。

### presentation（設定のルートと 2 つ目の知らせ）

- 設定のルートを求める関数を 1 つにまとめる（`backend.app.app_data_root(bundled_root())` と `config/`・`config/user/` の組み立て。今は `app.py:142-144` にある）。`App.__init__` と `main.py` の両方がこれを使う。置き場所は `keyseq/presentation/config_paths.py` を推奨。
- 2 つ目の知らせを出す関数（新しいモジュール `keyseq/presentation/already_running.py` を推奨）: `ConfigService` と `ConfigPaths` で `resolve_startup_path()` を求め、`load_startup_settings`（読込失敗は黙って無視）→ `resolve_language` → `set_language` → `messagebox.showinfo(tr("app.already_running.title"), tr("app.already_running.body"))`。Tk ルートは自作しない。**何も書かない**（`ensure_split_config_dirs`・見本のコピーを呼ばない・暫定 82 §3.4）。言語の解決は `App` と同じ関数の組み合わせを使い、式を写さない。

### `main.py`

- 順序（暫定 82 §3.3）: `apply_process_identity` → 設定のルートを求める → `acquire_instance_lock(<app_data_root>/config/instance.lock)`（`App` の `config_root` = `<app_data_root>/config` の直下。`config/config/` ではない） →
  - `HELD_ELSEWHERE`: 知らせを出して `App` を作らずに戻る（終了コード 0）。
  - `UNAVAILABLE`: `logging` で記録し、ロックなしで今までどおり。
  - `ACQUIRED`: 今までどおり。
- `mainloop()` → `finish_own_open_switch()` → **ロックを解放** → 再起動の要求があれば `relaunch()`。ロックの結果は `main()` の最後まで変数に持つ。

### `keyseq/shared/i18n/locales/{ja,en,de}.json`

- `app.already_running.title` / `app.already_running.body` を暫定 82 §3.4 の文言で足す（3 言語）。

### テスト

- `tests/test_main_restart.py`: `acquire_instance_lock` の mock を足して既存の期待値を通す（期待値が変わりうる箇所: `:35`・`:41`・`:52`）。追加: 3 通りの分岐（`HELD_ELSEWHERE` で `App` を作らず知らせを呼ぶ・`UNAVAILABLE` で起動する）・`finish_own_open_switch` → 解放 → `relaunch` の順。
- 新しいテスト（例: `tests/test_instance_lock.py`）: 実行中の OS の backend で、一時フォルダに対して ①取れる ②同じプロセスの 2 つ目は `HELD_ELSEWHERE` ③解放後は再び取れる ④`release()` を 2 回呼んでも例外にならない ⑤親フォルダが作れない場所（ファイルを親に置く等）では `UNAVAILABLE`。Windows だけの errno の見分けは `msvcrt.locking` を mock して `EACCES` / それ以外を確かめる（`skipUnless` 可）。
- 2 つ目の知らせの関数: 一時の設定のルートで、書き込みが起きないこと・言語が起動設定から決まること（`messagebox.showinfo` は mock）。

## 読むファイル

1. `instructions/history/82_single_instance_per_config_root.md`（§3・§4）
2. `main.py`・`keyseq/presentation/app.py:125-170`
3. `keyseq/infrastructure/os_backend/contracts.py:115-145`・`windows/backend.py:100-135`・`macos/app_identity.py`
4. `keyseq/presentation/config_paths.py:50-62`・`140-147`・`keyseq/presentation/startup_settings.py`・`keyseq/shared/i18n/catalog.py:55-65`
5. `tests/test_main_restart.py`
6. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`

## 含まない

- 正本 `spec_detail/` の改訂・暫定 82 の凍結（task_02）
- 案 B・前面へ出す処理・設定のルートを切り替える仕組み（暫定 82 §5）
- tests_ui の変更（`App` は今までどおり。ロックは `main()` だけ）

## 確認（verifier が実測）

- `tests/test_main_restart.py`・新しいロックのテスト・知らせの関数のテストが通る
- `tests` 全体と、OS 境界の AST 検査（`sys.platform` の分岐・`msvcrt` / `fcntl` の import 位置）が通る
- `compileall`・smoke（`-m tests.smoke_app`）が通る
- 手での確認（Mac・verifier）: 開発実行で 1 つ起動中に `main.py` をもう 1 つ起動すると、知らせを出して終わる（可能なら）

## 完了条件

- 上記確認 pass・reviewer 採用。
- 実機目視（Windows / macOS）は task_02 でユーザーへまとめて依頼する。
