# phase.md

## フェーズ名

簡易表示のキーマップ一覧の欄（compact_keymap_list）

## フェーズの目的

簡易表示（小さくしたとき）に、キーマップの一覧を見て選べる欄を足す。
**対象は presentation 層・文言（`ja.json` / `en.json`）・テストのみ。domain / application 不変。
config.json の `compact_header_view` に値を 1 つ（`keymap`）足し、一覧の高さ用に新しいキー `compact_keymap_view` を足す（後方互換。構成セットの JSON は変えない）。**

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
- **一覧の高さは境界のドラッグで変えられ、伸び縮みするのはトリガー一覧側。既定は 4 行・収まらない分はスクロール**。
  **変えた高さは config.json の新しいキー `compact_keymap_view` = `{"height": <px>}` に保存する**（`compact_header_view` は開閉の bool だけのまま）。
- `compact_header_view` に足す値の名前 = **`keymap`**。
- 進め方 = 直接改訂モード・3 タスク（境界と高さの保存を task_02 に分ける・2026-12-10 の確認で範囲が広がったため）。
- メインが決めた細部（正本の改訂に記載）: 一覧の最小 = 2 行・収まらないときはトリガー一覧の欄の最小を先に確保。

## スコープ

### 含む

- 正本の改訂: `features.md` §4.6「簡易表示の上部の開閉」・新節「簡易表示のキーマップ一覧」・「簡易表示のウィンドウ」の最小の高さ・`data_schema.md` §5.4 の `compact_header_view` と新キー `compact_keymap_view`（task_01 の着手時に改訂済み）
- 簡易表示のキーマップ一覧の欄（Widget の追加・`CompactHeaderController` への登録・開閉と保存・最小の高さの測り直し）
- 一覧とトリガー一覧の欄の間の境界のドラッグ・希望の高さの保存（`compact_keymap_view`）・収まらないときの縮め方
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

1. task_01: 正本の改訂（済）→ キーマップの欄の追加・開閉と `compact_header_view` の `keymap`・一覧の描画と同期・選んで有効化・文言・テスト（高さは既定の 4 行で固定・境界なし）。実装は `codex-delegating-implementer`（本体 5 ファイル以上・既存のテストの期待値の変更あり）
2. task_02: 境界のドラッグ・希望の高さの保存（`compact_keymap_view`）・収まらないときの縮め方・最小の高さ
2b. task_02b: 統合レビューの指摘 A〜D の修正（最小の高さを一覧の高さに関係なく測る・どの欄の開閉でも当て直す・一覧の外へのドラッグを止める・上下キーの起点を有効な行に合わせる。ユーザー判断 2026-12-10）
3. task_03: 統合の確認とフェーズの締め（正本と実装の照合・`codebase_map.md` の追従・`decisions_archive/96_compact_keymap_list.md`・current.md の完了記載・idea_89 を `INDEX_done.md` へ移動・`/refactor_check`・実機目視・`/save_state` → `/save_handoff`）

## レビュー方針

- 開閉: 既定（保存値なし・不正）で閉じること / `hook` / `display` の既定の「開く」を変えていないこと / 書き込みで 3 値を書くこと / 開閉で最小の高さを測り直すこと / 閉じるときフォーカスをトリガー一覧へ逃がすこと
- 同期: キーマップの追加・削除・名前の変更・切替キーでの切替・読込・新規作成の後、簡易表示の一覧も同じ内容と選択になること。詳細表示の一覧の挙動（範囲選択・ドラッグ・コピー / 貼り付け）を壊していないこと
- 選択: 簡易表示の一覧で選ぶと有効化し、未保存にしない（詳細表示と同じ）。編集の操作が簡易表示の一覧から起きないこと
- 高さ: 境界のドラッグでトリガー一覧の欄だけが伸び縮みし、ウィンドウの大きさが変わらないこと / 高さが変わったときだけ書くこと / 既定 4 行・最小 2 行・保存値を勝手に書き換えないこと
- 依存方向: presentation 内に閉じること（domain / application を触らない）
