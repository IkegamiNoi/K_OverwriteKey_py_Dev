# Codex へ委任するときの傾向と対処

> **読むとき**: Codex へ実装を依頼する前・差分を受け取ったとき（ランタイムの操作は `../codex_operations.md`）。自動読込の対象外。
> 追記は該当節へ 1 件 1〜2 行。解消したものは消す。

## 依頼文と差分の確認

- **【phase 92】Codex は新しいテストの組み立てを誤りやすかった**（範囲外の状況を作る・本番を通らない・文言キーの文字列を探す・修正を外しても通る）。テストは**修正を一時的に外して落ちるか**（変異検査）で確かめる。実機目視の手順は「開いている構成セットで使われているファイル」など前提まで書く。
- **【phase 76】Codex はテストを書き漏らす・既存テストの途中に新しいテストを差し込む・タスク定義の一部を落とす・本番の経路を通らない浅いテストを書くことがある**（task_01・03・04・07 で実測）。依頼文に「既存テストの途中に差し込まない」を書き、差分を直読みしてから verifier へ。実効値の 1 か所 = `keyseq/application/counter_values.py`（`CounterValues` は書き込みの通し番号を持つ・`state.counters` への書き込みは `__setitem__` / `pop` に限る。`update` 等を足すなら番号を進める）。
- **【罠・phase 72】Codex は表示用の部品・文字列を取り違えることがある / 新テストが messagebox（modal）で tests_ui を止めることがある**（単独実行 + `timeout` で特定し patch）
- **Codex は互換の工夫（`inspect` での引数判定・`getattr` の逃げ道）を足す・テストの期待値を推測で書くことがある**（task_04d で 2 つ目の待機が次の押下まで始まらないのを見落とした）＝差分の直読みと実測で外す。
- **Codex は Python で既存ファイルを編集しようとして失敗することがある** → 依頼文に「apply_patch で編集・Python を使わない」と書く（phase 71）。

## 実行中・環境

- **【Codex 運用】フォワーダが切れても Codex ワーカーは生き続ける**（判別は作業ツリーの更新時刻）。
  **書き換え途中で `verifier` / `reviewer` を回さない**。`taskkill /T` を使わない。**Codex 申告のテスト結果は信用せず実測**。
  **Codex は改行コードを混在させることがある**（LF のファイルを CRLF で書き戻す・CRLF のファイルへ LF の行を入れる。phase 48 でも発生）。コミット前に `git diff --stat` の行数と改行コードを確かめる。
- **【運用・重要】委任の実行中はメイン側でコードを編集しない**（文書のみ・対象ファイルが重ならない場合は可）。
- **【解消・2026-11-22】Codex の書き込み実行の不具合**（2026-10-14 の Codex 更新〔0.162.x〕以降の `setup refresh had errors`）。`~/.codex/config.toml` の `[windows] sandbox` を `elevated` に戻し、Codex 0.171.0 で書き込み OK。
  再発したら `unelevated` に変えて回避（ユーザー操作）。設定を変えたら常駐の broker（`app-server-broker.mjs`）と app-server を止めないと効かない。
  companion は作業フォルダごとに broker + app-server を常駐させる（呼び出し後も残る設計・worktree ごとに増える）。Codex 不可時の実装代替はユーザー許可が必須。
- **【Codex のプロセス】** companion は作業フォルダごとに `app-server-broker.mjs serve` を常駐させ、`codex app-server` は呼び出し後も残る。worktree を多く使うと codex.exe が溜まる。`codex-delegating-implementer` は 180 秒を超えるとバックグラウンドへ移る → 出力ファイルの更新時刻で進み具合を見る。
