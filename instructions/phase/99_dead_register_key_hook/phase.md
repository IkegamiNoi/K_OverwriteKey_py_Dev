# phase.md

## フェーズ名

使われていないキー別フックの削除（dead_register_key_hook）

## フェーズの目的

本番の呼び出し元が無い `register_key_hook`（キーを 1 つ指定してフックする口）を、窓口・契約・両 OS の backend から削除する。
**infrastructure とテストのみ・挙動不変・JSON スキーマ変更なし・正本の仕様の変更なし。**

- 起票元: [idea_31](../../backlog/idea_31_input_gateway_dead_register_key_hook.md)（優先度 低）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（挙動不変で正本の改訂なし）。番号対応: phase 99 / 暫定なし / decisions 99。

## 確定（ユーザー 2026-12-11）

- コード整理を先に行う。idea_31 を実施する（案 A = 削除）。

## 起票時に確かめたこと（2026-12-11）

- `keyseq/` の参照は定義の 4 か所だけ（`input_gateway.py:65`・`os_backend/contracts.py:42`・`macos/keyboard_backend.py:125`・`windows/keyboard_backend.py:168`）。テストの利用は `tests/test_macos_keyboard_backend.py` だけ。
- フックの登録は `register_global_hook` だけが使われ、停止 / トグルキーの判定と抑止は `application/input_router.py`（`StopHookAction` / `ToggleModeAction`・`accept=False`）が行う。`_wrapped` の「押下だけ渡す」を残す必要は無い。
- macOS の `_Hook.vk` と `_dispatch` の vk による分岐は `register_key_hook` のためだけにあり、一緒に不要になる。

## スコープ

### 含む

- `register_key_hook` の削除（4 か所）と、macOS のキー別フック専用の分岐の削除・テストの追従（task_01）
- 記録（decisions_archive/99・current.md・idea_31 を `INDEX_done.md` へ・`deferred_tasks.md` の参照の削除）

### 含まない（後送り）

- `register_global_hook`・`EventTap`・フックの登録の流れの見直し
- `deferred_tasks.md`「デッドコード・据え置き」の他の項目
- 正本 `key_input.md` §7.1 の「対象外: 「キーを個別にフックする」設定（keyboard の `hook_key` …）」の記述（`hook_key` の呼び出しはこの削除で無くなる。正本を直すかはユーザー判断）

## このフェーズで読むファイル

task_01 の「読むファイル」のとおり。

## タスク

1. task_01: 削除とテストの追従・フェーズの締め（記録）

## レビュー方針

- グローバルフックの順番・抑止・戻り値（`False` / `None` は抑止）・観察だけのフックの扱いが macOS で変わっていないこと
- 消したテストが、残る挙動の確認まで落としていないこと
