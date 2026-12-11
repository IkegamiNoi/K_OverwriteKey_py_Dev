# decisions_archive: phase 102 言語追加の準備

直接改訂モード・日英と今の配列では挙動不変・JSON スキーマ不変・起票元 = [idea_56](../../../instructions/backlog/idea_56_more_ui_languages.md)（言語の追加は含まない。idea は開けておく）。

要点: 画面の言語を「手順書 `instructions/common/rules_detail/add_language.md` + 言語名」だけで Codex に頼めるようにした。Welcome のキーボード配列を 1 つの表（`welcome_result.py` の `WELCOME_LAYOUTS` / `LANGUAGE_LAYOUT_IDS`）にまとめ、文言・ヘルプ・サンプル・配列の検査を同梱の全言語・全件に広げた。

## 判断の経緯

- 進め方（ユーザー 2026-12-11）: 言語の追加は共同作業にせず Codex 単独を目指す。先に準備のフェーズを行う。
- 正本: `features.md` §4.6「言語」「Welcome の窓の 2」・`data_schema.md` §5.4 の 3 か所を、承認のうえ実装の前に改訂。
- **`.spec` の `layout_names` は glob にしない**（`jis_test.json` を配布物に入れないため）。書き漏らしは `tests/test_first_launch.py` が見つける。
- **Mac の扱い（ユーザー「Mac 対応も今やる」）**: macOS はキーの位置から US / JIS の名前を付ける（`key_input.md` §7.9）ので、ほかの配列は枠とキーがずれる。表に使える OS（`platforms`）を持たせ、使えない OS では**選択肢にも出さない**（初期値だけ変えると手で選んでずれる余地が残るため）。§7.9 は変えない。
- **足さないと決めた配列**: 修飾なしで `1 2 3` とラテン文字が出ない配列（AZERTY・キリル文字等）。サンプルの切替キーが効かないため。
- **対象外**: 右から左に書く言語・結合文字を使う言語（ヘルプの絞り込みの前提に合わない）。
- かなの検査は `・`・`ー` を除く（中国語・韓国語の訳の誤検出よけ）。
- 実装 = task_01・task_01b とも codex-delegating-implementer（Sol medium。両方で Luna の子の起動を rollout で確認。テスト側を担当）。どちらも 1 回で完了。
- レビュー: 起票の整合チェック = 必須なし / task_01（reviewer）= 採用 / 完了判定前（deep-reviewer = 修正して採用・手順書の 5 点、codex-adversarial-reviewer = needs-attention・5 点）→ 全部反映 / task_01b と手順書（reviewer）= 採用。
- **仮の言語で試した**: `en` の写しを言語として置いて全テストを流し、`tests_ui/test_ui_language.py:125` の 2 言語固定を見つけて直した（起票時の調査と 3 つのレビューは見落とした）。わざと壊した写しで、キー不足・差し込みの違い・かなの混入を検出できることも確かめた。
- 検証: compileall clean / tests 2670・失敗は既知の 39 件のみ / tests_ui 1666・失敗は既知の 2 件のみ / smoke OK。実機目視なし（挙動不変）。
- `/refactor_check` = スキップ（挙動不変）。

## 残件

- 言語の追加そのもの（idea_56）。1 言語目はドイツ語を推奨。詰まった点を手順書へ戻す。
- AltGr の配列（ドイツ語等）は Windows の実機で確かめたことがない。配列を足すフェーズで確かめ、Mac の Welcome に出ないことも目視する。
- 既存の利用者には新しい見本の配列が自動で届かない（受容・手順書に記載）。
