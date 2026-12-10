# 暫定仕様 74: 構成セットの設定値を config.json へ移す（settings_out_of_keymap_set）

> 状態: **未凍結・v0.2・主入力**（v0.1 → 起票時 deep-reviewer「修正して採用」〔中 7・低 9〕を反映 = v0.2）。本書がこのフェーズの確定設計（フェーズ中は正本を直接改訂しない）。
> フェーズ末タスクで正本 `instructions/common/spec_detail/` へ昇格し本書を凍結する。
> 起票元: [idea_91](../backlog/idea_91_settings_out_of_keymap_set.md)（ユーザー要望 2026-12-10・外部キーレイアウトの扱いで気づいた）。

---

## §1 目的 / 背景

手元の環境・好みに依る設定が構成セット（keymap_set の JSON）に保存されているため、構成セットを切り替える・Import する・
サンプル設定に戻すたびに変わる。これを全体の設定 `config/config.json` へ移し、構成セットに左右されないようにする。

### 現状監査（2026-12-10）

- 構成セット本体の最上位キー（`keyseq/application/config_service/split_payloads.py:500-540` の `build_keymap_set_payload`）:
  `trigger_set_path`・`active_keymap_path`・`keymaps`・`select_before_run`・`hook_keys_individual`・`hook_stop_key`・`hook_toggle_key`・
  `hotkey_presets_individual`・`hotkey_presets_path`・`counter_starts`・**`keyboard_layout`・`keyboard_show_physical_key_labels`・
  `debug_jis_special_key_events`・`external_keyboard_layouts`**（ほかに `child_save_location`・`schema_version` 等）。
  読込は `split_loading.py:112-121・150-154`、runtime の正規化は `domain/config.py:43-49・304-322・465`（bool は `bool()` で読み替える）。
- 配列の選択（詳細表示・簡易表示のドロップダウン = `views/full_view/display_frame.py`・`views/compact_view/display_frame.py`。キーボードUIには選ぶ部品が無い）・
  外部配列の追加 / 削除は、runtime の値を変えたうえで**構成セットのファイルがあれば構成セットごと保存し、無ければ未保存にする**（`presentation/controllers/layout_controller.py:320-330・340-455`）。
  配列を変える前に押したままの入力を離す（`layout_controller.py:303・348`）。
- 設定メニュー「物理キー名を表示」は `views/menu_bar.py:125-131` の `_toggle_physical_labels`: 値を先に反映して未保存にし（`layout_controller.py:331-334`）、
  保存はメニューの処理として遅らせ、構成セットのパスが変わっていなければ構成セットごと保存する。
- 「サンプル設定に戻す」は配列の 3 キーだけ今の値を保つ（`config_io/keymap_set_io.py:425-434`・正本 `features.md` §4.6〔1083 行〕）。
  Welcome の「はじめる」は選んだ配列を runtime / サンプルへ入れる（`keymap_set_io.py:82-91`・`sample_install.py:59-70`・正本 `data_schema.md` §5.14〔948 行〕）。
  「空で始める」で保存せずに終えると次の起動は US TKL（`features.md` 1080 行・受容）。
- 「全トリガーを選んでから実行」（構成セットの `select_before_run`）は操作で構成セットを未保存にし、読込・新規作成・サンプル設定に戻す・Import で
  構成セットの値へ同期する（`features.md` §4.6「選んでから実行のチェック」1325-1327 行・`presentation/app.py:880・957`）。
