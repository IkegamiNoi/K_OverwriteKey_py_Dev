# phase.md

## フェーズ名

Windows のキー名を入力配列の言語に依らず揃える（windows_key_names_locale_independent）

## フェーズの目的

Windows で、記録したキーの名前とフックの名前が一致せず反応しないキーを直す。① Scroll Lock / Num Lock 等の記録の名前、② ドイツ語・フランス語等の入力配列で、フックの特殊キー・修飾キーの名前が入力配列の言語になる件。
**Windows の backend（infrastructure）でフックの名前を揃え、記録は `resolve_input_key_name` の Windows の経路だけを変える。macOS・出力側の記録・送信・JSON スキーマは変えない。**

- 起票元: idea_45 の Windows 側（ユーザー 2026-12-21「両方を直す」）。
- 主入力（暫定仕様）: [83_windows_key_names_locale_independent.md](../../history/83_windows_key_names_locale_independent.md)（v0.4・ユーザー確定済）
- モード: **暫定仕様先行モード**。番号対応: phase 118 / 暫定 83 / decisions 118。

## 確定（ユーザー 2026-12-21）

- ①・② の両方を直す。
- 暫定 83 §6 の確認事項 1〜4 は推奨どおり（起動の後の入力配列の切替は扱わない / 記録の変更は入力側だけ / 手で書いた言語の名前は読み替えない / 左右の Windows キーの記録は変えない）。

## スコープ

### 含む

- フックの名前の置き換え（暫定 83 §3: 表・逆引きの表を登録の前に作る・複製を渡す・`alt gr` と表に無いキーは今のまま）
- 記録の名前（暫定 83 §4: `Scroll_Lock` / `Num_Lock` / `App`・`TkKeyTranslator` に入口を 1 つ足す）
- テスト・正本反映（`key_input.md` §7.1・§7.4）

### 含まない（後送り）

- 暫定 83 §8（AltGr の文字・デッドキー・出力側の名前・起動後の入力配列の切替・手書きの言語名の読み替え・左右の Windows キーの記録・macOS）

## このフェーズで読むファイル

1. `instructions/history/83_windows_key_names_locale_independent.md`（主入力・全体）
2. `instructions/common/spec_detail/key_input.md:5-16`（§7.1）・`147-165`（§7.4）
3. `keyseq/infrastructure/os_backend/windows/keyboard_backend.py`（`register_global_hook` 周辺 150-175）
4. （worktree から見て本体リポジトリの）`../../../.venv/Lib/site-packages/keyboard/_winkeyboard.py:351-412`（`get_event_names`・`_setup_name_tables`）・`498-529`（`process_key`）・`keyboard/_keyboard_event.py`
5. `keyseq/infrastructure/os_backend/contracts.py:114-118`（`TkKeyTranslator`）・`windows/tk_key_translator.py`・`windows/backend.py:105-120`・`macos/tk_key_translator.py`
6. `keyseq/presentation/tk_keys.py:26-45`（`resolve_input_key_name`）
7. テスト: `tests/test_tk_keys.py`・`tests/test_os_backend_contracts.py`・`tests/test_macos_tk_key_translator.py`・Windows の keyboard backend のテスト
8. `instructions/common/rules_detail/pitfalls/testing.md`

## タスク

- task_01: フックの名前の置き換え（暫定 83 §3・Windows の backend とテスト）。修正箇所が `windows/` に閉じるため `codex-implementer`
- task_02: 記録の名前（暫定 83 §4・`TkKeyTranslator` の契約・両 OS の translator・`resolve_input_key_name` とテスト）。両 OS の backend にまたがるため `codex-delegating-implementer`（`agent_selection.md` の量の目安）
- task_03: 締め（正本反映: 暫定 83 を `key_input.md` §7.1・§7.4 へ昇格して凍結・Windows の全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/118_windows_key_names_locale_independent.md`・`decisions.md`「アーカイブ索引」・`current.md`・`history/README.md`・`codebase_map.md`・idea_45 の INDEX の状態・`/refactor_check`・`/save_state` → `/save_handoff`。実機目視〔Windows: Scroll Lock のトリガー / ドイツ語の入力配列で起動して ←・Insert・右 Ctrl〕はユーザーへ依頼する）
- task_03a: 完了判定レビューの指摘の修正（Print Screen の走査コード 0x37・走査コード 0 の項を作らない・表を最初の登録で 1 回だけ作る・テストの補強。ユーザー判断 2026-12-21）。`codex-implementer`

## レビュー方針

- 表の名前が今の JIS / US の名前と同じで、JIS / US の照合の結果が変わらないこと（`alt gr`・テンキー・レイアウトの `scan_code` の優先を含む）
- 逆引きの表が拡張ビット付きで作られ、フックの登録より前にでき、同じ組の 2 キーを入れないこと
- 元のイベントを書き換えず複製を渡すこと・失敗時は今の挙動に戻ること
- 記録の変更が `normalize_tk_keysym`（出力側）と macOS に漏れないこと
- keyboard の内部への依存が Windows の backend に閉じていること
