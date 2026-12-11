# 暫定仕様 74: 構成セットの設定値を config.json へ移す（settings_out_of_keymap_set）

> 状態: **凍結（2026-12-11・正本反映済）**。正本が最新。本書は経緯記録として凍結（最終 v0.4・phase 98 の主入力。v0.2 = 起票時 deep-reviewer の反映 / v0.3 = §8 Q1〜Q3 ユーザー確定 / v0.4 = 敵対的レビュー〔Codex〕の採否の反映でユーザー確定）。
> 正本: `data_schema.md` §5.4（規則の本体）・§5.1〜§5.3・§5.5・§5.9.1・§5.14・§5.8.8 / §5.8.9・`features.md` §4.2.11・§4.4・§4.6「キーボード配列などの設定の保存」・§4.8・`key_input.md` §7.10。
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
- **Q1 キー名** = config.json でも構成セットと同じ名前（`keyboard_layout` 等）。
- **Q2 書き込み失敗** = 操作の前の値へ戻す（Welcome だけはその起動中は選んだ配列で動く・§4 / §5）。
- **Q3 整理の参照** = 今のまま（構成セットに残る旧い `external_keyboard_layouts` を数え続け、config.json の外部配列は足さない・§6）。敵対的レビュー ⑥ の後も今のまま（受容・§6 の既知の制約）。
- **敵対的レビューの採否**（2026-12-10）: ① 保存の戻り値で値が既定に戻らない（runtime の正規化は変えない・§4）/ ② 適用は App.data に新しい runtime を入れるとき（§4）/ ③ 書いてから当てる（§5）/ ④ 物理キー名は切り替えた時点の値（§5）= 反映。⑤ Welcome の失敗後の別の保存で配列も保存される = 受容（§4）。

## §3 config.json のキーと値の規則

キー名は構成セットのときと同じ名前を使う（§2 Q1）。**値ごとに判定し、不正・欠けていればその値だけ既定**（エラー表示なし・ファイルは書き換えない）。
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

- **適用 = `App.data` に新しい runtime を入れるとき**（その値を他が読む前に）: application の API（例: `ConfigService` の `apply_environment_settings(data, startup_settings)`）で
  **`_startup_settings` の 5 つの値で runtime を上書きしてから**入れる。実装は `App.data` への代入の 1 か所（例: `data` を property にし setter で適用する）にまとめ、入口ごとに書かない（推奨）。
  対象の入口 = 入口台帳 §5.8.8 の E1（App 初期化）〜 E5（Import）・L1（構成セットの読込・読み込み履歴からの読込）・L2（起動時に読む構成セットの指定 = `set_startup_keymap_set`）・L3（起動時の読込）、
  新規作成・サンプル設定に戻す・Welcome の空で始める / サンプル入りで始める、**構成セットの保存が返す runtime**（`keymap_set_io.py:199` で `App.data` に入れる）。**ファイルの値（構成セット・Import した JSON）は読まない**。
  - 起動時に読む構成セットの指定（`keymap_set_io.py:465-481`）は `App.data` を差し替えた後に config.json を書き、失敗の知らせ（フックを止めて再開する）を出してから画面へ同期する。
    差し替えの時点で 5 つの値は入っているので、知らせの間にフックが新しいデータを読んでも 5 つの値は正しい（配列は構成セットで変わらなくなるので一覧の作り直しも不要）。それ以外の値（停止 / トグルキー等）の順序は本フェーズで変えない。
  - **ファイルを読む側だけ** 5 つのキーを読まない: split 読込（`split_loading.py:112-121・150-154`）・Import の読込（`load_import_candidate`・§6）。
    **runtime の正規化（`domain/config.py:304-322・465`）は変えない**（保存の正規化を通った runtime が値を保つため。値は `_startup_settings` 由来で正規化済み）。
  - 「サンプル設定に戻す」で配列の 3 キーを保っていた特別扱い（`keymap_set_io.py:425-434`）は削除する（適用で同じ結果になる）。
  - 入口台帳 §5.8.8 には「本 5 キーは注入 API・通常読込ではなく `App.data` に入れるときに供給」の行を足す（正本反映）。
