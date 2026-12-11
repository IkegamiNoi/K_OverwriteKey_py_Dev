# task_02_add_language_guide

## 目的

「この手順書に従って <言語> を足す」と頼むだけで Codex が 1 言語を足せる手順書を作り、フェーズを締める。
**文書・記録のみ（メインが行う）。コード・テスト・スキーマ不変。**

## 対象範囲（文書限定）

### `instructions/common/rules_detail/add_language.md`（新規）
次をこの 1 ファイルで完結させる（ほかに読むのは `ui_terms.md` §1「多言語の扱い」・§2・§3 と元にするデータファイルだけにする）。

1. **頼み方**: そのまま貼れる依頼文の例（言語名・コード・配列の要否を埋めるだけ）
2. **足す・直すファイルの一覧**: 必須 = `locales/<code>.json`・`help_<code>.json` / 配列が要る言語だけ = `config/user/keylayout/<名前>.json`・`welcome_result.py` の 2 つの表・両 `.spec` の `layout_names` / 正本の列挙（`ui_terms.md` §1「多言語の扱い」の対応言語、配列を足すときは `features.md` §4.6 の見本の説明と Welcome の窓の 2。書き換えずに案を報告する）。これ以外は変えない
3. **訳し方**: 訳の元は英語・意味に迷ったら日本語で確かめる / 先に用語表（`ui_terms.md` §2 の英語の語 → その言語の語）を作り報告に含める / 大きいファイルは領域ごとに分けて訳す
4. **変えてはいけないもの**: キーと並び・差し込み（`{name}`・`{{` `}}`）・「…」の有無・改行の意味・ヘルプの id と構造・キー名・ファイル名・行頭の印（`[hotkey]` 等）。メニューの「Language」は訳さない。`_meta.name` はその言語自身の表記。コードは英小文字・数字と `-`
5. **サンプルの文言**: `sample.guide.*` が参照する画面の名前を `view.display.*` の訳と揃える・F1 / F12 以外の数字を書かない・改行しない
6. **長さ**: ボタン・見出しは短い語を選ぶ。長くなった文言を報告に列挙する
7. **配列**: 要否の判断（US 配列で足りる言語では作らない）・ひな形は全キーの `us_tkl.json` か `jis.json`（`de.json` は一部のキーだけ）・キー名とスキャンコードの決め方の参照先・サンプルが使うキーを必ず持つ・`git add -f`・**既存の利用者には自動で届かない**
8. **確かめ方**: 流すテストの名前。Codex が python を動かせないときは「未実行」と書いて渡す（通ったと書かない）
9. **人が確かめること**: 見え方（はみ出し・フォント・Welcome の折り返し）・実機での配列・訳の質
10. **対象外**: 右から左に書く言語・結合文字を使う言語

### 導線
- `CLAUDE.md` の索引と `AGENTS.md`「最初に読むべきドキュメント」に「言語を足す → `add_language.md`」を 1 行ずつ（`CLAUDE.md` の編集前に `.claude_data/modes/README.md` を読む）
- `codebase_map.md`「画面の文言の多言語対応」「Welcome とサンプル」を task_01 の結果に合わせる

### フェーズの締め
- 正本が実装と一致していることの確認（改訂は task_01 の前に反映済み）
- `decisions_archive/102_language_addition_prep.md`・`decisions.md` の索引・`current.md`
- idea_56 は開けたまま、`backlog/INDEX.md` の状態を「準備済み（phase 102）・言語の追加待ち」にし、idea 本文の「現状」「提案」を更新する
- `/refactor_check` → `/save_state` → `/save_handoff`

## 読むファイル

- task_01 の差分
- `keyseq/shared/i18n/locales/en.json`（`sample.*`・`view.display.*`・`_meta` の該当行）・`help_en.json:1-40`
- `instructions/common/spec_detail/ui_terms.md` §1「多言語の扱い」・§2・§3
- `instructions/common/spec_detail/features.md:760-812`（配列の JSON）

## 含まない

- 言語の追加（次のフェーズ）・コードとテストの変更

## 確認

- 手順書のファイルパス・関数名・テスト名がすべて実在する（`ls` / `grep`）
- 手順書の「変えてはいけないもの」が、task_01 の検査で見つかるものと、目視でしか見つからないものに分けて書かれている

## 完了条件

- 上記確認 pass・**reviewer 採用**（観点: 手順書だけで 1 言語を足せるか・正本と実装との食い違い）。
- フェーズ完了判定の `deep-reviewer` と `codex-adversarial-reviewer` を実施。
- 実機目視は不要。
