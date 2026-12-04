# idea_83_case_insensitive_child_path_collision.md

## 概要

**大文字小文字を区別しないファイルシステム（macOS の既定の APFS 等）で、`keymaps/X.json` と `keymaps/x.json` のように大文字小文字だけが違う 2 つの子が同じ実ファイルへ書かれうる。**
保存先の比較（`ConfigService.canonical_path`）は `normcase` に頼っており、macOS の `normcase` は大文字小文字を揃えない。
予約・採番・書き込み前の重複の検証で**実ファイルの同一性**を見るようにする。

## 起票経緯（2026-12-04）

phase 89 のフェーズ完了判定前の Codex 敵対的レビューの high 指摘。`canonical_path` の実装は phase 89 より前から同じ（`151c4585` で確認）で、nearby に限らない既存の問題のため、
ユーザー判断（2026-12-04「推奨どおり」）で phase 89 から分離した。

## 現状

- `keyseq/application/config_service/__init__.py:818-828` `canonical_path`: `normcase(normpath(abspath(...)))`。Windows では小文字化されるが macOS では変わらない。
- `keyseq/application/config_service/split_payloads.py` の予約（`_reserve_sources`）・使用済みの集合、`save_plan_execution.py` の `destination_duplicate` の照合はいずれもこの文字列で比べる。
- 例: 既存の子 `keymaps/X.json` を予約しても、新しいキーマップに `keymaps/x.json` が割り当てられ、子の保存ダイアログで上書きを選ぶと最終の検証も別パスとみなして両方を同じ実ファイルへ書く（構成セットには参照が 2 つ残り、中身は後に書いた方）。
- 正本: `data_schema/` §5.8（保存先の決定・書き込み前検証）。

## 提案（方向性・要設計）

- 案1: 比較用の正規形で大文字小文字も畳む（`casefold`）。大文字小文字を区別するボリューム（Linux・区別する APFS）では別ファイルを同一とみなす誤判定になる。
- 案2: 既存のファイルとの照合は `os.path.samefile` 等で実ファイルの同一性を見る。まだ無いファイルどうし（新しい子 2 つ）は案1 と同じ問題が残る。
- 案3: 採番時の衝突判定だけ大文字小文字を畳んで避ける（`x.json` を避けて `x_2.json` にする）。区別するボリュームでも害は名前が少し変わるだけ。
- 既存の照合箇所（予約・使用済み・書き込み前検証・元ファイルの保護）のどこへ効かせるかを決める。

## 想定スコープ

- 含む: application の保存先の比較・採番・書き込み前検証・テスト（大文字小文字だけが違う既存の子と新しい子）。
- 含まない: 書き込み前検証の対象の拡張（[idea_80](idea_80_save_destination_check_covers_all_writes.md)）。
- 仕様変更あり（§5.8 の比較の規定）。
