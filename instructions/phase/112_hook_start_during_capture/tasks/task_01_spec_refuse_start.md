# task_01_spec_refuse_start

## 目的

正本 `key_input.md` §7.2 と `features.md` §4.5 に、phase.md「確定」の「停止要求（一時停止）が残っている間はフックの開始を断る」を足す（直接改訂モードで実装より先に確定）。
**文書のみ（メインセッションが直接行う）。コードは変えない。**

## 対象範囲（正本 3 か所）

- `key_input.md` §7.2: 「停止要求が残っている間は置換もアクション実行も行わない」の項の後に新しい項を足す。趣旨 = 停止要求が残り、フックが止まっている間は、詳細表示・簡易表示の開始ボタンを無効にし、`start_hook` も開始を断る（案内なし）。すべて解除されたらボタンを有効に戻し、止める前に動いていたフックを再開する（再開は数が 0 になってから開始するので断られない）。モーダル・ヘルプの絞り込み欄の間もボタンは無効（受容）。
- `key_input.md` §7.2 終了の流れの項（37 行）: 括弧書き「一時停止の数は遅れて来る再開しか止めないため」を、新しい項と整合する理由へ書き換える。
- `features.md` §4.5「UI 編集中はフックを停止する（ネスト対応）」に、停止中は開始できない旨の 1 句と参照を足す。

## 読むファイル

1. `instructions/common/spec_detail/key_input.md:22-38`
2. `instructions/common/spec_detail/features.md:533-537`
3. `instructions/phase/112_hook_start_during_capture/phase.md`「確定」

## 含まない

- コードとテスト（task_02）
- 締め（task_03）

## 確認

- 改訂後の文が phase.md「確定」の 5 項目と食い違わないこと
- `grep -n "start_hook\|開始を断る" instructions/common/spec_detail/key_input.md` で §7.2 内の記述どうしが矛盾しないこと

## 完了条件

- 上記確認・**reviewer 採用**。実機目視なし。
