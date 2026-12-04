# 暫定仕様 68: 保存場所の選択は名前を付けて保存したときだけ聞き、上書き保存は記録に従う（save_location_prompt_only_on_save_as）

> 状態: **凍結（2026-12-04・phase 89 完了）・v0.4**。正本 = `data_schema.md` §5.3「child_save_location」・§5.4「構成セットの保存先と『ファイルなし』状態」の保存場所の表・`data_schema/5_08_03_save_plan.md`（既存の子の保存先の予約）・`data_schema/5_08_10_nearby_relocation.md`・`features.md` §4.6「保存先の確認ダイアログ」。本書の条項を実装の根拠に引かない（task_03b と昇格時の書き直しは正本だけにある）。
> 経緯: v0.1 → 起票時 deep-reviewer「修正して採用」（指摘 12 件）→ v0.2 でユーザー判断 3 点（2026-12-03: 記録はファイルから読む・× / Esc は記録しない・
> 初回の問いかけの nearby は移す）と指摘 #1〜#3・#6〜#12 を反映 → Codex 敵対的レビュー needs-attention（5 件）→ v0.3 でユーザー判断（2026-12-03）:
> 1 = 既知の制約として受容し idea_81 へ追記・2 = スコープ外で idea_80 へ追記（受け入れ条件 3 を絞る）・3 = 明記・4 = 受容して明記・5 = スコープ外で idea_82 へ起票。
> → task_03 の統合レビュー（deep-reviewer・codex-reviewer）を受け v0.4（ユーザー判断 2026-12-03「推奨どおり」）: §3 に読み取りの例外（通常のファイルでない・`RecursionError`）・§4 に既存の子のパスの予約を追加。
> 起票元: [idea_79](../backlog/idea_79_save_location_prompt_only_on_save_as.md)（2026-12-01 phase 88 task_03 の実機目視後のユーザー提案）。
> 番号対応: phase 89 / 暫定 68 / decisions 89。

---

## §1 目的 / 背景

構成フォルダの外にある構成セットは、上書き保存のたびに保存場所の選択（構成セットと同じフォルダ / 既定の保存先）が出る。
nearby で一度まとめた後は何を選んでも既存の子の保存先は変わらず、違いは新しい子の行き先だけで、毎回の問いかけがほぼ無意味。
**問いかけは名前を付けて保存したときに出し、選んだ値を構成セット JSON に記録して、上書き保存はその記録に従う。**

### 現状監査（2026-12-03・codex-explorer・deep-reviewer + メインで裏取り）

- 問いかけ: `keymap_set_io.py:458-476` `choose_split_base_dir_for_keymap_set`。構成フォルダの中なら `""`、外なら `ask_choice`
  （nearby / default / abort。`cancel="default"` のため × / Esc はボタンの default と区別できない）。nearby なら構成セットのフォルダを返す。
- 上書き保存と別名保存の区別: `save_keymap_set`（`:88`・パスが無ければ `save_as`）と `save_as`（`:97`）がどちらも
  `save_keymap_set_to`（`:119`）を呼び、`:125` で毎回問いかける。**`save_keymap_set_to` に上書き / 別名を表す引数は無い**。
  `:151` の `save_path != keymap_set_path` は正規化の違いで上書きでも真になりうるため区別には使えない。
  presentation の他の保存経路（`app.py:673,685`・`confirm_save_if_dirty` `:35-52`・`layout_controller.py:308`・`reference_cleanup_io.py:24`・
  `orphan_sweep_io.py:88-89`）はすべて `save_keymap_set` か `save_as` を通る。application の `sample_install.py:77` は `save_runtime_data` を直接呼ぶ（構成フォルダの中）。
