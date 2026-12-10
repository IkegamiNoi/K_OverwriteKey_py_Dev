# decisions_archive: phase 97 Import 時の OS への読み替え

暫定仕様先行モード（主入力 = [暫定 73](../../../instructions/history/73_import_os_adaptation.md) v0.6・2026-12-10 凍結）・起票元 = [idea_90](../../../instructions/backlog/idea_90_import_os_adaptation.md)。正本 = `key_input.md` §7.10（新設・規則の本体）・§7.7 / §7.9 の例外・`features.md` §4.4 / §4.8・`data_schema.md` §5.2 / §5.4 / §5.11.6・`ui_terms.md` §4・`codebase_map.md`「Import の OS への読み替え（phase 97）」。

要点: Import で読んだファイルの OS（最上位の `source_os`、無ければキー名から推定）が今の OS と違えば、取り込む前に確認する（はい = 読み替える / いいえ = そのまま / キャンセル・× / Esc = 取りやめ）。読み替えは domain `os_adaptation`（別名で寄せる → 例外表 → 修飾キーの入れ替え・押す側 / 出す側の表・ctrl は非対称）で、対応の無いキー・値の中や一覧の中の重なり・キー置換の 1 対・パスの形を見て残すものを決め、件数（書き換えた文字列の数）と読み替えなかったものの一覧を成功の知らせに足す。Export は今の OS を `source_os` に書く。

## 判断の経緯

- 確定事項は暫定 73 §2 が正。モード = 暫定仕様先行（複数の正本に跨る・探索的）。
- 起票時 deep-reviewer = 修正して採用（target の漏れ・hotkey は `value`・旧形式の triggers は読込で移行済み等 → v0.2）。ユーザー Q1〜Q4 = 推奨どおり（置換先は押す側 / macOS → Windows の ctrl はそのまま / 例外表 5 行 + windows+d / 混在でも確認）→ v0.3。
- 敵対的レビュー: Codex が利用上限（2026-12-12 まで）で実行不可 → 報告のうえ deep-reviewer へ縮退 = 修正して採用。ユーザー H1（推定のときは他方の名前を含む値だけ）・M1（ctrl だけの古いファイルは受容）・M8（askyesnocancel）= 推奨どおり → v0.4 でユーザー確定。
- phase.md の整合チェック（reviewer）= 修正して採用（key_hold は入れ替えだけ・task_01 に §6・task_03 に特性テストの行・task_04 に README 凍結と handoff）→ 反映。
- task_01（2026-12-10）: `codex-delegating-implementer`・テストはサブエージェント（gpt-6-luna）に委任と自己申告。verifier: 対象 10 モジュール 214 件 pass・tests 全体 2643 件の失敗は既知の 39 件のみ。reviewer = 完了可（採用）。
  Codex の判断「キー置換は 1 対単位・片側が残れば対ごと残す」を採用し暫定 73 §5.5 に明記（v0.5）。参考: 件数は変更した文字列フィールド数（1 対 = 2・target も数える）→ task_03 の文言で留意 / 重なりの理由が unmapped 等を上書きしうる（見た目のみ・受容）。
- task_02（2026-12-10）: `codex-implementer`（Luna 単独）。テストの不足（分離保存・foreign_only の推定・load との一致・実際の読み替え）を 2 回の再開で補わせた。Export の戻り値は入力の runtime の正規化なので古い `source_os` が残るのが正しく、テストの誤った期待をメインが直した。verifier: 対象 9 モジュール pass・tests 全体は既知の 39 件のみ。reviewer = 完了可。任意の指摘（`ConfigService.adapt_import_data` の型注釈）は反映。task_03 で Export の呼び出し元へ今の OS を渡す配線を忘れないこと。
- task_03（2026-12-10）: `codex-delegating-implementer`・テストは Luna のサブエージェントと自己申告。今の OS は `get_backend().platform_key`（`sys.platform` は境界テストで禁止・前例 help/third_party.py:61）。application の読込を `load_legacy_runtime_data` 経由にし既存の tests_ui の差し替えを保った。想定外の変更 `tests_ui/test_export_default_destination.py` の期待値（source_os の追加）= 採用。verifier: tests は既知 39 件・tests_ui は既知 2 件（test_save_nearby_relocation_rows）のみ。reviewer = 完了可。en の理由のラベルの大文字を揃えた。
  **仕様フラグ（ユーザー判断待ち）**: 正本 ui_terms.md §4「はい / いいえに本文で意味を割り当てない・操作名をボタンに（choice_dialog）」と暫定 73 §4（askyesnocancel + 本文の割り当て・M8 でユーザー確定）が食い違う。
- 仕様フラグの決着（ユーザー 2026-12-10）: ui_terms.md §4 の出どころは暫定 51 §3.5（C15）= 問いと別の操作を本文で はい / いいえ に割り当てる確認（例「いいえ」で別名保存）を直したもので、問いのとおりの意味の はい / いいえ は対象外（現に askyesno 等が 16 か所）。→ ① 確認の本文から「はい = 読み替える / いいえ = そのまま読む」の行を削除（ja / en・暫定 73 v0.6）② task_04 の正本反映で ui_terms.md §4 に意図を追記（「問いの文から読み取れない別の操作を本文で はい / いいえ に割り当てない（例: 『いいえ』で別名保存）。問いのとおりの意味の はい / いいえ は使ってよい」+ 経緯 暫定 51 §3.5）。
- task_04 統合レビュー（2026-12-10）: deep-reviewer = 完了可（中 2・低 6）/ codex-reviewer = P2・P3。ユーザー判断（推奨どおり）: 直す = P3（一覧の値・場所の改行を `\n` 表記）・L5（いいえのテストに source_os 無しの assert）/ 正本に書く = M1（重なりは読み替えの対象を含む組だけ）・M2（件数 = 書き換えた文字列の数）・L1（一覧のキーは読み替え前）・L2（OS 不明なら判定しない）・L3（別名で寄せてから照合）・data_schema の 3 点 / 保留 = P2（target の走査・規模上問題なし）・L4（共有リストの二重収集・今の経路で起きない）/ 除外 = L6。修正 2 件は `codex-implementer`。
- 正本反映: key_input §7.10（新設・規則の本体）・§7.7 / §7.9 の例外・features §4.4・§4.8・data_schema §5.2・§5.4・§5.11.6・ui_terms §4（意図の明記）・codebase_map。
- 実機目視（2026-12-10・Windows）: Export の `source_os`・他方の OS のファイルの Import の確認 はい / いいえ / キャンセル・結果の知らせ・他方の名前を含まないファイルの Import のいずれも問題なし（ユーザー「目視OK」）。

## 保留・残件

- P2（codex-reviewer）: target の走査の重さ。今の規模では問題なし → 必要になったら再検討。
- L4（deep-reviewer）: 共有リストの二重収集。今の読込の経路では起きない。

## refactor_check

リファクタ判定: 不要（M1〜M6 該当なし。対象: 12 ファイル・PHASE_BASE be92c042・+571/−16）。M6 の "win32" / "darwin" の直値は共有の定数が無く、キーの集合は backend から domain へ移したもの（増えたものではない）。
