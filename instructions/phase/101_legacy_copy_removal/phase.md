# phase.md

## フェーズ名

旧形式の写しを残す引数の削除（legacy_copy_removal）

## フェーズの目的

構成セットの保存で旧形式の単一 JSON の写しも書き出す経路（`keep_legacy_copy` / `legacy_path`）を削除する。本番の呼び出しは常に「書かない」で、phase 100 で残件にしたもの。
**application と presentation の呼び出し 1 か所・挙動不変・JSON スキーマ変更なし。** 正本は写しに触れている 2 か所の文言だけを直す。

- 起票元: ユーザー判断（2026-12-11「消す」・phase 100 の残件）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**。番号対応: phase 101 / 暫定なし / decisions 101。

## 確定（ユーザー 2026-12-11）

- 引数・写しの書き込み・専用のテストを消し、正本 `data_schema.md` §5.1・§5.2 から写しへの言及を外す（起票と同時に反映済み）。

## スコープ

### 含む

- `keep_legacy_copy` / `legacy_path` / `sanitized_legacy` と、それだけが使う `_default_legacy_config_path`・`LEGACY_CONFIG_RELATIVE_PATH`・`resolve_startup_relative_path`
- テスト・`codebase_map.md`・`deferred_tasks.md` の追従

### 含まない

- 旧形式の**読込**（単一 JSON の Import・構成セットの `trigger_set_path` の移行 = `INTERNAL_LEGACY_TRIGGER_SET`・`split_loading.py` の同名の変数 `legacy_path`）
- Export が使う `_sanitize_runtime_for_storage`
- `config.json` に残った古い `config_path` を保存時に外す処理（`build_startup_payload` の `payload.pop("config_path", None)`）

## タスク

1. task_01: 経路の削除・フェーズの締め（記録）

## レビュー方針

- 同名の別物（旧形式の読込・移行）に触れていないこと
- 値の受け渡しの両側（引数の定義・渡す側・組み立てる側）が揃っていること（phase 100 の直し漏れと同じ型を疑う）