- 付け替え（正本 §5.8.10）は **`split_base_dir` が空でないことだけで決まっている**:
  - `keymap_set_io.py:130-133`（`resolve_relocation(...) if split_base_dir else None`）・`:156`（`relocate_existing=bool(split_base_dir)`）・`:173`
  - `keymap_set_child_save_collection.py:118`（`_blocked_parents`）・`:140`（`resolve_child_save_targets`）・`:151`（`collect_child_save_rows`）・`:198`（`_rebuild_plan_with_targets`）・`:359`（`_trigger_target_changed`）
  - application 側（`split_payloads.py:99`・`:246`・`:283-296`・`:407` ほか）は `relocate_existing` / `relocation` が偽・None なら phase 88 前の nearby と同じ
    （新しい子だけ `keymaps` / `trigger_sets` / `sequences`・既存の子は source_path）。
- 構成セット JSON: 書き出し = `split_payloads.py:489` `build_keymap_set_payload`。読み込み = `split_loading.py:99-138`
  （`:112-121` の列挙にあるキーだけ runtime へ載せる）。正本は `data_schema.md` §5.1・§5.3・§5.4。
- 正本の現記述: `features.md:1270-1284`（§4.6「保存先の確認ダイアログ」）・`data_schema.md:198`（§5.4）・
  `data_schema/5_08_10_nearby_relocation.md`（§5.8.10・`:57` の既知の制約「上書き保存のたびに問いかけ」が本書で解消される）。

## §2 確定事項（ユーザー 2026-12-03）

- **別名保存時の選択（nearby / default）を構成セット JSON に記録し、上書き保存はそれに従う**（idea_79 の案3・後方互換のキー追加）。
- **問いかけを出さない上書き保存では、構成セットのフォルダの外にある既存の子を移さない**（新しい子だけが記録の行き先へ行く）。
  移したいときは名前を付けて保存で nearby を選ぶ。
- **記録のない構成フォルダの外の構成セット**（旧版で保存・手でコピー等）は、**その回の上書き保存だけ問いかけて記録する**。以後は聞かない。
- **記録は runtime（画面内のデータ）に持たず、上書き保存の時点で保存先の構成セット JSON から読む**。書く値は保存処理へ引数で渡す（指摘 #4 の代替案）。
- **問いかけを × / Esc で閉じたときは、その回だけ default で保存し、記録は変えない**（指摘 #5）。
- **問いかけを出した保存で nearby を選んだときは、上書き保存（記録なしの初回）でも既存の子を移す**（§5.8.10 の付け替え。名前を付けて保存の nearby と同じ）。

## §3 記録のキー（データモデル）

- 構成セット JSON の最上位に **`child_save_location`**（文字列）を足す。値は **`"nearby"`** / **`"default"`**。
- **読む**: 前後の空白を除いた値が `"nearby"` / `"default"` と完全一致すればその値。キーが無い・文字列でない・他の値・ファイルを読めない（不在・壊れた JSON）は**未記録**。
  読むのは §4 の上書き保存（と × / Esc の扱い）のときだけで、失敗しても保存を止めない。
  **通常のファイルでないパス（名前付きパイプ・フォルダ等）は開かずに未記録**とする（UI スレッドを止めないため）。深い入れ子で JSON の読み込みが `RecursionError` を出すときも未記録（v0.4）。
- **runtime に載せない**: 読み込み（`split_loading.py`）の列挙に足さない。したがって dirty・保存対象の変化検出・Import / Export（単一 JSON）・
  runtime 内部キー（§5.8.2）には関わらない。
- **書く**: 保存処理（`save_runtime_data` → `build_keymap_set_payload`）へ書く値を引数で渡す（既定 = 書かない）。書かない値のときはキーを出力しない
  （§5.1 の条件付きで出力しないキーの例に加える）。
- 構成セット本体の書き込みが成功したときだけディスクの記録が変わる（子の書き込みで失敗すれば本体を書かないため記録も変わらない）。
- 旧版で保存し直すとキーは消える（旧版は知らないキーを書かない）。次の上書き保存で 1 回聞く（`counter_starts` と同じ受容）。
- **記録は保存の開始時に 1 回だけ読む**。保存の途中（子ファイル保存ダイアログの表示中など）に保存先のファイルが外から書き換えられても読み直さない
  （× / Esc のときは開始時に読んだ値を書く）。外部変更は受容する（敵対的レビュー 4）。
