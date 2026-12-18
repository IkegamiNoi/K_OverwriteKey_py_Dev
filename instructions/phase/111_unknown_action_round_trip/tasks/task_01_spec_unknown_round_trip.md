# task_01_spec_unknown_round_trip

## 目的

正本 `features.md` §4.6 の未知の種類の保存の 1 文を、phase.md「確定」の欄ごとの扱いへ改訂する（直接改訂モードで実装より先に確定）。
**文書のみ（メインセッションが直接行う）。コードは変えない。**

## 対象範囲（正本 1 文）

- `instructions/common/spec_detail/features.md:922` の括弧内「OK で元の dict に値・ラベルの欄の内容だけを写して保存し直す」を次の趣旨へ:
  値・ラベルの欄ごとに、開いたときの文字から変えていなければ元の値をそのまま残し（キーの有無・型・空白を含む）、変えた欄だけ写す（ラベルは前後の空白を削る・キーが無く欄が空なら足さない）。`0` / `null` は空の欄で出るため、空のままなら元の値が残る。

## 読むファイル

1. `instructions/common/spec_detail/features.md:918-923`
2. `instructions/phase/111_unknown_action_round_trip/phase.md`「確定」

## 含まない

- コードとテスト（task_02）
- 締め（task_03）

## 確認

- 改訂後の文が phase.md「確定」の 5 項目と食い違わないこと（`grep -n "未知の種類" features.md` で他の記述と矛盾しないこと）

## 完了条件

- 上記確認・**reviewer 採用**（task_02 のレビューと合わせて正本整合を見る）。実機目視なし。