- `debug_jis_special_key_events` は画面に無く JSON の手書きで使う計測用（`codebase_map.md` 934-935 行・`app.py:522`・`hook_controller.py:337・506`・`layout_controller.py:483`）。正本 spec_detail には記述が無い。
- `external_keyboard_layouts[].path` は Import の OS への読み替えの対象（`key_input.md` §7.10・396 行・`domain/os_adaptation/adapt.py:141-142`）と、未使用ファイルの整理の参照集合（`data_schema/5_08_09_orphan_sweep.md:41`・`reference_scan.py:140`）に出てくる。
- **全体の既定の供給**: 入口台帳 `data_schema/5_08_08_runtime_entry_points.md`（E1〜E5 = 注入 API `apply_global_defaults`・L1〜L3 = 通常読込〔split 読込〕が供給。全体既定を増やすときは台帳の全経路について要否を判断する）。
  `apply_global_defaults` を呼ぶのは `app.py:175`・`keymap_set_io.py:87・376・433`・`startup_io.py:40`。読込の経路（`keymap_set_io.py:313`・`:466`・`startup_io.py:27`）は呼ばない。
  **runtime を画面へ同期する `App._sync_control_vars_from_data`（`app.py:875`）は全入口が通る**（`keymap_set_io.py:97・445・504`・`app.py:976`）。
- **config.json の書き手**: 起動設定の書き出し経路 `write_startup`（`startup_io.py:43`・今の設定 `_startup_settings` にマージして書く・未知のキーも残す〔`startup_settings.py:6`〕・成功したときだけ `_startup_settings` を更新）と、
  **構成セットの保存**（`keymap_set_io.py:199-215` → `split_payloads.py:542-565` の `build_startup_payload` が `_startup_settings` を写して丸ごと書き直す）。
  → 値が残るのは `_startup_settings` が常に最新である場合だけ（正本 §5.4・§5.9.4 と同じ機構）。
- 全体設定の手本: 停止 / トグルキーの全体の既定（§5.9・`startup_io.py:69` の `write_global_hook_keys`）と `scroll_invert`（§5.4・`features.md` 1044-1049 行）。
- `scroll_invert` はすでに config.json にあり、本フェーズの対象外（ユーザー確認 2026-12-10）。

## §2 確定事項（ユーザー 2026-12-10）