- **既知の制約（受容）**: 子と構成セット本体を書いた後に起動設定の書き込みだけが失敗すると、画面の source_path は進まないまま本体には記録が残る。
  付け替えた保存の再試行では記録を読んで問いかけ・付け替えを省くため、本体の参照が画面に残る元の子へ戻りうる（敵対的レビュー 1。
  失敗後に画面の保存先を進める [idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md) で解消する）。

## §4 問いかけを出す条件・split_base_dir・付け替え・書く記録

| 保存先 | 操作 | 読んだ記録 | 問いかけ | 子の扱い | 書く記録 |
|---|---|---|---|---|---|
| 構成フォルダの中 | どちらでも | 読まない | 出さない | 現行どおり（`split_base_dir = ""`） | 書かない |
| 構成フォルダの外 | 名前を付けて保存 | 読まない | **出す** | ボタンの値（nearby = **付け替えあり**〔§5.8.10〕/ default） | ボタンの値 |
| 構成フォルダの外 | 上書き保存 | nearby | 出さない | `split_base_dir` = 構成セットのフォルダ・**付け替えなし** | nearby |
| 構成フォルダの外 | 上書き保存 | default | 出さない | `split_base_dir = ""` | default |
| 構成フォルダの外 | 上書き保存 | 未記録 | **出す**（その回だけ） | ボタンの値（nearby = **付け替えあり**） | ボタンの値 |
| 構成フォルダの外 | 問いかけを × / Esc | — | （出した） | default（`split_base_dir = ""`） | 保存先の既存ファイルの記録（§3 の読み方・未記録なら書かない） |
| 構成フォルダの外 | 問いかけを中止（abort） | — | （出した） | 保存しない | （書かない） |

- **名前を付けて保存** = `save_as` を通った保存（ファイル選択で今と同じパスを選んだ場合も含む）。**上書き保存** = `save_keymap_set` が
  今のパスへ保存する場合。**暗黙の保存**（キーボード配列の変更・`confirm_save_if_dirty`・未使用ファイルの整理・参照の掃除の前の保存）も
  `save_keymap_set` を通れば上書き保存として扱う（未記録なら別の操作の途中でも 1 回聞き、nearby なら移す子の行が出る。現行も毎回聞くので悪化ではない）。
- `save_keymap_set_to` は呼び出し元から区別を**既定値つきのキーワード引数**で受け取る（既定 = 上書き保存）。
- **付け替えの有無は 1 つの値（問いかけを出した保存で nearby を選んだか）から決め、`keymap_set_io.py` と
  `keymap_set_child_save_collection.py` の全経路（§1 の列挙）へ同じ値を渡す**。`split_base_dir` の有無で付け替えを決めない。
  これにより、記録 nearby の上書き保存で、子ファイル保存ダイアログの行の保存先・共有状況・計算し直し・依存の親を、実際の書き込みと同じ付け替えの値で計算する。
  付け替えの無い保存で、別名保存の指定により他の子の保存先がずれても再確認しないのは既存の挙動のまま（敵対的レビュー 2・[idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md)）。
- `choose_split_base_dir_for_keymap_set` は問いかける関数として残し、ボタンの nearby / default と × / Esc / 中止を区別して返す。
- 記録 nearby の上書き保存では移す子が無いため、§5.8.10 の行の表示・「保存しない」の制限は**かからない**。
- **構成セットのフォルダへ保存する保存（`split_base_dir` あり）では、付け替えの有無に関わらず、そのフォルダの下（`keymaps` / `trigger_sets` / `sequences`）にある既存の子の source_path を先に使用済みとして予約する**
  （§5.8.10 の「移さない子の source_path を先に予約」と同じ処理）。新しい子が既存の子のファイル名を先に取り、既存の子が `_2` へずれるのを防ぐ（v0.4・codex-reviewer P2）。
  `split_base_dir` が空の保存（default・構成フォルダの中）の同種の問題は以前からの挙動で、本書の対象外（[idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md)）。
