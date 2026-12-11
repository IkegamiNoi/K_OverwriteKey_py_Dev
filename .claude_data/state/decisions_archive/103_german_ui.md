# decisions_archive: phase 103 ドイツ語の画面

直接改訂モード・同梱データの追加のみ（コード・テスト・スキーマ不変・日英の挙動不変）・起票元 = [idea_56](../../../instructions/backlog/idea_56_more_ui_languages.md)（ほかの言語のために開けておく）。

要点: 画面の言語にドイツ語（`locales/de.json` 1,012 キー・`help_de.json`）を足した。手順書 `add_language.md` だけで Codex に任せる形を初めて試し、足りなかった点を手順書へ戻した。

## 判断の経緯

- 範囲（ユーザー 2026-12-11）: 文言とヘルプだけ。キーボード配列（QWERTZ）は足さず、Welcome の初期値は US TKL。
- 正本: `ui_terms.md` §1 の対応言語にドイツ語を追加。`features.md` §4.6「ヘルプの窓」の同梱ファイルの列挙に `help_de.json` を追加（Codex の指摘・ユーザー承認 2026-12-12）。
- 訳の方針: Sie・引用符 `„…“`・キー名は訳さない。用語 = Profil / Keymap / Tastenersetzung / Trigger-Satz / Ausgabesequenz / Stopptaste / Wechseltaste / Vorlage / Speicherortvermerk / Cursor-Raster ほか。
- 実装 = codex-delegating-implementer（Sol medium。Luna の子 3 つの起動を rollout で確認）。1 回で全キーを書き終えた。途中で子の出力に未訳と単語置換の誤変換があり、主担当が直させた（自己申告）。
- レビュー: 起票の整合 = 必須なし / deep-reviewer（全文を英語と照合）= 修正要・必須 25 件 / codex-adversarial-reviewer = needs-attention・5 件（3 件は deep-reviewer と同じ）。**必須 25 件と任意の大半をメインが反映**（訳文だけの修正）。見送り = `Taste aufnehmen`・`Neu`・`Rechte Hand`（今の訳で収まり、意味も通る）。
- 誤訳の主な原因 = 英語の曖昧さ（`Run all call targets`・`pending`・`Next selected`）と、差し込み先の文での格の崩れ（`hook.conflict.*`・`config_io.child_save.share.shared`）。
- **フックのボタン**: `Starten (Hook Ein)` / `Stoppen (Hook Aus)` は簡易表示の既定幅 270 px で隣のボタンが切れた（実測 263〜264 px / 限度 258 px）。`Hook starten` / `Hook stoppen` にした（224〜232 px）。文字を大きくすると既定幅で切れるのは日英も同じ（既存の挙動）。
- macOS の項目名は Apple の公式ページで確認（`Eingabeüberwachung`・`Bedienungshilfen`）。
- 詳細表示の最小の幅は、文言の長さに合わせて自動で広がる（英語 807 px → ドイツ語 890 px）。コードは変えていない。
- はみ出しの測定 = tests_ui の 17 モジュールをドイツ語で動かし、表示中の部品の幅と文言の幅を英語と比べた（一度だけのスクリプト。リポジトリには入れていない）。
- 検証: compileall clean / tests 2670・失敗は既知の 39 件のみ / tests_ui 1666・失敗は既知の 2 件のみ / smoke OK。その後に短くした 3 文言（`trigger_panel.status.compact.*` の `Folgt:`・`view.hook.select_trigger_before_run`）は、文言・ヘルプ・サンプル・Welcome の単体テストと簡易表示の幅の再測定だけ
- `/refactor_check` = スキップ（コードの変更なし）。
- 完了後の判断（ユーザー 2026-12-12）: 詳細表示の見出し 2 つの補足の（）を 3 言語とも削除。**訳は内蔵のまま**とし、利用者が外部ファイルで上書きする仕組みは作らない（idea にも起票しない）。言語が増えて全言語の訳を揃える手間が重くなったら、テストで欠けを許す言語を分ける案がある（欠けた文言は今も英語で出る）。

## task_03: 説明の行と選択欄の幅（2026-12-12・目視での指摘）

- 起点（ユーザー）: 記録・取得のボタンを押すと、説明の行の長さで窓の大きさが変わる。日英も同じ作り（高さも変わっていた）。訳を短くせず、コードで直した。
- 対応: 説明の行を `FixedHint`（折り返し・取りうる文言の最大の高さで固定）にした。文言が切り替わる残り 2 つのボタンの幅も固定。選択欄 8 つの幅を一番長い項目に合わせた（「Nach unten」が切れていた）。正本 `features.md` §4.6 に 2 条項。
- 実装 = codex-delegating-implementer（Sol medium・Luna 2 つ使用は自己申告）。メインの修正 = ①`show` の `update_idletasks` を削除（窓が一瞬縮んで戻っていた）②座標の説明の同じ 3 行 × 4 か所を `coordinate_capture_hint` へ。
- レビュー（reviewer）= 修正して採用。必須 1（`dialogs/` に置くと `screen_grid/grid_editor_panel` を先に import したとき循環で落ちる）→ `presentation/` 直下へ移し、テストを追加。
- 窓の幅（px・変更前 → 後）: ドイツ語の mouse_click / mouse_scroll 631 → 408 / 日本語 trigger 382 → 388・mouse 382 → 408・key_hold 322 → 408。
- 検証: tests 2670・tests_ui 1673 とも失敗は既知のみ・smoke OK。その後の ②とファイルの移動は、関係するモジュールと smoke だけ流し直し。
- `/refactor_check` = 不要（M3 に当たる重複は上の ② で解消。ほかは該当なし）。
- 追加（ユーザー 2026-12-12）: 説明の行の幅で「キー名」などの列が広がったので、`action_key_hold_fields.py` の 3 つの枠は余った幅を右端の空の列で受けて左詰めにした。

## 残件

- 訳の質（ドイツ語を読める人の確認）。実機の見え方の目視は済み（ユーザー 2026-12-12・問題なし）。
- キーボード配列（`de.json` の全キー化と Welcome の配列の表。AltGr の実機確認が要る）。
- `config_io.keymap_set.deferred_child_files_notice` は日本語（参照する側）と英語（参照される側）で向きが違う。ドイツ語は英語に合わせた（英語の訳の問題・今回の対象外）。
