# idea_89_compact_view_keymap_pane.md

## 概要

**簡易表示（小さくしたとき）にもキーマップの表示欄を用意する**。
今の簡易表示にはキーマップを見る・切り替える欄が無いため、詳細表示へ戻らないと状況が分からない。

## 起票経緯（2026-12-10）

出所: ユーザー要望（idea 追加の相談）。

## 現状

- 簡易表示（`views/compact_view/`）は上から フック / 表示 の枠（開閉可・phase 58）と
  `CompactTriggerBox`（トリガー一覧 / 出力シーケンス欄 / 呼び出し先の表示枠・phase 45 / 48）で、キーマップの欄は無い
- 縦の配置・高さの保存は `CompactPaneLayout`、ウィンドウの大きさは `CompactWindowController`
  （`compact_window_size`）。正本 = `features.md` §4.6「簡易表示の出力シーケンス欄」「簡易表示のウィンドウ」「簡易表示の上部の開閉」

## 提案（方向性・要設計）

- 出す中身を決める（要確認）: (a) キーマップの一覧（今どれが有効か・切替キー）/ (b) 有効なキーマップの割り当ての一覧 / (c) 両方
- 置き方: 上部の枠と同じく見出しで開閉できる枠にする案 / `CompactTriggerBox` の縦の PanedWindow に段を足す案
- 表示のみか、選んで切り替えまでできるか（簡易表示のフックの枠は表示のみの前例あり）
- 開閉の状態・高さを `compact_header_view` 等と同じく config.json に保存するか

## 想定スコープ

- 含む: 簡易表示の Widget 追加・配置・開閉 / 高さの保存、`ja.json` / `en.json` の文言
- 含まない: 詳細表示のキーマップ管理の変更
- 影響レイヤ: presentation 中心。正本 `features.md` §4.6 の改訂を伴う見込み（config.json にキーを足すなら `data_schema.md` も）