- **起動**: `_startup_settings` は App の初期データの組み立て（`app.py:174-175`）より前に読まれ、E1 の代入で 5 つの値が入る。画面の変数（`UiVars`・`app.py:179`）はその後に作られるので最初から正しい値を持つ（`debug_jis_special_key_events` を読む `app.py:522` もその後。実装時に順序を確かめる）。
- **Welcome の「はじめる」**（初回）: 選んだ配列を `_prepare_first_launch` の時点で `_startup_settings` に入れ（`ui_language` と同じ扱い・`app.py:432・444`）、
  `_finish_first_launch` の `write_startup`（`app.py:457-460`）1 回で書く。JIS なら `keyboard_layout` = jis.json の id・`external_keyboard_layouts` に `user/keylayout/jis.json`。
  サンプル入り・空のどちらでも同じ。`install_sample` / `start_empty` の引数 `layout_id` / `external_layout_path` は構成セット・runtime へ入れない（`_startup_settings` へ回す）。
  → 「空で始める」で保存せずに終えても次の起動は選んだ配列になる（今の受容を解消）。書き込みに失敗したら今の失敗の知らせを出し、その起動中は選んだ配列で動く（メモリに入っているため）。
  受容: 失敗の後に別の設定（フォント等）の書き込みや構成セットの保存が成功すると、配列も一緒に config.json に入る（`ui_language` と同じ・敵対的レビュー ⑤）。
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
- **書いてから当てる**: 操作で決まる新しい値（選んだ id・登録の一覧）を先に組み立てて config.json に書き、**成功してから** `_startup_settings`・runtime・選んでいるレイアウト（一覧の作り直し・押したままの入力の解放を含む）に当てる。
  **失敗したら当てない**（runtime・レイアウトは操作の前のまま）。画面の部品（ドロップダウンの表示・チェック）だけ操作の前の値へ戻す。知らせは `write_startup` のエラー表示（その間にフックが動いても前の値のまま）。
  追加の失敗は登録しない / 削除の失敗は一覧に残す。外部配列の追加はファイルを読んで検証してから書く（今の `load_layout_from_json` の検証は書く前のまま）。
- **物理キー名を表示**は保存をメニューの処理として遅らせる（`menu_commands.defer`・`features.md` §4.8）。**書く値は切り替えた時点のチェックの値**（遅らせた処理に渡す。`scroll_invert` の「保存を実行した時点」とは違う）。
  成功したらその値を `_startup_settings`・runtime・キーボードUIに当て、チェックもその値にする。失敗したらチェックを保存済みの値へ戻す。
  → macOS のメニューの待ち行列で、先に並んだ構成セットの読込がチェックを保存済みの値へ同期しても、後の保存は切り替えた値を書く（敵対的レビュー ④）。
  構成セットのパスが変わっていない場合だけ保存するガード（`menu_bar.py:126-130`）は外す。切り替えてから保存までの間、キーボードUIの表示は前の値のまま（受容）。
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
- **未使用ファイルの整理の参照集合**（§5.8.9）: 走査した構成セットに残る旧い `external_keyboard_layouts` は引き続き参照に数える（§2 Q3）。config.json の外部配列は足さない。
  **既知の制約（受容・敵対的レビュー ⑥）**: 配列 JSON を整理の候補フォルダ（既定 4 フォルダの直下）に置き、その中身が候補の形の検査も通る（例: `user/sequences` に置いて `actions` も持つ）と、
  どの構成セットからも参照されなくなった後、登録中でも退避されうる（次の起動で既定の配列に落ちる）。普通の置き場（`user/keylayout/`）では起きない。

## §7 画面

- 見た目・文言は変えない。「全トリガーを選んでから実行」のチェックは今の位置のまま（個別指定チェック「フックキーをこの構成セット専用にする」の下）。
  全体の設定になるが、文言は「全トリガー」でそのまま意味が通るため変えない。
- 新しい文言は無い（書き込み失敗は今の config.json の書き込み失敗の知らせを使う）。

## §8 確認事項（ユーザー判断）

なし（Q1〜Q3 は 2026-12-10 に確定し §2 へ移した）。

## §9 受け入れ条件（ドラフト）

