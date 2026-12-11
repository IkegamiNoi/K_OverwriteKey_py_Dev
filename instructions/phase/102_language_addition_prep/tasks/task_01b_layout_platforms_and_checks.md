# task_01b_layout_platforms_and_checks

## 目的

Welcome の配列の表に「使える OS」を持たせ、実行中の OS で使えない配列を選択肢にも初期値にも出さない
（正本 `features.md` §4.6 Welcome の窓の 2・`key_input.md` §7.9）。あわせて全言語の検査に 2 件足す（完了判定前のレビューの指摘）。
**presentation の `welcome/` とテストのみ・今の配列（US TKL / JIS）は両 OS で使えるので挙動不変・スキーマ不変。**

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/presentation/welcome/welcome_result.py`
- `WelcomeLayout` に `platforms: tuple[str, ...] = ("win32", "darwin")` を足す（値は `OsBackend.platform_key` と同じ）。理由の短いコメントを付ける（macOS は US か JIS の位置の名前でキーを受け取るため、ほかの配列は `("win32",)` にする）
- `welcome_layouts(platform_key: str) -> tuple[WelcomeLayout, ...]`: `WELCOME_LAYOUTS` のうち `platforms` に含むものを表の順で返す
- `estimate_layout_id(language: str, platform_key: str) -> str`: 言語に対応づけた配列が `welcome_layouts(platform_key)` にあればその id、無ければ `us_tkl`
- `external_layout_entries` は変えない

### `keyseq/presentation/welcome/__init__.py`
- `welcome_layouts` を公開する

### `keyseq/presentation/welcome/welcome_window.py`
- `__init__` で `get_backend().platform_key` を 1 回引いて持ち、`self._layouts` を `welcome_layouts(...)` から作る。`estimate_layout_id` の 2 か所の呼び出しに渡す

### テスト
- `tests/test_first_launch.py`: `estimate_layout_id` の呼び出しを新しい引数に合わせ、期待値は両 OS で今と同じ（`ja` → `jis`・`en` / `zz` → `us_tkl`）。追加:
  - 表の検査に「`platforms` が空でなく `win32` / `darwin` だけ」「`us_tkl` は両方で使える」「id が `us_tkl` / `jis` 以外の行は `("win32",)`」
  - `WELCOME_LAYOUTS` と `LANGUAGE_LAYOUT_IDS` を `patch` で差し替え（Windows だけの配列 1 行とその言語）、`win32` では一覧に出て初期値になり、`darwin` では一覧に出ず初期値が `us_tkl` になること
  - `test_welcome_layout_table_and_language_mappings_are_valid` の `estimate_layout_id` の確認は、その配列が使える OS ごとに行う
- `tests_ui/test_welcome_window.py`: 新しい引数に合わせ、選択肢の期待を `welcome_layouts(get_backend().platform_key)` から作る（先頭 2 件の確認は残す）。追加: Windows だけの配列を足した表に差し替え、`get_backend` の `platform_key` を `darwin` / `win32` とした窓で、選択肢と、その言語へ切り替えたときの `layout_var` を確かめる（backend 全体を Mock にせず、窓が引く `platform_key` だけを差し替える）
- `tests/test_i18n.py`: 同梱の全言語（`ja` を含む）で `menu.settings.language` が `Language` と一致する
- `tests/test_help_content.py`: 全言語で `title`・`text`・`items` の文字列が空・空白だけでない。判定を補助関数にし、本文の空欄と箇条書きの空欄をそれぞれ検出できることを小さなデータで確かめる

## 読むファイル

- `keyseq/presentation/welcome/welcome_result.py`・`__init__.py`・`welcome_window.py:1-35,150-165`
- `keyseq/infrastructure/os_backend/contracts.py:133-150`・`keyseq/presentation/controllers/config_io/import_os_adaptation.py:20-30`（`platform_key` の引き方の手本）
- `tests/test_first_launch.py`・`tests_ui/test_welcome_window.py:1-110`・`tests/test_i18n.py:194-250`・`tests/test_help_content.py:336-400`

## 含まない

- 配列・言語のデータの追加・`app.py`・macOS のキー名の解決・手順書と記録（task_02）

## 確認

- verifier（`.venv` の python）: `python -m compileall -q keyseq tests tests_ui` / `python -m unittest tests.test_first_launch tests.test_i18n tests.test_help_content` / `python -m unittest tests_ui.test_welcome_window tests_ui.test_first_launch_flow tests_ui.test_ui_language` が全 pass
- 全体: tests・tests_ui・smoke を順に流し、失敗が既知分だけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（今の表では両 OS とも挙動不変）。Windows だけの配列を実際に足すフェーズで Mac の Welcome を目視する。
