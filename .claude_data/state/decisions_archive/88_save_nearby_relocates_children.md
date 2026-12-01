# decisions_archive: phase 88 「構成セットと同じフォルダ」を選んだら既存の子ファイルも同じフォルダへ保存する

暫定仕様先行モード（暫定 67 v0.3・凍結）・JSON スキーマ不変・起票元 [idea_74](../../../instructions/backlog/idea_74_save_nearby_keeps_child_paths.md)。

要点: 構成フォルダの外へ保存し「構成セットと同じフォルダに保存」を選ぶと、source_path を持つ既存の子も構成セットのフォルダの下へ写し、この構成セットの参照を付け替える（元は残す・共有の子も写す）。移す子と直接の親は行に出て「保存しない」を選べない。元ファイルの保護で中止（何も書かない）。正本 = `data_schema/5_08_10_nearby_relocation.md`（§5.8.10）・§5.8.3〜§5.8.6 の参照行・`data_schema.md` の「構成セットの保存先」の項・`features.md` §4.6「保存先の確認ダイアログ」・`codebase_map.md`。

## タスクと実装エージェント

- task_01（application）= codex-delegating-implementer（サブエージェント起動あり・実測）/ task_02（presentation）= codex-implementer 失敗 → codex-delegating（usage limit で途中停止・テストの前提 2 箇所をメイン修正）/
  task_03 = 統合の検証・統合レビュー（F1〜F5・H1〜H5）・目視（Windows・Mac とも pass）/ task_03a（F1〜F5・H2）= codex-delegating（子 2 体・自己申告）/
  task_03b（C1・C2・D2・D6）= codex-implementer が 2 回とも途中終了 → メインが数行修正・テストは codex-delegating（子なし・自己申告）/ task_04（正本反映）= メイン / task_05_refactor（提案書 32）= codex-delegating-implementer。

## 保留・除外の中身（後で拾うときの手がかり）

- **H1**（移す親の下の移さない dirty な子を保存しないにすると `_parent_refs` に新しい親が載らない）・**H3**（途中失敗後の再試行で移す先に残ったファイルの行の既定が別名保存）・**D1**（移さない子の直接の親が他の構成セットと共有だと他も写しを指す）= 正本 §5.8.10 の既知の制約に記載。
- **H4**（realpath を使わない比較で写しが増える）= 目視 3 で問題なし。C1 で元ファイルの保護だけ realpath も見るようにした（移す子の判定・2 回目の比較は今も比較用表記のみ）。
- **H5**（`**({"relocate_existing": True} if split_base_dir else {})` が 8 箇所）= 除外。
- task_01 reviewer A（`_release_reserved_source` が別名保存先の使用済みも外す → 最後に `destination_duplicate` で止まる）・D（他セット共有の直接テストなし → task_03a で追加）。
- task_03a reviewer 参考（キーマップの SAVE_AS の分岐の重複・`hotkey_presets_individual` の判定の重複）= 保留（deferred_tasks）。
- task_03b reviewer 参考: ①上限が別名の再入力でも 1 回消費（稀・取り消し側）②relocation=None でも確認後に計算し直す（結果同じ・既存テスト全 pass）③`_confirm_recalculated_overwrites` 約 37 行 ④realpath が相対パスを cwd 基準で解決（通常は絶対パス）= 保留（deferred_tasks）。
- 完了判定前レビュー: deep-reviewer 完了可（D1〜D8）/ Codex 敵対的 needs-attention（C1〜C5）。C1・C2・D2・D6 = task_03b / C3・C4 = idea_80 / C5 = idea_81 / D1・D3・D4・D5・D7 = task_04 で正本へ / D8 = task_03b の verifier で兼ねる。
- 暫定 67 §10 の「§5.8.6（書き込み前検証）」は実在の §5.8.6 と合わない誤り（D4）→ 検証の規定は §5.8.10 に置いた。
- 目視後のユーザー提案「上書き保存では保存先を聞かない」= idea_79（§9 スコープ外）。

## 判断の時系列（decisions.md から移した原文）