- **移すキー = 5 つ**: `keyboard_layout`・`external_keyboard_layouts`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events`・
  `select_before_run`（構成セット全体の「全トリガーを選んでから実行」。トリガーごとの `select_before_run` は出力シーケンス側に残す）。
- **持ち方 = config.json へ完全に移す**（全体の既定 + 構成セットの個別指定の 2 段にはしない）。構成セットには書かなくなる。
- **既存の構成セット・Export に書かれた値は常に無視する**（初回の引き継ぎもしない）。更新直後は既定（US TKL・外部配列なし・物理キー名を出さない・
  選んでから実行 OFF）に戻り、外部配列は登録し直す（受容）。
- 停止 / トグルキーとプリセットの 2 段（§5.9・§5.10）は変えない。

## §3 config.json のキーと値の規則

キー名は構成セットのときと同じ名前を使う（§8 Q1）。**値ごとに判定し、不正・欠けていればその値だけ既定**（エラー表示なし・ファイルは書き換えない）。
config.json が無い / 読めないときも既定。**bool の判定は `scroll_invert` と同じ厳密な判定に変える**（今の構成セットの読込は `bool()` で `1`・`"yes"` も true にするが、config.json では bool 以外を false）。

| キー | 形 | 既定 | 不正の扱い |
| --- | --- | --- | --- |
| `keyboard_layout` | 文字列（レイアウトの id） | `us_tkl` | 文字列でない・空 → 既定。登録されていない id → 今の規則どおり既定のレイアウトへ落とす（`get_fallback_keyboard_layout_id`）。落とした値は書き戻さない |
| `external_keyboard_layouts` | 配列（要素は `{"path": <str>}`。文字列の要素も `path` として受ける） | `[]` | 配列でない → 空。要素は §5.5 と同じ（dict でも文字列でもない要素・`path` が空の要素は除く）。パスは `config_root` 基準の相対か絶対（§5.7・登録の規則は今のまま） |
| `keyboard_show_physical_key_labels` | bool | false | bool 以外 → false |
| `debug_jis_special_key_events` | bool | false | bool 以外 → false。**アプリは書かない**（手で書く値。`write_startup`・構成セットの保存は読んだ値をそのまま残す） |
| `select_before_run` | bool | false | bool 以外 → false（今の `is True` の判定と同じ） |

- **正は `_startup_settings`（起動時に読んだ config.json のメモリ上の写し）**。runtime（画面のデータ）にも同名のキーで載せる（読む側のコードを変えないため）が、
  runtime だけを書き換えて `_startup_settings` / config.json へ書かない経路を作らない（§5.9.4 と同じ機構。構成セットの保存が `_startup_settings` を写して書き直すため）。
- 書き込みは `write_startup` を通す（成功したときだけ `_startup_settings` が変わる）。config.json の書き込みの契機（§5.4 の一覧）に §5 の契機を足す。

## §4 読み込みと適用

- **適用点は 1 つ**: runtime を画面へ同期する直前（`App._sync_control_vars_from_data` の先頭）で、application の API（例: `ConfigService` の `apply_environment_settings(data, startup_settings)`）を呼び、
  **`_startup_settings` の 5 つの値で runtime を上書きする**。全入口がここを通るので、入口ごとの規定は要らない:
  入口台帳 §5.8.8 の E1（App 初期化）〜 E5（Import）・L1（構成セットの読込・読み込み履歴からの読込）・L2（起動時に読む構成セットの指定 = `set_startup_keymap_set`）・L3（起動時の読込）、
  新規作成・サンプル設定に戻す・Welcome の空で始める / サンプル入りで始める。**ファイルの値（構成セット・Import した JSON）は読まない**。
  - 合わせて split 読込（`split_loading.py:112-121・150-154`）と runtime の正規化（`domain/config.py`）で構成セットの 5 つの値を読むのをやめる（runtime の既定を置くのはよい）。
  - 「サンプル設定に戻す」で配列の 3 キーを保っていた特別扱い（`keymap_set_io.py:425-434`）は削除する（適用点で同じ結果になる）。
  - 入口台帳 §5.8.8 には「本 5 キーは注入 API・通常読込ではなく適用点で供給」の行を足す（正本反映）。
- **起動**: `_startup_settings` は App の初期データの組み立て（`app.py:174-175`）より前に読まれているので、E1 の時点から 5 つの値が入る（`debug_jis_special_key_events` を読む `app.py:522` より前。実装時に順序を確かめる）。
- **Welcome の「はじめる」**（初回）: 選んだ配列を `_prepare_first_launch` の時点で `_startup_settings` に入れ（`ui_language` と同じ扱い・`app.py:432・444`）、
  `_finish_first_launch` の `write_startup`（`app.py:457-460`）1 回で書く。JIS なら `keyboard_layout` = jis.json の id・`external_keyboard_layouts` に `user/keylayout/jis.json`。
  サンプル入り・空のどちらでも同じ。`install_sample` / `start_empty` の引数 `layout_id` / `external_layout_path` は構成セット・runtime へ入れない（`_startup_settings` へ回す）。
  → 「空で始める」で保存せずに終えても次の起動は選んだ配列になる（今の受容を解消）。書き込みに失敗したら今の失敗の知らせを出し、その起動中は選んだ配列で動く（メモリに入っているため）。
- **サンプルの中身**（§5.14）から `keyboard_layout` を外す（JIS の `external_keyboard_layouts` の登録もサンプルではなく config.json）。

## §5 書き込み（操作したとき）

| 操作 | 書くキー |
| --- | --- |
| 配列のドロップダウンで選ぶ（詳細表示・簡易表示） | `keyboard_layout` |
| 外部配列の追加 | `external_keyboard_layouts`（選んだ配列が変われば `keyboard_layout` も） |
| 外部配列の削除 | `external_keyboard_layouts`・選んでいた配列を消したら `keyboard_layout`（代わりの配列）も |
| 設定メニュー「物理キー名を表示」 | `keyboard_show_physical_key_labels` |
| 「全トリガーを選んでから実行」（詳細表示・簡易表示のフック欄） | `select_before_run` |

- どれも**構成セットを保存しない・未保存にしない**（`persist_keyboard_layout_selection` の構成セットの保存と、`set_dirty(True)`〔`layout_controller.py:322・334`・`app.py:957` の未保存化〕をやめる）。グローバル設定（`scroll_invert` と同じ）。
- **比較相手は `_startup_settings` の値（§3 で正規化したもの）**。同じなら書かない。1 つの操作で変わったキーは 1 回の書き込みにまとめる。
  （登録の無い id から既定へ落ちている状態で US TKL を選べば、`_startup_settings` の古い id と違うので書く。）
- **書き込みに失敗したら操作の前の値へ戻す**（runtime・画面〔チェック・ドロップダウン・レイアウトの一覧の作り直し〕とも）。知らせは `write_startup` のエラー表示。
  追加の失敗は登録しない / 削除の失敗は一覧に残す。**押したままの入力の解放は戻さない**（受容）。
- **物理キー名を表示**は `scroll_invert` と同じく保存をメニューの処理として遅らせ（`menu_commands.defer`・`features.md` §4.8）、書く値は保存を実行した時点のチェック。
  構成セットのパスが変わっていない場合だけ保存するガード（`menu_bar.py:126-130`）は外す。
- 受容: 同じ設定フォルダで 2 つ起動すると片方の書き込みがもう片方の値を消すことがある（[idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)・config.json の全設定に共通）。

## §6 構成セット・Export から外す

- **構成セットの保存は 5 つのキーを書かない**（`build_keymap_set_payload`）。
- **Export（単一 JSON）も書かない**: runtime を保存用に整える `_sanitize_runtime_for_storage`（`config_service/__init__.py:197・612`）で外す。
  ここは旧形式の写し（`save_plan_execution.py:260` の `keep_legacy_copy`）と共用なので、**旧形式の写しにも出さない**。
- 読込（split・単一 JSON の Import・読み込み履歴）は、ファイルにこれらのキーがあっても**使わない**（§4 の適用点で上書き）。
  キーを持つ既存の構成セットは、次に保存したときキーが消える（保存の要否の判定〔dirty〕は変えない）。
- 後方互換（§5.1）: 正本 §5.1 の既存の例外「生成停止」（`data_schema.md:11-15`）に当てはめ、「恒久的に生成を止めているキーは無い」の文を更新する。
  **読まなくなる点だけが意味の変更**（ユーザー判断 2026-12-10）。旧ビルドで新しい構成セットを開くとキーが無いので既定で動き、旧ビルドで保存し直すとキーが戻る（新ビルドは読まないので無害・受容）。
- **Import の OS への読み替え**（`key_input.md` §7.10）: `external_keyboard_layouts[].path` を対象から外す。**最小差分 = `load_import_candidate` で 5 つのキーを落とす**
  （判定・読み替え・件数・一覧に出ない。`adapt.py:141-142` は他の経路から呼ばれないなら削除してよい・実装時に判断）。`source_os` の推定は今も path を使わないので変わらない。`file_line` の `path` の規則は変えない。
- **未使用ファイルの整理の参照集合**（§5.8.9）: 走査した構成セットに残る旧い `external_keyboard_layouts` は引き続き参照に数える（§8 Q3）。
  config.json の外部配列は足さない（整理の候補は既定 4 フォルダの直下だけで配列 JSON は候補にならず、足しても結果が同じ・より単純な側）。

## §7 画面

- 見た目・文言は変えない。「全トリガーを選んでから実行」のチェックは今の位置のまま（個別指定チェック「フックキーをこの構成セット専用にする」の下）。
  全体の設定になるが、文言は「全トリガー」でそのまま意味が通るため変えない。
- 新しい文言は無い（書き込み失敗は今の config.json の書き込み失敗の知らせを使う）。

## §8 確認事項（ユーザー判断）

- **Q1 キー名**: config.json でも構成セットと同じ名前（`keyboard_layout` 等）を使う。提案 = そのまま（読む側のコード・手で書く `debug_jis_special_key_events` の知識をそのまま使える）。
- **Q2 書き込み失敗**: 操作の前の値へ戻す（Welcome だけはその起動中は選んだ配列で動く）。提案 = この形（`scroll_invert` と同じ。Welcome は戻す先が無いため）。
- **Q3 整理の参照**: 構成セットに残る旧い `external_keyboard_layouts` を参照に数え続け、config.json の外部配列は足さない。提案 = この形（どちらも結果に影響しない。今のコードを触らない側）。

## §9 受け入れ条件（ドラフト）

1. 5 つのキーが config.json に読み書きされ、不正値は値ごとに既定になる（bool は厳密）（§3）。
2. 配列の選択・外部配列の追加 / 削除・物理キー名の表示・全トリガーを選んでから実行の操作で config.json だけが書かれ、構成セットは保存も未保存化もされない（§5）。
3. 書き込みに失敗すると操作の前の値に戻る（§5）。
4. 入口台帳の全経路（App 初期化・新規作成・サンプル設定に戻す・Import・構成セットの読込・読み込み履歴・起動時に読む構成セットの指定・起動時の読込・Welcome）で 5 つの値は `_startup_settings` の値になる（§4）。
5. 構成セットの保存・Export・旧形式の写しに 5 つのキーが出ない。キーを持つ既存のファイルを読んでも値は使われない（§6）。
6. Welcome で選んだ配列が config.json に入り、空で始めて保存せずに終えても次の起動はその配列（§4）。
7. Import の OS への読み替えが `external_keyboard_layouts` を扱わない（§6）。
8. 構成セットの保存で config.json が書き直されても 5 つの値（手書きの `debug_jis_special_key_events` を含む）が残る（§3）。
9. tests / tests_ui は既知の失敗（tests 39・tests_ui 2）以外 pass。

## §10 スコープ外

- 停止 / トグルキー・プリセットの 2 段（§5.9・§5.10）の見直し。
- 既存の構成セットの値の引き継ぎ・移行（§2 で不要と確定）。
- 外部配列 JSON の置き場・相対パスの基準の変更（今の §5.7・`config_root` 基準のまま）。
- 未使用ファイルの整理の参照集合の変更（§6）。
- 複数起動時の config.json の上書き（idea_70）。レイアウトの配列の種類（idea_72）。

## §11 正本反映（フェーズ末昇格・予定）

- `data_schema.md`: §5.1（「生成停止」の例外の文の更新）・§5.3（構成セットの最上位キーから 5 つを外す）・§5.4（config.json の新しいキー・書き込みの契機・Import の行）・
  §5.5（`external_keyboard_layouts[]` の正規化を config.json の規則として）・§5.14（サンプルの中身）・`data_schema/5_08_08_runtime_entry_points.md`（入口台帳に適用点の行）。
- `features.md`: §4.2.11 / §4.6「選んでから実行のチェック」（全体の設定・未保存にしない）・§4.6 キーボード配列・物理キー名の表示（メニューの遅延・失敗の戻し）・Welcome（「空で始める」の受容の解消）・「サンプル設定に戻す」（特別扱いの削除）。
- `key_input.md` §7.10（対象から外部配列を外す）。
- `codebase_map.md`（5 つの値の置き場と適用点・`debug_jis_special_key_events`・layout_controller の書き込み先）。
- 実装（見込み）: domain `config.py` / application `config_service`（`split_payloads`・`split_loading`・`sample_install`・`_sanitize_runtime_for_storage`・`import_adaptation`・適用の API）/
  presentation `app.py`（適用点・Welcome・選んでから実行）・`layout_controller`・`menu_bar`・`startup_io`・`keymap_set_io`。
  テストの期待値の変更あり（`tests/test_sample_install.py`・`test_config_service*`・`test_os_adaptation_*`・`test_menu_bar_deferral.py`・`test_layout_controller_*`・`test_app_control_sync.py` 等・レビューの見込み・実装時に確認）。
  → タスク分割では「量が多い」の目安に当たる見込み（`codex-delegating-implementer`）。

## 関連

- [idea_91](../backlog/idea_91_settings_out_of_keymap_set.md) / [idea_90](../backlog/idea_90_import_os_adaptation.md)（phase 97・Import の OS への読み替え）/ [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md) / [idea_72](../backlog/idea_72_layout_physical_type_field.md)
- 正本: `data_schema.md` §5.1・§5.3・§5.4・§5.5・§5.9・§5.14・§5.8.8・§5.8.9 / `features.md` §4.2.11・§4.6・§4.8 / `key_input.md` §7.10
