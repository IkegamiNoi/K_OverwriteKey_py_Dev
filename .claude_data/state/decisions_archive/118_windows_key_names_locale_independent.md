# decisions_archive: phase 118 Windows のキー名を入力配列の言語に依らず揃える

暫定仕様先行モード（暫定 [83](../../../instructions/history/83_windows_key_names_locale_independent.md)・最終 v0.4・凍結）・infrastructure の `os_backend`（`windows/keyboard_backend.py`・`contracts.py` の `TkKeyTranslator`・`{windows,macos}/tk_key_translator.py`・`windows/backend.py`）+ presentation（`tk_keys.py` の `resolve_input_key_name`）+ テスト・設定のスキーマは不変・起票元 = [idea_45](../../../instructions/backlog/idea_45_tk_key_capture_symbol_names.md) の Windows 側。
正本 = `key_input.md` §7.1「入力配列の言語に依らない名前」・「左右の修飾キーの名前」・§7.4「Windows の Lock キー等」と受容の行。

要点: keyboard は文字を出さないキーの名前を入力配列の言語のキー名から付ける（ドイツ語で Insert = `einfg` 等）。Windows の backend が最初のフックの登録前に (走査コード, keyboard の名前) → JIS / US の名前 の逆引きの表を 1 回だけ作り、`name` だけ替えた複製をアプリへ渡す。記録側は Windows の Tk の `Scroll_Lock` / `Num_Lock` / `App` をフックと同じ `scroll lock` / `num lock` / `menu` にする（`TkKeyTranslator.input_key_name`）。

## 判断と経緯

### 【起票】（2026-12-21）
- Windows の全体テスト（phase 104〜117 の分）で見つかった phase 117 の退行 2 件を先に直した（phase 117 task_03）。
- 合成のキー入力で実測（JIS・US・ドイツ語・フランス語の入力配列を一時的に追加・ユーザー許可・終了後に JIS だけへ戻した）: JIS の不一致は Scroll Lock / Num Lock だけ。言語の入力配列では修飾キー・矢印・Insert 等の名前が言語のキー名になる。AltGr・デッドキーは合成では測れない。
- ユーザー判断「両方を直す」（記録の名前とフックの名前）。起票時 deep-reviewer = 修正要（右 Ctrl / 右 Alt の衝突・イベントの複製・出力側への漏れ 等）→ v0.2。Codex 敵対的 = needs-attention（拡張キーは keyboard の名前の表に初回の打鍵まで入らない・手書きの言語の名前・登録中の競合）→ v0.3 で「`get_event_names` を拡張ビットつきで呼んで登録前に作る」に変更。§6 の確認事項はユーザー「推奨どおり確定」→ v0.4。

### 【task_01】（2026-12-21・`codex-implementer`）
- Codex は `get_event_names`（generator）を list として扱い、表が黙って空になっていた → メインが `list(...)` で受け、テストの偽物も generator にした。
- reviewer = 修正要（名前が同じなら元のイベントを渡す・`(-vk, None)` は全行・テスト 5 点）→ 再委任 → 再レビュー = 新テスト 1 件の修正要 → メインが直した。既存の契約テスト `test_os_backend_contracts` の「元の callback で `keyboard.hook`」の期待値を包んだ callback へ変更。

### 【task_02】（2026-12-21・`codex-delegating-implementer`・Sol medium・**サブエージェントは使われなかった**）
- reviewer = 完了可（参考: `keycode` が無い / 0 の経路には効かない = 正本に記載）。tests_ui の偽の translator 3 か所が新しい入口を持たず errors 9 → メインが足した。

### 【task_03 完了判定・task_03a】（2026-12-21）
- deep-reviewer = 完了可（条件あり）。Codex 敵対的 = needs-attention（medium 2 件）。メインが実測で裏取り: Print Screen の物理キーは走査コード `0x37`（拡張）で届き、表の `0x54`（`MapVirtualKeyExW`）と合わない / JIS の Caps Lock は走査コード 0 で項が引かれない / keyboard の名前の解決はモジュール共通のバッファ（`_winkeyboard.py:348-350`）を使い、登録のたびの表の構築が受信と重なり得る（推論・未再現）。
- ユーザー判断「推奨どおり直す」: Print Screen に `0x37` を足す・走査コード 0 の項を作らない・表は最初の登録で 1 回だけ作って保持 = task_03a（`codex-implementer`）/ 走査コード 0 の合成入力で JIS でも表の名前になる件 = 受容（正本に記載）/ テストの補強（拡張ビットで左右の Ctrl・置き換えで `scan_code` と `is_keypad` が残る）= 反映 / 契約 `contracts.py` への注記・フランス語のテスト = 保留。正本の文の食い違い 2 か所（deep 指摘 7・8）はメインが直した。
- task_03a: Codex が偽の `MapVirtualKeyExW` を変えて既存テストのイベントの走査コードと合わなくなり 1 件失敗・レイアウト優先のテストが送信側の `resolve_send` を呼ぶ誤り → メインが直した。
- task_03a の reviewer = 完了可（参考: Print Screen のテストの「テンキー `*` 不変」は弱い・受け入れ条件 2 は置き換えで `scan_code` / `is_keypad` が残ることで担保し、解決の関数を通した確認はしていない）。全体テスト（Windows・2026-12-21）: tests 2765・failures 既知 39 / tests_ui 1775・failures 既知 2 / smoke OK。task_01〜03a の前の統合（task_02 の後）も同じく既知のみ。

- 【/refactor_check】**不要**（計測は verifier・PHASE_BASE = 209f61ca・`keyseq/` 6 ファイル +86 / -1。M1 = 最大 352 行 / M2・M4・M5 = 該当なし / M3・M6 = 境界: `_HOOK_KEY_NAMES` と送信の `_EXTENDED_KEYS` は VK が重なる 2 つの表〔用途が違う・3 つ目なし〕→ 別タスク化候補に記録）

## 残件

- 実機目視（Windows・ユーザー 2026-12-21）: **Scroll Lock のトリガー = OK** / ドイツ語の入力配列で **← と Insert = OK** / **右 Ctrl = 反応しない** / Print Screen = Windows の画面キャプチャに先に取られて記録できず未確認。
  - 右 Ctrl: **仕様どおり**（目視の依頼が誤り）。単キーの記録の入口 5 か所は修飾キー単独を記録しない（`trigger_dialog.py:133-138` 等の `is_modifier_key`・修飾キーの集合 `domain/key_hold.py:15` は `right ctrl` を含む）。フック側はドイツ語の配列でも `right ctrl` に置き換わることをメインが実測（ドイツ語の配列をスレッドに読み込み `get_event_names(0x1D, 0xA3, 1)` = `strg-rechts` → 逆引きの表 `(29, 'strg-rechts') → right ctrl`）。ユーザー判断「phase 119 で直す」は、この訂正を受けて**取り下げ**（2026-12-21・phase 119 は未使用のまま次の採番に使う）。
- 受容: 起動後の入力配列の言語の切り替え・JSON に手で書いた言語の名前・走査コード 0 の合成入力・左右の Windows キー（記録は `windows`）・AltGr / デッドキー（測れていない）。