## 2026-12-01〜 (phase 88: 「構成セットと同じフォルダ」を選んだら既存の子ファイルも同じフォルダへ保存する・暫定 67)

### 【起票】方向性 A・共有の子は写し・元は残す（2026-12-01・ユーザー確定）
- 原因 = 子の保存先の決定が source_path を優先し `split_base_dir` を見ない（`save_path_resolution.py:22-29`・`:48-55`・`split_payloads.py:233-250`）。正本 `features.md` §4.6 と `data_schema.md:198` が食い違い。
- A（既存の子も移す）採用 / B（文言を合わせる）除外。共有の子 = 写しを作る / 元のファイル = 残す。
### 【暫定 67 v0.3】移す子と直接の親は「保存しない」を選べない・全部を行に出す（2026-12-01・ユーザー確定）
- Codex 敵対的レビュー（needs-attention）の指摘 1〜3 の原因（移す子の集合が選択に依存）を除くため。v0.2 の個別修正案は除外。「衝突する子だけ出す」案も除外（全部出す）。
### 【task_01】codex-delegating-implementer・サブエージェント起動あり（2026-12-01）
- 実測: `~/.codex/sessions/2026/12/01/rollout-2026-12-01T00-34-47-*.jsonl` が `thread_source: subagent`（Luna high にテストの草案）。結果: verifier 全 pass（新規 11・tests 2335・tests_ui 3 モジュール 129）・reviewer 完了可。
- reviewer の任意指摘は保留: A（`_release_reserved_source` が同じパスの別名保存先の使用済みも外す。最終的に `destination_duplicate` で止まる）/ B（別名保存の子でも移す先の名前を 1 つ消費する）/ C（`split_payloads.py` 639 行・`build_keymap_payloads` 約 100 行 → `/refactor_check` で扱う）/ D（トリガーセット・シーケンスの他セット共有の直接テストなし）。
### 【task_02】codex-implementer 失敗 → codex-delegating-implementer で再実行・usage limit で最終報告前に停止（2026-12-01）
- 1 回目（codex-implementer）: パッチの適用に失敗・無変更。2 回目（delegating・`thread_source: subagent` を実測）: 本体 2 ファイルとテスト 6 件を書いた所で usage limit。最終報告なし。
- verifier でテスト 2 件が失敗 → 診断の実測でどちらも**テストの前提の誤り**（既存の子のファイル名はラベル由来の `Map 1.json`・保存先の記録は config 相対）。メインがテストの 2 箇所だけ直した（数行・実装は無変更）。再検証は全 pass（新規 6・tests_ui 3 モジュール 129・tests 2335）。reviewer 採用。
- reviewer の参考指摘は保留: テスト 6 でシーケンスの移す先を見ていない・default 側で resolve_relocation が呼ばれないことを見ていない。
### 【task_03 統合レビュー】F1〜F5 を全部採用・task_03a で直す（2026-12-01・ユーザー確定）
- 一覧 = `instructions/phase/88_save_nearby_relocates_children/task_03_review_findings.md`。H1〜H5・テストの追加・目視の順序は同ファイルの推奨どおり（H2 は F1 と一緒に直るなら直す・H1/H3 は正本の既知の制約へ・H4 は目視 3・H5 は除外）。
### 【task_03a】codex-delegating-implementer・サブエージェント 2 体（自己申告）・reviewer 完了可（2026-12-01）
- F1〜F5・H2 を実装。F3 = 構成セット・startup を照合、個別プリセットの保存先は preview の検証でだけ照合（実保存の検証には入らないが、F4 の preview が先に通る）。F4 = 既存の `preview_child_payloads` を複製の前に通す。
- tests_ui の 2 件がテストの前提の誤り（差し替えの対象・選択から 1 行が抜けていた）→ メインが修正。F2 のテストは「上書き確認が呼ばれ SHARE_NEW_COLLIDES」を確かめる形。
- reviewer の推奨 1（F1 の比較が別名保存の行も含み、不要な計算し直しと通知が出る）を採用し、メインが比較を ACTION_SAVE の行に絞った（数行）。再実測 pass。参考指摘（キーマップの SAVE_AS の分岐の重複・`hotkey_presets_individual` の判定の重複）は保留。
### 【目視・完了判定前レビュー】目視 pass・C1/C2 を task_03b・C3〜C5 を idea へ分離（2026-12-01〜02・ユーザー確定）
- 実機目視（Windows・Mac）は task_03 の手順どおり・差なし。上書き保存で毎回聞く点はユーザー提案で idea_79 へ（§9 スコープ外のため phase 88 では変えない）。
- deep-reviewer = 完了可（軽微 8）/ Codex 敵対的 = needs-attention（high 5）。C1（シンボリックリンクで元ファイルの保護をすり抜け）・C2（計算し直しの確認が 1 回だけ）+ deep の D2（同じ上書き確認が 2 回）・D6（§8-9 共有・§8-15 source_path のテスト）= task_03b で直す。
- C3・C4（重複検証が保存しない子・構成セット本体を見ない）= idea_80 / C5（startup の失敗で画面の保存先がずれる）= idea_81。いずれも phase 88 より前からの穴。
- deep の D1・D3・D4・D5・D7 = task_04 で正本へ（D1 共有の親の付け替え・D3 名前は stem でなく元のファイル名・D4 §5.8.6 の参照先の誤り・D5 task_03a の規則・D7 検証を複製より前に）。D8 = task_04 の前に verifier で全体を通す。
### 【task_03b】codex-implementer 2 回とも途中終了 → メインが数行修正・テストは codex-delegating（サブエージェントなし・自己申告）・reviewer 採用（2026-12-02）
- codex-implementer（Luna high）: C1 は妥当。D2 の比較で計算し直した targets を使わない・C2 の別名後の計算し直しが通らない誤りが 2 回とも残り、テスト未追加で終了 → メインが `keymap_set_io.py` の数行を修正。テスト 1〜5 は codex-delegating-implementer（Sol medium・子の起動なしと自己申告）。
- 実測: compile clean / tests 2343（skip 35）/ 新規 5 件 ok / tests_ui 5 モジュール pass / smoke pass。reviewer は実装を戻してテストが落ちることも確かめた（偽 pass なし）。
- reviewer の参考指摘は保留: ①上限が別名の再入力でも 1 回消費（稀・安全側で取り消し）②relocation=None でも確認後に計算し直す（既存テスト全 pass）③`_confirm_recalculated_overwrites` 約 37 行 → `/refactor_check` ④realpath が相対パスを cwd 基準で解決（通常は絶対パス）。

