# phase.md

## フェーズ名

Import 時の OS への読み替え（import_os_adaptation）

## フェーズの目的

Windows で Export した構成セットを macOS で Import したとき（逆も）、修飾キーの名前と相対パスの区切りを今の OS に合わせて読み替えられるようにする。
**domain に読み替えの純関数（表・判定・結果の一覧）を新設し、両 backend の拒否の集合を domain へ寄せる（挙動不変）。application は Export の `source_os` と Import の判定・読み替えの入口、presentation は Import の流れの組み替え・確認・知らせ。単一 JSON（Import / Export）に任意の最上位キー `source_os` を足す（後方互換・分離保存の JSON は不変）。**

- 起票元: [idea_90](../../backlog/idea_90_import_os_adaptation.md)（ユーザー要望 2026-12-10）。
- 主入力（暫定仕様）: [73_import_os_adaptation.md](../../history/73_import_os_adaptation.md)（v0.4・ユーザー確定済 2026-12-10）。
- モード: **暫定仕様先行モード**（`features.md` §4.4・§4.8 / `key_input.md` §7.7・§7.9 / `data_schema.md` §5.2・§5.4・§5.11.6 に跨り、ユーザーと反復して詰めたため）。番号対応: phase 97 / 暫定 73 / decisions 97。

## 確定（ユーザー 2026-12-10）

確定事項の正は暫定仕様 73 §2。要点:

- 経路は Import だけ。Export に `source_os` を書き、Import で今の OS と違えば `askyesnocancel` で確認（はい = 読み替える / いいえ = そのまま読む / キャンセル）。
- 押す側（置換元・置換先・トリガー・切替 / 停止 / トグルキー）= 正本の既存の表。出力側 = hotkey は例外表 → 修飾キーの入れ替え・key_hold は入れ替えだけ（macOS → Windows の `ctrl` はそのまま）。
- 作った OS を推定したとき（`source_os` 無し / 同じで混在）は他方の OS の名前を含む値だけ読み替える。`source_os` の無い ctrl だけの古いファイルは確認が出ない（受容）。
- 相対パスは区切りだけ・絶対パスと相手の無いもの・重なり・文法エラーは残して一覧で知らせる。スクロール量は読み替えない。

## スコープ

### 含む

- 暫定仕様 73 §3〜§8 の実装とテスト・文言（`ja.json` / `en.json`）。
- フェーズ末の正本反映（§12）・暫定仕様 73 の凍結。

### 含まない（後送り）

- 暫定仕様 73 §11 のすべて（通常の読込での読み替え・スクロール量・レイアウトの id・例外表の編集・idea_91 ほか）。
- `data_schema.md` §5.3 `child_save_location` の Export のずれ（レビューで発見・別途）。

## このフェーズで読むファイル

1. `instructions/history/73_import_os_adaptation.md`（主入力・全体）
2. `instructions/common/spec_detail/key_input.md` §7.7・§7.9（キー名・拒否・hotkey の保存済みの値）
3. `instructions/common/spec_detail/data_schema.md` §5.2・§5.11.1・§5.11.6・§5.11.9（単一 JSON・アクション）
4. `keyseq/domain/config.py`（`normalize_key_name`・`resolve_hook_keys_individual`・正規化の流れ）・`keyseq/domain/hotkey.py`・`keyseq/domain/key_hold.py`
5. `keyseq/infrastructure/os_backend/contracts.py`・`windows/keyboard_backend.py`・`macos/keyboard_backend.py`（拒否の集合・`accepts_key_name`）
6. `keyseq/application/config_service/__init__.py`（`load`・`export_runtime_data`）
7. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（`import_config`・`export_config`）
8. `tests_ui/test_config_io_characterization_keymap_set_startup.py`（Import の特性テスト・822〜877 行付近）

## タスク

- task_01: domain の読み替えのモジュール（表・別名・拒否の集合・相手の無いキー・判定・キー名とパスの読み替え〔絶対パスの形の判定を含む〕の純関数と結果の一覧）+ 両 backend の拒否の集合を domain の参照へ + 単体テスト（暫定 73 §5・§6・§8）
- task_02: application（Export の `source_os` の書き込み・Import の `source_os` の読み取りと除去・判定と読み替えの入口）+ テスト（§3・§4）
- task_03: presentation（`import_config` の組み替え〔ローカルに読み、確認してから入れる〕・確認・結果の知らせ・文言）+ tests_ui（`tests_ui/test_config_io_characterization_keymap_set_startup.py` で `load_legacy_runtime_data` を差し替えている箇所〔757・798・806・822・852・877・894・906・1388 行付近〕の更新を含む）（§4・§7）
- task_04: 統合の確認（deep-reviewer + codex-reviewer）・正本反映（§12）・暫定 73 の凍結・codebase_map・decisions_archive/97・current.md・`instructions/history/README.md` の 73 を凍結に・idea_90 の INDEX_done・refactor_check・実機目視（Windows で Export → macOS で Import の往復を含む）・`/save_state` → `/save_handoff`

## レビュー方針

- 各タスク = `reviewer`。統合とフェーズ完了 = `deep-reviewer` + Codex（使えなければ報告して Claude 側のみ）。
- 固有の観点: 読み替えの規則が暫定 73 の表どおりか（特に非対称の `ctrl`・範囲「含む値だけ」・`target` の追従・重なり）/ 読み替えの無かった値が元の文字列のまま残るか / 通常の読込・起動時の読込が変わっていないか / backend の `accepts_key_name` の挙動が変わっていないか。