- 「構成フォルダの中」の判定は現行の `is_within_config_root(save_path)` のまま。

## §5 境界の挙動

- **手で別のフォルダへコピー / 移動した構成セット**（記録 nearby）の上書き保存: 問いかけも付け替えも起きない。新しい子は今の構成セットのフォルダの下へ、
  既存の子は source_path のまま（コピーした場合は**コピー元と子ファイルを共有したまま**になる）。分けたいときは名前を付けて保存で nearby を選ぶ。
- **記録 nearby の上書き保存で、親トリガーセットが既定の領域（`config/user/trigger_sets`）にある新しい出力シーケンス**は既存の規則どおり既定の領域へ保存する
  （`save_path_resolution.py:88` の `is_default_trigger_set_area`。付け替えの無い保存の規則は変えない・敵対的レビュー 3）。
- **記録のある構成セットを構成フォルダの中へ名前を付けて保存**: 新しいファイルには書かない（§4 の 1 行目）。
- **構成フォルダの中の構成セットを外へ手でコピー**: 中の保存では書かないため未記録。初回の上書き保存で聞く。
- **新規の構成セット**（パス無し）: 上書き保存は `save_as` へ回る（現行）ため名前を付けて保存として扱う。
- 起動設定（`config/config.json`）・読み込み履歴・hotkey_presets・サンプルのインストールの扱いは変えない。

## §6 文言

- 問いかけの題・本文・ボタン（`config_io.keymap_set.save_location_prompt` ほか）は変えない。新しい文言は足さない。

## §7 スコープ外（本フェーズでやらない）

- §5.8.10 の既知の制約のうち、元の子の `_parent_refs` に残る親・共有の親の参照の書き換え ほか（`:55-60` の 1・3〜5 点目）。
- 記録を画面から見る・変える操作（変えたいときは名前を付けて保存で選び直す）。
- 記録 nearby のときに外の子を検知して問いかけること（§2 の 2 点目に触れるため）。
- 記録 default の構成セットで、既に構成セットのフォルダにある子を既定の保存先へ戻すこと。
- [idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md)（付け替えの無い保存での保存先のずれの再確認・敵対的レビュー 2）・
  [idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md)（起動設定の失敗後の再試行・敵対的レビュー 1）・
  [idea_82](../backlog/idea_82_implicit_save_deferred_parent_refs.md)（暗黙の保存で親を保存しないと参照の更新が失われる・敵対的レビュー 5。既存の挙動）。

## §8 受け入れ条件（ドラフト）

1. 構成フォルダの外へ名前を付けて保存すると問いかけが出て、ボタンの値が構成セット JSON の `child_save_location` に書かれる。今と同じパスを選んでも出る（§3・§4）。
2. 記録 nearby の構成セットを上書き保存すると問いかけは出ず、新しい子は構成セットのフォルダの下（`keymaps` / `trigger_sets` / `sequences`。親トリガーセットが既定の領域にある新しい出力シーケンスは既定の領域）へ、既存の子は source_path のまま保存される。移す子の行は出ない（§4・§5）。
3. 2 のとき、子ファイル保存ダイアログの行の組み立て・計算し直し・依存の親の判定と実際の書き込みが、同じ付け替えの値（付け替えなし）で行われ、別名保存を選ばない限り行の保存先と書き込み先が一致する（§4）。
4. 記録 default の構成セットを上書き保存すると問いかけは出ず、現行の default と同じ（§4）。
5. 記録の無い外の構成セットの上書き保存で問いかけが出て、nearby なら既存の子が移り（§5.8.10）、ボタンの値が記録され、次の上書き保存では出ない（§2・§4）。
6. 暗黙の保存（キーボード配列の変更・読み込み前の保存確認など）も上書き保存として 5 と同じに扱われる（§4）。
7. 問いかけを × / Esc で閉じると default で保存され、記録は保存先の既存ファイルのまま（未記録なら次の上書き保存でまた聞く）（§2・§4）。
8. 問いかけの中止・子ファイル保存ダイアログでの中止・子の書き込み失敗では記録が変わらない（§3）。
9. 構成フォルダの中への保存では問いかけが出ず、`child_save_location` は書かれない（§4）。
10. 型不正・未知の値・読めないファイルは未記録として扱い、保存を止めない。前後の空白は除いて判定する（§3）。
11. Export の JSON に `child_save_location` が出ず、構成セットの読み込みで dirty にならない（§3）。
11a. 通常のファイルでない保存先・深い入れ子の JSON の保存先でも、読み取りで止まらず未記録として保存を続ける（§3・v0.4）。
11b. 記録 nearby の上書き保存で、新しい子が構成セットのフォルダの下の既存の子と同じファイル名にならず、既存の子の保存先が変わらない（§4・v0.4）。
12. 旧版の構成セット（キー無し）を読み込める（§3・§5.1）。
13. 既存のテストが退行しない（tests / tests_ui / smoke）。期待値を変えるテストはタスク定義で `ファイル:行` を列挙する。