1. 5 つのキーが config.json に読み書きされ、不正値は値ごとに既定になる（bool は厳密）（§3）。
2. 配列の選択・外部配列の追加 / 削除・物理キー名の表示・全トリガーを選んでから実行の操作で config.json だけが書かれ、構成セットは保存も未保存化もされない（§5）。
3. 書き込みに失敗すると操作の前の値に戻る（§5）。
4. 入口台帳の全経路（App 初期化・新規作成・サンプル設定に戻す・Import・構成セットの読込・読み込み履歴・起動時に読む構成セットの指定・起動時の読込・Welcome）で 5 つの値は `_startup_settings` の値になる（§4）。
5. 構成セットの保存・Export・旧形式の写しに 5 つのキーが出ない。キーを持つ既存のファイルを読んでも値は使われない（§6）。
6. Welcome で選んだ配列が config.json に入り、空で始めて保存せずに終えても次の起動はその配列（§4）。
7. Import の OS への読み替えが `external_keyboard_layouts` を扱わない（§6）。
8. 構成セットの保存で config.json が書き直されても 5 つの値（手書きの `debug_jis_special_key_events` を含む）が残る（§3）。**保存・名前を付けて保存の直後も runtime・チェック・実行の判定（選んでから実行）が保存前と同じ**（§4・敵対的レビュー ①）。
9. 起動時に読む構成セットの指定で config.json の書き込みに失敗しても、知らせの間と後で 5 つの値が `_startup_settings` の値（§4・②）。
10. 配列の選択・外部配列の追加 / 削除・物理キー名の表示で config.json の書き込みに失敗すると、runtime と選んでいるレイアウトは操作の前のまま・画面の部品も前の値に戻る（§5・③）。
11. 物理キー名の切り替えの保存より先に構成セットの読込が待ち行列にあっても、切り替えた値が保存される（§5・④。テストは待ち行列を直接回す）。
12. tests / tests_ui は既知の失敗（tests 39・tests_ui 2）以外 pass。

## §10 スコープ外

- 停止 / トグルキー・プリセットの 2 段（§5.9・§5.10）の見直し。
- 既存の構成セットの値の引き継ぎ・移行（§2 で不要と確定）。
- 外部配列 JSON の置き場・相対パスの基準の変更（今の §5.7・`config_root` 基準のまま）。
- 未使用ファイルの整理の参照集合の変更（§6）。
- 複数起動時の config.json の上書き（idea_70）。レイアウトの配列の種類（idea_72）。

## §11 正本反映（フェーズ末昇格・予定）

- `data_schema.md`: §5.1（「生成停止」の例外の文の更新）・§5.3（構成セットの最上位キーから 5 つを外す）・§5.4（config.json の新しいキー・書き込みの契機・Import の行）・
  §5.5（`external_keyboard_layouts[]` の正規化を config.json の規則として）・§5.14（サンプルの中身）・`data_schema/5_08_08_runtime_entry_points.md`（入口台帳に適用点の行）。
- `data_schema.md` §5.2（単一 JSON の最上位の `select_before_run` 等の記述）・§5.9.1（構成セットの最上位キーの一覧に触れていれば）も確かめる（敵対的レビューの提案・昇格時に該当があれば直す）。
- `features.md`: §4.4（Import の結果に配列を含む記述があれば）・§4.8（物理キー名の保存の遅延）・§4.2.11 / §4.6「選んでから実行のチェック」（全体の設定・未保存にしない）・§4.6 キーボード配列・物理キー名の表示（メニューの遅延・失敗の戻し）・Welcome（「空で始める」の受容の解消）・「サンプル設定に戻す」（特別扱いの削除）。
- `key_input.md` §7.10（対象から外部配列を外す）。
- `codebase_map.md`（5 つの値の置き場と適用点・`debug_jis_special_key_events`・layout_controller の書き込み先）。
- 実装（見込み）: domain `config.py` / application `config_service`（`split_payloads`・`split_loading`・`sample_install`・`_sanitize_runtime_for_storage`・`import_adaptation`・適用の API）/
  presentation `app.py`（適用点・Welcome・選んでから実行）・`layout_controller`・`menu_bar`・`startup_io`・`keymap_set_io`。
  テストの期待値の変更あり（`tests/test_sample_install.py`・`test_config_service*`・`test_os_adaptation_*`・`test_menu_bar_deferral.py`・`test_layout_controller_*`・`test_app_control_sync.py` 等・レビューの見込み・実装時に確認）。
  → タスク分割では「量が多い」の目安に当たる見込み（`codex-delegating-implementer`）。

## 関連

- [idea_91](../backlog/idea_91_settings_out_of_keymap_set.md) / [idea_90](../backlog/idea_90_import_os_adaptation.md)（phase 97・Import の OS への読み替え）/ [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md) / [idea_72](../backlog/idea_72_layout_physical_type_field.md)
- 正本: `data_schema.md` §5.1・§5.3・§5.4・§5.5・§5.9・§5.14・§5.8.8・§5.8.9 / `features.md` §4.2.11・§4.6・§4.8 / `key_input.md` §7.10
