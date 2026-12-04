# idea_84_individual_save_as_old_parent_path_protection.md

## 概要

子を**個別に別名保存**すると runtime の参照先は新しいパスへ進むが、親を保存するまで**ディスク上の親ファイルは旧パスを指し続ける**。
その間に別の子を旧パスへ保存すると、照合（暫定 69）を通って上書きでき、再読込後に親が別の内容を読む。
**最後に保存された親が指す旧パスを、親の保存が成功するまで照合と予約の対象に含める**。

## 起票経緯（2026-12-05）

暫定 69（phase 90）の確定前の Codex 敵対的レビューの指摘 3（high）。照合を広げるだけでは足りず、ディスク上の親の参照を新しく記録する仕組みが要るため、
ユーザー判断（2026-12-05）で暫定 69 から分離した（[暫定 69](../history/69_save_destination_check_covers_all_writes.md) §2・§9）。

## 現状

- `keyseq/presentation/controllers/config_io/trigger_set_file_io.py:101-115` の `_save_trigger_set`: 別名保存で source_path が変わると、共有メンバーのキーマップを dirty にするだけ（親ファイルは書かない）。
- 正本 `data_schema/5_08_07_individual_save.md:19-20`。読込は親ファイルの `trigger_set_path` に従う（`keyseq/application/config_service/split_loading.py:396-413`）。
- 例: キーマップ A が `T.json` を参照 → T を個別に `T2.json` へ別名保存（A は dirty・ディスク上は `T.json`）→ 別のキーマップのトリガーセットを `T.json` へ個別に別名保存 → 暫定 69 の K は runtime 上の `T2.json` しか持たず通る → 再読込で A が別のトリガー一覧を使う。
- 出力シーケンスの個別の別名保存（親 = トリガーセット）でも同じ種類の問題がありうる（要確認）。

## 提案（方向性・要設計）

- 子ごとに「最後に保存された親が指すパス」（ディスク上の参照）を runtime に持ち、親の保存が成功するまで K と予約に含める。
- 代案: 個別の別名保存で親の参照先を変えるとき、親も同時に保存するよう求める（UX の変更）。

## 想定スコープ

- 含む: application の照合・予約への旧パスの追加・runtime の内部キー（`data_schema/5_08_02_runtime_internal_keys.md`）・テスト（連続した個別の別名保存で旧パスへの書き込みを拒否する）。
- 含まない: 暫定 69 で扱う照合の範囲そのもの。
- 仕様変更あり（§5.8.2・§5.8.7）。