## §9 正本反映（フェーズ末昇格・予定）

- 正本:
  - `data_schema.md` §5.3 または §5.4: `child_save_location` の定義（値・読み方・未記録・runtime に載せない・書く契機・旧版で消える受容）。
  - `data_schema.md` §5.1（`:13-18` の条件付きで出力しないキーの例）: このキーを加える。
  - `data_schema.md:198`（§5.4「構成セットの保存先と『ファイルなし』状態」）: 上書き保存は記録に従う旨。
  - `data_schema/5_08_10_nearby_relocation.md`（§5.8.10）: 対象（`:3-6`）を「問いかけで nearby を選んだ保存」に限定。記録 nearby の上書き保存は移さない。
    既知の制約 `:57`（毎回の問いかけ）を削除し、§5 のコピーした構成セットの子の共有を足す。
  - `features.md:1270-1284`（§4.6「保存先の確認ダイアログ」）: 問いかけを出す条件（§4 の表）・× / Esc は記録しない・「既存の子も写して付け替え」は問いかけを出した保存のとき。
- 実装（見込み）: `keyseq/presentation/controllers/config_io/keymap_set_io.py`（区別の受け渡し・問いかけの条件・記録の読み書きの指示・付け替えの値）・
  `keymap_set_child_save_collection.py`（付け替えの条件を 1 つの値へ）・`keyseq/application/config_service/`（記録の読み取り・`save_runtime_data` →
  `build_keymap_set_payload` への引数）。`codebase_map.md` を必要に応じて更新。
- テスト: `tests/`（キーの読み取り・書き出し・型不正）・`tests_ui/` のうち `choose_split_base_dir_for_keymap_set` をモックする / `save_keymap_set_to` を直接呼ぶもの
  （`test_config_io_characterization_keymap_set_startup.py:584-604`・`test_save_nearby_relocation_rows.py`・`test_child_save_dialog.py:372`・`test_app_ui_flows.py:2286`・
  `test_keymap_set_save_abort.py`・`test_config_io_characterization.py`・`test_orphan_sweep_flow.py`・`test_keymap_set_history_record.py`）。
  区別の引数を既定 = 上書き保存にし、記録の無いファイルなら現行どおり問いかけ（モック）を通るため、既存の期待値はほぼ変わらない見込み（タスク定義で確定）。

## 関連

- [idea_79](../backlog/idea_79_save_location_prompt_only_on_save_as.md) / 親 [idea_74](../backlog/idea_74_save_nearby_keeps_child_paths.md)
- 暫定 [67](67_save_nearby_relocates_children.md)（凍結）・[decisions_archive/88](../../.claude_data/state/decisions_archive/88_save_nearby_relocates_children.md)
- 正本 `data_schema.md` §5.1・§5.3・§5.4・§5.8.10 / `features.md` §4.6「保存先の確認ダイアログ」