## refactor_check（2026-12-02・PHASE_BASE `a54363c9`・対象 keyseq/ 9 ファイル）

- 判定: **推奨** → [提案書 32](../../../instructions/modified_proposal/32_refactor_keymap_set_child_save_collection.md)（子ファイル保存の計画の収集を `keymap_set_io.py` から別クラスへ・挙動不変）。ユーザー判断（2026-12-02）で **phase 88 の task_05_refactor として実施済**（codex-delegating-implementer・子の起動なし〔自己申告〕・パッケージ化せず兄弟モジュール・テスト 9 ファイルの差し替え先を付け替え・`keymap_set_io.py` 886 → 476 行 / 新規 428 行）。
- 根拠: M1 が境界（`keymap_set_io.py` 886 行・純増 +82〔差分 +117 / -35〕）→ 定性材料（責務のまとまり 3 つ以上・③の計算し直しだけで約 425 行）で推奨。
- M2: 80 行超の関数の新規なし（既存の `build_keymap_payloads` 113・`build_trigger_set_payloads` 106・`save_keymap_set_to` 106 は変更 40 行未満で対象外）。M3: `relocate_existing` の条件つき展開 9 箇所 = 既知（H5 除外）。`os.path.join(split_base_dir, "keymaps"|…)` の組み立ては迷うため非該当。M4: 増加なし。M5: 0 件。M6: 該当なし。
- `split_payloads.py`（643 行・+94）・`save_plan_execution.py`（604 行・+82）は 600 行超だが +100 未満で非該当（次フェーズで増えたら再判定）。`_confirm_recalculated_overwrites` 約 37 行は deferred_tasks に記載済み（既知）。
