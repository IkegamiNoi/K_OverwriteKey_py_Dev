# phase.md

## フェーズ名

簡易表示のキーマップ一覧の欄（compact_keymap_list）

## フェーズの目的

簡易表示（小さくしたとき）に、キーマップの一覧を見て選べる欄を足す。
**対象は presentation 層・文言（`ja.json` / `en.json`）・テストのみ。domain / application 不変。
config.json の `compact_header_view` に値を 1 つ足す（後方互換。構成セットの JSON は変えない）。**

- 起票元: [idea_89](../../backlog/idea_89_compact_view_keymap_pane.md)（ユーザー要望 2026-12-10）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（正本の改訂は `features.md` §4.6 と `data_schema.md` §5.4 の `compact_header_view` の数条項・方針はユーザー確認済み・タスク 2）。番号対応: phase 96 / 暫定なし / decisions 96。

## 確定（ユーザー 2026-12-10）

- **中身 = キーマップの一覧**（どれが有効か・切替キー）。割り当ての中身は出さない。
- **置き場 = 「表示」の枠の下・トリガー一覧の上**。「表示」の枠と同じく単体の欄で、上部の「フック」「表示」の並びの続き。トリガー一覧の縦の PanedWindow には入れない。
- **ほかの欄と同じく見出しで開閉でき、既定は閉じた状態**（「簡易表示の上部の開閉」の作法に合わせる）。
- **開閉の状態は `compact_header_view` に値を足して保存する**（新しいキーは作らない）。
  **足す値だけは、無い・bool 以外・`compact_header_view` が dict でないとき閉じると読む**。既存の `hook` / `display` は今どおり「開く」。
- **行を選ぶ = そのキーマップを有効にする**（詳細表示の一覧と同じ）。並べ替え・範囲選択・コピー / 貼り付け・ダブルクリックの編集はしない。
- 進め方 = 直接改訂モード・2 タスク。

## スコープ

### 含む

- 正本の改訂: `features.md` §4.6「簡易表示の上部の開閉」（とその前後の簡易表示の節）・`data_schema.md` §5.4 の `compact_header_view`
- 簡易表示のキーマップ一覧の欄（Widget の追加・`CompactHeaderController` への登録・開閉と保存・最小の高さの測り直し）
- 一覧の描画（詳細表示と同じ整形）と、両表示の一覧の内容・選択の同期・選んで有効化
- 文言（見出し）の `ja.json` / `en.json`
- `codebase_map.md` の追従・記録

### 含まない（後送り）

- 簡易表示からのキーマップの編集（追加・変更・削除・並べ替え・コピー / 貼り付け）
- 詳細表示のキーマップ管理の変更
- キーマップの割り当ての中身の表示
- idea_90（Import の OS 読み替え）・idea_91（設定を config.json へ移す）

## このフェーズで読むファイル

1. 正本 `instructions/common/spec_detail/features.md` §4.6「簡易表示の上部の開閉」（668 行付近）・「簡易表示のウィンドウ」（682 行付近）・「一覧の表示形式」（784 行付近）
2. 正本 `instructions/common/spec_detail/data_schema.md` §5.4 の `compact_header_view`（174 行付近）
3. `keyseq/presentation/views/compact_view/compact_view.py`・`display_frame.py`
4. `keyseq/presentation/controllers/compact_header_controller.py`・`keyseq/presentation/compact_header_view.py`
5. `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py`（`refresh_keymap_list_ui` / `on_keymap_list_select` / `format_keymap_list_entry`）・`keymap_list_edit.py`（`commit_selection` と一覧の取り方）
6. `keyseq/presentation/views/full_view/keymap_box.py`（詳細表示の一覧の作り・結び付け）
7. `keyseq/presentation/controllers/compact_window_controller.py`（`refresh_minimum_height`）
8. 既存テスト: `compact_header_view` / `CompactHeaderController` / キーマップ一覧の選択のテスト（task_01 の起票時に特定する）
9. `instructions/common/codebase_map.md`（CompactView・CompactHeaderController・KeymapPanelController の行）

## タスク

1. task_01: 正本の改訂（`features.md` §4.6・`data_schema.md` §5.4 をメインが先に）→ 簡易表示のキーマップ一覧の欄の実装とテスト。正本の改訂で決めて明記するもの = 足す値のキー名・「足す値だけ既定は閉 / 既存 2 値は開」の非対称・一覧の高さ（行数）・上部の開閉の作法（キー操作・フォーカスの退避）を新しい欄にも当てること・並び順と最小の高さの記述への追加。実装では `parse_compact_header_view` と `CompactHeaderController` の初期化・`register_section`（見出しの初期の表示）を既定が閉の欄に対応させる。実装は `codex-delegating-implementer` の見込み（本体 5 ファイル前後・既存のテストの期待値の変更あり）
2. task_02: 統合の確認とフェーズの締め（正本と実装の照合・`codebase_map.md` の追従・`decisions_archive/96_compact_keymap_list.md`・current.md の完了記載・idea_89 を `INDEX_done.md` へ移動・`/refactor_check`・実機目視）

## レビュー方針

- 開閉: 既定（保存値なし・不正）で閉じること / `hook` / `display` の既定の「開く」を変えていないこと / 書き込みで 3 値を書くこと / 開閉で最小の高さを測り直すこと / 閉じるときフォーカスをトリガー一覧へ逃がすこと
- 同期: キーマップの追加・削除・名前の変更・切替キーでの切替・読込・新規作成の後、簡易表示の一覧も同じ内容と選択になること。詳細表示の一覧の挙動（範囲選択・ドラッグ・コピー / 貼り付け）を壊していないこと
- 選択: 簡易表示の一覧で選ぶと有効化し、未保存にしない（詳細表示と同じ）。編集の操作が簡易表示の一覧から起きないこと
- 依存方向: presentation 内に閉じること（domain / application を触らない）
