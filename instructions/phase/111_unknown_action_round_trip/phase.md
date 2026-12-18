# phase.md

## フェーズ名

知らない種類のアクションの行を、変えていない欄は元のまま保存し直す（unknown_action_round_trip）

## フェーズの目的

アクションの編集ダイアログで未知の種類の行を開いて OK したとき、**値・ラベルの欄ごとに、開いたときの表示から変わっていなければ元の値（キーの有無・型・前後の空白）をそのまま残し、変えた欄だけ写す**。

**対象レイヤ = presentation のみ（`action_dialog.py` の `on_ok` の未知の種類の分岐）。保存の形・domain / application・既知の種類の動き・文言は変えない。OS 差なし。**

- 起票元: [idea_95](../../backlog/idea_95_unknown_action_type_round_trip.md)（phase 109 の Codex 敵対的レビュー・phase 72 からの既存の動き）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（`action_dialog.py` 1 か所 + テスト + 正本 1 文）。番号対応: phase 111 / 暫定なし / decisions 111。

## 確定（ユーザー 2026-12-18）

- **欄ごとに判断する**（「両方とも変えていないときだけ元の dict を返す」案は採らない）。
- 「変えていない」= OK 時の欄の文字が、開いたときに欄へ入れた文字と同じ（打鍵・記録など手段は問わない）。
- 変えていない欄: 元の dict のその値をそのまま残す（キーが無ければ無いまま・数値 / null / 空白つきの文字もそのまま）。
- 変えた欄: 今までどおり写す（ラベルは前後の空白を削る・値は欄の文字。キーが無く欄が空なら足さない）。
- 欄の表示が元の値と区別できない場合（`0` / `null` は空の欄で出る）、空のままなら変えていない扱いで元の値が残る（受容）。

## スコープ

### 含む

- `keyseq/presentation/dialogs/action_dialog.py`（開いたときの欄の文字を持つ・`on_ok` の未知の種類の分岐）
- `tests_ui/test_action_dialog_labels.py` の往復テスト
- 正本 `features.md` §4.6 922 行の 1 文（task_01）

### 含まない（後送り）

- 既知の種類のラベルの trim・値の扱い
- 未知の op（`system` の未知の op）の元の値を守る扱い（暫定 78 §10・別件）
- 保存の形の変更

## このフェーズで読むファイル

1. `instructions/common/spec_detail/features.md:922`（§4.6 カウンターの「既存の行を開いたとき」）
2. `keyseq/presentation/dialogs/action_dialog.py:40-50`・`195-210`・`243-266`
3. `tests_ui/test_action_dialog_labels.py:1-40`・`121-131`

## タスク

- task_01: 正本 `features.md` §4.6 922 行の「元の dict に値・ラベルの欄の内容だけを写して保存し直す」を欄ごとの扱いへ改訂する（メインセッション・実装の前）
- task_02: `action_dialog.py` の未知の種類の保存を欄ごとにし、往復テストを足す（`codex-implementer`）
- task_03: 締め（`decisions_archive/111_unknown_action_round_trip.md`・`current.md`・idea_95 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Windows の全体テストは残件に書く）

## レビュー方針

- 欄を変えずに OK した dict が開いた行と同じであること（空白つきのラベル・`null` / 数値 / 欠けた `value`・ほかのキー）
- 片方の欄だけ変えたとき、もう片方は元のまま・変えた欄は従来どおり写すこと
- 既知の種類・種類を切り替えた場合の動きを変えていないこと
