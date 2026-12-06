# 暫定仕様 70: 種類の違う既定のフォルダへ保存するときの確認（default_folder_kind_confirm）

> 状態: **凍結（2026-12-06・正本反映済 → `data_schema/5_08_11_default_folder_kind_confirm.md` ほか・最終 v0.6）**（v0.6 = ユーザー確定済 2026-12-06。§10 は Codex 敵対的レビュー〔needs-attention・4 件〕を推奨どおり反映〔R9〜R12〕）**（v0.1 起票 → v0.2 = 起票時 deep-reviewer「修正して採用」の反映 → v0.3 = §6 Q1〜Q4 をユーザーが提案どおり確定 → v0.4 = Codex 敵対的レビュー〔needs-attention・5 件〕を推奨どおり反映〔§2 R1〜R5〕 → v0.5 = task_05 の統合レビュー〔deep-reviewer・codex-reviewer〕を推奨どおり反映〔§2 R6〜R8〕 → v0.6 = task_05 の実機目視で出た要望〔idea_88〕を §10 に追加）。
> **凍結済**。本書の条項を実装の根拠に引かない（正本 `instructions/common/spec_detail/` が正）。
> 起票元: ユーザー要望（2026-12-05・idea_86 の解説の中で）。idea は起票しない（ユーザー判断 2026-12-05）。
> [phase 91](../phase/91_default_folder_kind_confirm/phase.md) の主入力。番号対応: phase 91 / 暫定 70 / decisions 91。

---

## §1 目的 / 背景

利用者がファイル選択で保存先を選ぶとき、**別の種類のための既定のフォルダ**（例: トリガーセットを `user/keymaps/` へ）を選んだら、
確認ダイアログを挟む。推奨のフォルダへ素直に保存しやすくし、フォルダの整理を保つ。

副次効果: [idea_86](../backlog/idea_86_cross_kind_child_path_reservation.md)（採番が別の種類の子と同じパスを取り、書き込み前の照合で保存が中止になる）は、
別の種類の子が採番先のフォルダに置かれているときにしか起きない。本書でその置き方を起きにくくする（idea_86 自体は解かない・§8）。

### 現状監査（2026-12-05・codex-explorer の結果と deep-reviewer の指摘をメインで裏取り）

**既定のフォルダ**（`config_root` = 構成フォルダ。`user_root` = `<config_root>/user`・`keyseq/presentation/app.py:130`）

| フォルダ | 種類 | 根拠 |
|---|---|---|
| `user/keymap_sets/` | 構成セット | `keyseq/presentation/config_paths.py:19-23` |
| `user/keymaps/` | キーマップ | `config_paths.py:25` / `config_service/__init__.py:46` |
| `user/trigger_sets/` | トリガーセット | `config_paths.py:28` / `__init__.py:42` |
| `user/sequences/` | 出力シーケンス | `config_paths.py:31` / `__init__.py:47` |
| `user/hotkey_presets/` | プリセット（構成セット専用プリセット） | `__init__.py:43` / 正本 `data_schema.md:141-142` |
| `user/hotkey_presets/global/` | 共通プリセット | 同上 |
| `user/keylayout/` | キーレイアウト | `config_paths.py:49-52`（無ければ旧位置 `<base_dir>/keylayout` を使う） |
| `<構成セットのフォルダ>/keymaps`・`/trigger_sets`・`/sequences` | キーマップ / トリガーセット / 出力シーケンス（構成セットと同じフォルダに保存〔nearby〕の保存先） | `split_payloads.py:39-40` / `save_path_resolution.py:87` / 正本 §5.8.10 |

**利用者が保存先を選べる入口**（`tkinter.filedialog.asksaveasfilename` の全 7 呼び出し・grep で確認）

| # | 入口 | 保存する種類 | 場所 | ファイル選択をキャンセルしたときの既存の扱い |
|---|---|---|---|---|
| E1 | 構成セットの名前を付けて保存 | 構成セット | `config_io/keymap_set_io.py:109` | `save_as` が False。呼び出し元の `confirm_save_if_dirty`（`:57`）・未使用ファイルの整理の保存（`orphan_sweep_io.py:89`）も元の操作を中止 |
| E2 | エクスポート（単一 JSON） | Export | `keymap_set_io.py:362` | 何もしない |
| E3 | 子の別名保存（`ChildSaveDialog._ask_save_as_path`・`child_save_dialog.py:321`。今は staticmethod） | 行の種類 | 下の 4 経路から呼ばれる | 経路ごと（下） |
| E4 | キーマップを名前を付けて保存 | キーマップ | `keymap_file_io.py:76` | False |
| E5 | トリガーセットを名前を付けて保存 | トリガーセット | `trigger_set_file_io.py:65` | False |
| E6 | 出力シーケンスを名前を付けて保存 | 出力シーケンス | `sequence_file_io.py:41` | False |
| E7 | 個別保存の初回で既存ファイルと衝突 →「名前を付けて保存」（`IoDialogs.choose_save_path_with_collision`・`io_dialogs.py:14`。保存する種類を受け取っていない） | 呼び出し元の種類 | `io_dialogs.py:35`（呼び出し: `keymap_file_io.py:58`・`trigger_set_file_io.py:52`・`sequence_file_io.py:24`） | `""` → 呼び出し元が False |

E3 の呼び出し経路:

| # | 経路 | キャンセルしたときの既存の扱い |
|---|---|---|
| E3a | 行の選択ダイアログ（`ask_child_save_actions`）の OK（`child_save_dialog.py:187`）。開くのは構成セット保存・キーマップの個別保存（`keymap_file_io.py:153`）・トリガーセットの個別保存（`trigger_set_file_io.py:161-185`）の 3 か所 | 行の選択ダイアログに戻る（`_confirm_actions` が閉じない・`:176`）。親の保存はまだ行われない |
| E3b | トリガーセットの依存の確認（`:249`） | その確認のキャンセル（action が空） |
| E3c | 計算し直しの上書き確認（`:312`） | **保存全体の中止**。構成セット保存（`keymap_set_child_save_collection.py:277`）・キーマップの個別保存（`keymap_file_io.py:164` → `individual_save_recheck.py:150`）・トリガーセットの個別保存（`trigger_set_file_io.py:175`・`:211`）から呼ばれる |
| E3d | 計算し直しの別名保存の選び直し（`keymap_set_child_save_collection.py:293` が直接呼ぶ） | 保存全体の中止 |

- キーレイアウト・プリセットには保存先を選ぶファイル選択が無い（`layout_controller.py:357` は読込）。保存先のフォルダの種類としてだけ現れる。
- 読込（`askopenfilename`）の `keymap_set_io.py:284`・`:338`・`:421`・`action_control_fields.py:209`、走査先の選択 `orphan_sweep_dialog.py:55` は対象外。
- 選択式モーダルは `choice_dialog.ask_choice`（`config_io/choice_dialog.py:13`）が既存。
- 比較用表記 `canonical_path`（`config_service/__init__.py:830`）は normpath + normcase だけで realpath をかけない。
- ui_terms A12（`ui_terms.md:44`）: プリセットの呼び名は「プリセット」「共通プリセット」「構成セット専用プリセット」。「ホットキープリセット」は使わない。キーレイアウトは ui_terms に未登録。
- `asksaveasfilename` / `_ask_save_as_path` を差し替える既存の tests_ui が 8 ファイルある（`test_save_nearby_relocation_rows`・`test_reference_cleanup_flow`・`test_child_save_dialog`・`test_app_ui_flows`・`test_final_review_presentation_fixes`・`test_keymap_set_history_record`・`test_config_io_characterization_keymap_set_startup`・`test_config_io_characterization`）。

## §2 確定事項（ユーザー 2026-12-05）

- **利用者がファイル選択で選んだ保存先が、保存する種類と違う種類の既定のフォルダなら、保存の前に確認ダイアログを出す**
  （「ここは〇〇用の保存先です。ここに保存してよいか」の趣旨）
- **既定のフォルダでない任意のフォルダでは出さない**
- 構成セットの既定のフォルダ・構成セットと同じフォルダに作る種類別のフォルダも既定のフォルダに含む
- **キーレイアウト用などのフォルダへ保存しようとしたときも出す**
- idea は起票しない。本書 → フェーズで進める
- **§6 Q1〜Q4 は提案どおり**（2026-12-05）:
  - Q1 = 判定は**位置だけ**（`user/` の 7 つ + 今の構成セットの横の 3 つ・§3）
  - Q2 = キャンセルは**ファイル選択のキャンセルと同じ扱い**（§4）
  - Q3 = **Export も対象**（どの既定のフォルダでも出す）
  - Q4 = `config_root` 直下・`user/` 直下・`quarantine/` を「アプリの設定フォルダ」として**どの種類でも確認を出す**（`config.json` の上書きの拒否は範囲外。`<base_dir>/settings` は R4）
- **Codex 敵対的レビューの指摘を推奨どおり反映**（2026-12-05）:
  - R1 = `quarantine/` は**その下のすべて**（実行単位のフォルダ・`manifest.json` の置き場・退避済みのファイルの置き場）をアプリの設定フォルダとする（§3）。根拠: 退避の実行単位 `quarantine/<実行ID>/manifest.json`（`application/config_service/quarantine.py:65-67`）が Export で上書きされると復元が中止になる
  - R2 = 判定の基準の構成セットは「**この保存の構成セット**」（構成セットの保存中は保存先、個別保存では開いている構成セット・§3）。根拠: E1 では子の保存計画（E3）が保存先 `save_path` で作られ、`app.keymap_set_path` の更新は書き込みの後（`keymap_set_io.py:131-154`・`:196`）
  - R3 = 1 つのフォルダが複数の種類に当たるとき（シンボリックリンク等）の規則を決める（§3）
  - R4 = E2 で**起動設定のファイルそのもの**（`resolve_startup_path` が返す今読んでいるファイル = `config_root/config.json` か旧位置 `<base_dir>/settings/startup.json`。`config_paths.py:37-40`）を選んだら、文言に「起動設定を置き換えます」を足す（拒否はしない）。旧位置 `<base_dir>/settings/` は **E2 だけ**アプリの設定フォルダとする（E1 は差し替わるので対象外）
  - R5 = 受け入れ条件に E3a の 3 か所・E7 の順番・既存テストの直接呼び出しへの種類の追加を入れる（§4・§7）
- **task_05 の統合レビューの指摘を推奨どおり反映**（2026-12-06）:
  - R6 = 起動設定の文言は **E2 に限らずどの入口でも**付ける（起動設定を上書きしうる場面ではどの入口でも知らせる。v0.4 の「E2 で」を改める）
  - R7 = **起動設定のファイルそのものを選んだら、フォルダの種類に関係なく確認を出す**（`config.json` がシンボリックリンクでリンク先を選んだ場合など。codex-reviewer P2）
  - R8 = 確認が**選ばれずに消えた**とき（終了の流れが閉じた・親ごと破棄）は、正本 features の「選ばずに消えたダイアログの結果（phase 85）」に従い**中止**を返す。E3b（依存の確認）では依存の確認の中止（`DEPENDENCY_ABORTED`）にし、行の選択ダイアログを開き直さない（codex-reviewer P3）
  - E2 の基準の構成セット = 開いている構成セット（§3 に明記・deep-reviewer 6）

## §3 フォルダの種類の判定

- 判定するのは**選んだファイルの直接の親フォルダ**だけ（さらに下・上のフォルダは既定のフォルダとみなさない）。**例外 = `quarantine/` はその下のすべて**（R1）
- 判定に使うのは**ファイル選択が返した生のパス**（E1 の `normalize_keymap_set_save_path` などの差し替えより前）
- 判定の規則（§6 Q1・提案 = **位置だけで判定**）:
  - `user/` の既定のフォルダ 7 つ + `user/exports/`（§10。種類 = Export）（§1 表の 1〜7 行目。キーレイアウトは `resolve_keylayout_dir` が実際に使う方 = 新しい位置が無いときだけ旧位置）
  - **基準の構成セットのフォルダ**（構成セットのファイルの親）の `keymaps` / `trigger_sets` / `sequences`（R2）。基準の構成セットは呼び出し側が判定関数へ渡す:
    - E1 のファイル選択の直後: 開いている（保存前の）構成セット。ファイルの無い構成セットなら無し
    - 構成セットの保存の中の E3（E3a〜E3d）: **この保存の保存先**（`save_path`。未保存からの初回保存・別のフォルダへの別名保存でも保存先）
    - 個別保存（E3a〜E3c の個別保存から・E4〜E7）・E2（Export）: 開いている構成セット。ファイルが無ければ無し
  - アプリの設定フォルダ: `config_root` 直下・`user/` 直下・`quarantine/` とその下のすべて。E2 だけ旧位置 `<base_dir>/settings/` も（R4）
- 同じフォルダかの比較は、正本 §5.8.3「書き込み前の照合」の同じファイルの判定と同じ手法（比較用表記・実体のパス・両方あれば同じファイルか）をフォルダに使う（macOS の大小文字・シンボリックリンクの見逃しを避ける）
- **複数に当たるとき**（R3。シンボリックリンク・大小文字違いで同じ実体等）: 当たった種類をすべて集める。
  - アプリの設定フォルダに当たれば**それを優先**し、確認を出す
  - それ以外は、当たった種類に保存する種類が**含まれれば出さない**、含まれなければ出す（表示は当たった種類を並べる）
- 判定は 1 つの関数にまとめ、入口から共通に呼ぶ（入口ごとに規則を書かない）

## §4 確認ダイアログ

- **出す条件**: §3 でフォルダの種類が決まり、かつ保存する種類と違う。**または選んだファイルが起動設定そのもの**（R7・フォルダの種類に関係なく）。E2（Export）は**どの既定のフォルダでも出す**（§2・Q3。**ただし §10 の `user/exports/` は Export の既定のフォルダなので、種類だけで決まる場合は出さない**。起動設定・アプリの設定フォルダ・他の種類との重なりは §3 の共通の判定のまま〔R10〕）。**アプリの設定フォルダ**（`config_root` 直下・`user/` 直下・`quarantine/`）は**どの種類でも出す**（§2・Q4。文言は「アプリの設定用のフォルダです」の趣旨）
- 出さない: 種類が同じ / 既定のフォルダでない / ファイル選択を経ない保存（上書き保存・初回保存の提案先・採番・付け替え）
- **出す位置 = 各ファイル選択の直後**。他の問いより前:
  - E1: ファイル選択 → **本確認** → `save_keymap_set_to`（その中の保存場所の問いかけ `ask_save_location` はこの後）
  - E4・E6: ファイル選択 → **本確認** → ファイル名とラベルの連動の問い（`ask_link_label_to_filename`。ラベルを書き換える）
  - E3: `_ask_save_as_path` の中（インスタンスメソッドへ変え、基準の構成セットを受け取る）
  - E7: `choose_save_path_with_collision` の中（引数に保存する種類を足す）。順番 = 衝突の選択 →「名前を付けて保存」のときだけファイル選択 → **本確認**。「上書き」「キャンセル」を選んだとき・ファイル選択を取り消したときは本確認を出さない（R5）
- **キャンセル = その入口でファイル選択をキャンセルしたのと同じ扱い**（`""` / False を返す。§1 表の既存の扱いにそのまま乗る）
- **選ばれずに消えたとき**（R8）: 中止。E3b では依存の確認の中止（`DEPENDENCY_ABORTED`）。他の入口はキャンセルと同じ値でよい（その後に開き直すダイアログが無い・行の選択ダイアログは終了の流れが続けて閉じる）
  - E3c・E3d では**保存全体が中止**になり、他の行の選択も失われる（既存のファイル選択のキャンセルと同じ。許容する）
  - E1 を呼ぶ「保存してから別の操作」（未保存の確認・未使用ファイルの整理）も元の操作が中止になる
- R4・R6: 起動設定のファイルそのものを選んだら（どの入口でも）、文言に「このファイルは起動設定です。置き換えると次回の起動の設定が変わります」の趣旨を足す。
  フォルダの種類で確認が出ない場所（R7）では、本文を「選んだファイル <パス> は起動設定です。置き換えると次回の起動の設定が変わります。<保存する種類> をここに保存しますか？」の趣旨にする
- 「保存する」を選んだ後は従来どおり。E1 で構成セットを種類別のフォルダ（例: `X/keymaps/set.json`）へ保存し nearby を選ぶと、子は `X/keymaps/keymaps/` などへ行く。利用者が選んだ結果として許容する
- 文言（趣旨・確定は ui_terms に従い ja / en の両方へ）:
  「選んだフォルダ <フォルダ> は <フォルダの種類> 用の保存先です。<保存する種類> をここに保存しますか？」
- 種類の表示名:

  | 種類 | ja | en |
  |---|---|---|
  | 構成セット | 構成セット | （ui_terms の既存語） |
  | キーマップ | キーマップ | 同上 |
  | トリガーセット | トリガーセット | Trigger Set |
  | 出力シーケンス | 出力シーケンス | 同上 |
  | `hotkey_presets/` | 構成セット専用プリセット | Profile Preset |
  | `hotkey_presets/global/` | 共通プリセット | Shared Preset |
  | キーレイアウト | キーレイアウト（ui_terms へ登録する） | Key Layout（同） |
  | Export | Export（ui_terms D10） | Export |
- ボタン: **保存する / キャンセル**。既定（Enter）は **キャンセル**。閉じる（×・Esc）はキャンセル
- `choice_dialog.ask_choice` を**モジュール経由**で呼ぶ（テストで差し替えられるように）

## §5 層・責務

- 判定関数はパスの規約に属するので presentation の `ConfigPaths`（`keyseq/presentation/config_paths.py`）に置く。I/O・UI に依存しない（比較は `_config_service` 経由）
- ダイアログは presentation の入口側で出す。application の保存処理は変えない

## §6 確認事項（ユーザー判断・2026-12-05 すべて提案どおり確定 → §2。経緯として残す）

- **Q1 判定の規則**: 提案 = §3 のとおり**位置だけ**（`user/` の 7 つ + 今の構成セットの横の 3 つ）。
  代案 = フォルダの名前（`keymaps` / `trigger_sets` / `sequences`）でも判定し、他の構成セットの横も当てる。
  提案の理由: 名前で判定すると、利用者が自分の構成セットを `keymaps` という名前のフォルダに置いただけで保存のたびに確認が出る（誤検出）。
  他の構成セットの横を見逃しても、idea_86 の採番は保存中の構成セットの領域でしか起きないので副次効果は落ちない。
- **Q2 キャンセルしたとき**: 提案 = ファイル選択のキャンセルと同じ（§4）。代案 = ファイル選択を開き直す（入口ごとに再入の処理が要るので採らない）。
- **Q3 Export（E2）を対象に含めるか**: 提案 = 含める（単一 JSON を既定のフォルダへ置くと、その種類のファイルと紛れるため）。
- **Q4 アプリが管理する他のフォルダ**（v0.2 で追加）: 種類別ではないが、アプリが使うフォルダがある。
  - `config_root` 直下: E2 の初期ファイル名が `config.json`（`keymap_set_io.py:364`）で、ここへ保存すると起動設定 `config.json` を上書きできる
  - `user/` 直下・`config/quarantine/`（退避先）
  - 提案 = `config_root` 直下・`user/` 直下・`quarantine/` を「アプリの設定フォルダ」として、**どの種類でも確認を出す**（文言は「アプリの設定用のフォルダです」）。
    旧位置 `<base_dir>/settings` は E1 で既定の保存先へ差し替わる（`config_paths.py:72`）ので対象外。
    `config_root` 直下の `config.json` の上書きを止める規定（確認ではなく拒否）は本書の範囲外とし、要るなら別途。

## §7 受け入れ条件（ドラフト）

1. E1・E2・E4〜E7・E3a〜E3d のそれぞれで、違う種類の既定のフォルダを選ぶと確認が出る。キャンセルで保存されず、§1 表のファイル選択のキャンセルと同じ状態になる（§4）
2. E1 を呼ぶ未保存の確認・未使用ファイルの整理で確認をキャンセルすると、元の操作が中止になる（§4）
3. 同じ種類の既定のフォルダ・既定でないフォルダでは確認が出ない（§2・§4）
4. `user/keylayout/`・`user/hotkey_presets/`・`user/hotkey_presets/global/` も当たる（§2）
5. 今の構成セットの横の `keymaps` / `trigger_sets` / `sequences` が当たる（§3）
6. 既定のフォルダのさらに下のフォルダでは出ない（§3）
7. 上書き保存・初回保存の提案先・採番・付け替えでは出ない（§4）
8. E1 の確認は保存場所の問いかけより前、E4・E6 はファイル名とラベルの連動の問いより前に出る（§4）
9. 文言が ja.json / en.json の両方にあり、種類の表示名が ui_terms に合う（§4）
10. 判定関数の単体テスト（tests/）と入口の確認の UI テスト（tests_ui/）がある。§1 の既存の tests_ui 8 ファイルが差し替えで返すパスで新しい確認に止まらない（止まるなら差し替えを足す）
11. `config_root` 直下・`user/` 直下・`quarantine/` で確認が出る。`quarantine/` は直下・実行単位のフォルダ（`manifest.json` の置き場）・その下の退避済みのファイルの置き場のどれでも出る（R1）
12. 未保存の構成セットを外部のフォルダへ初回保存するとき・別のフォルダへ別名保存するとき、その保存の子の別名保存で保存先の横の `keymaps` / `trigger_sets` / `sequences` が当たる（R2）
13. 1 つのフォルダが複数の種類に当たる場合（シンボリックリンク・macOS の大小文字違い）の判定が §3 のとおり。リンクと大小文字違いを分けてテストする（R3）
14. E2 で起動設定のファイル（今の位置・今読んでいる旧位置の両方）を選ぶと起動設定の文言が出る。旧位置 `settings/` は E2 だけ当たる（R4）
15. E3a は 3 か所（構成セット保存・キーマップの個別保存・トリガーセットの個別保存）のそれぞれでキャンセルすると行の選択ダイアログに戻り、書き込みが無い（R5）
16. E7 は衝突の選択 → ファイル選択 → 本確認の順。「上書き」・ファイル選択の取り消しでは本確認が出ない（R5）
17. `choose_save_path_with_collision` を直接呼ぶ既存のテスト（`tests_ui/test_config_io_characterization.py:472-533`）に保存する種類を渡す（R5）
18. 起動設定のファイルそのもの（シンボリックリンクのリンク先を含む）を、種類の決まらないフォルダで選んでも確認が出て、起動設定の文言が出る（R7）
19. 確認が選ばれずに消えたとき、E3b は依存の確認の中止になり行の選択ダイアログを開き直さない（R8）
20. E3b・E3c・E3d のそれぞれで確認をキャンセルしたときの扱いが §1 の表どおり（E3b = 依存の確認のキャンセル / E3c・E3d = 保存全体の中止・書き込みなし）。E3a は 3 か所それぞれで行の選択ダイアログに戻る（`_confirm_actions` が閉じない）。未使用ファイルの整理の前の保存で確認をキャンセルすると整理が中止になる（deep-reviewer 1〜3）

21. 起動時に `config/user/exports/` が作られる（既にあれば何もしない）（§10）
22. Export のファイル選択の初期フォルダが `user/exports/`、初期のファイル名が `<構成セットの stem>_export_<YYYYMMDD_HHMM>.json`。構成セットのファイルが無いときは `keymap_set_export_<日時>.json`。時刻を固定し、保存済み・ファイルなしの両方をテストする（§10）
23. `user/exports/` が無い・フォルダでないときは、初期フォルダが今までどおり（`user/` → `base_dir`）（§10）
24. Export を `user/exports/` へ置くとき、種類だけで決まる場合は確認が出ない。他の種類（E1・E3〜E7）を `user/exports/` へ置くと「Export 用の保存先」の確認が出る。起動設定のリンク先が `user/exports/` にある・`user/exports/` が `quarantine/` の下を指す・`user/exports/` が他の既定のフォルダと同じ実体、のそれぞれで §3 の共通の判定どおり（R10）
25. `user/exports/` と同じ名前の通常ファイルがあっても、起動と構成セットの保存が止まらない。Export の初期フォルダは `user/` に戻る（実際にフォルダを作る処理でテストする。R9）
26. `<stem>` が 100 文字を超える構成セットでは初期のファイル名の `<stem>` が 100 文字で切られ、提案された名前のまま書き出せる（R12）

## §8 スコープ外

- idea_86（予約を種類をまたいで持つ）は解かない。利用者が「保存する」を選ぶ・手でファイルを置く・他の構成セットの横へ置くと今までどおり起きうる（書き込み前の照合で中止・データは壊れない）。idea_86 は未着手のまま残す
- 読込・起動の構成セットの選択（`askopenfilename`）
- 推奨フォルダへ選び直すボタン（§6 Q2 の代案）・ファイル選択の初期フォルダの変更
- `config.json` の上書きの拒否（§6 Q4）
- §10 関連: Import の初期フォルダの変更（今の `user/` のまま）・`user/exports/` の古いファイルの整理・既存の `user/config.json` 等の Export 済みファイルの移動・未使用ファイルの整理の走査先への追加

## §9 正本反映（フェーズ末昇格・予定）

- 正本: `data_schema.md` §5.4「構成セットの保存先と『ファイルなし』状態」の近くに「既定のフォルダとその種類」の規定を追加（または §5.8 配下に新節。位置は昇格タスクで決める）/
  `features.md` §4.6（UI 構成）へ確認ダイアログ / `ui_terms.md`（キーレイアウトの登録・文言）
- 実装: `keyseq/presentation/config_paths.py`（判定関数）・`config_io/keymap_set_io.py`・`child_save_dialog.py`（`_ask_save_as_path` をインスタンスメソッドへ）・
  `keymap_set_child_save_collection.py`（E3d の呼び出し）・`keymap_file_io.py`・`trigger_set_file_io.py`・`sequence_file_io.py`・`io_dialogs.py`（種類の引数）・i18n の ja.json / en.json
- テスト: `tests/`（判定関数）・`tests_ui/`（入口の確認・§1 の既存 8 ファイルの確認・`test_config_io_characterization.py` の直接呼び出しへの種類の追加）
- `instructions/common/codebase_map.md`（ConfigPaths の責務）
- §10: 正本 `data_schema.md` §5.4 近く（起動時に作るフォルダの一覧 `:141` に `exports` を足す）・`features.md` の Import / Export の節（初期フォルダとファイル名）/
  `data_schema.md` §5.8.9（未使用ファイルの整理の自動走査の範囲と `user/exports/` は別の規則であること。R11）/ `features.md:523`（Import / Export の節に Export の初期フォルダとファイル名）/
  実装 `config_service/__init__.py`（`ensure_split_config_dirs`）・`config_paths.py`（`preferred_exports_dir`・判定の一覧）・`keymap_set_io.py`（`export_config`）/
  テスト（期待値が変わる・足す）: `tests/test_config_paths_folder_kind.py:32`（既定のフォルダの一覧）・`:108`（確認の条件）・`tests/test_config_service.py:2970` 付近（作るフォルダの一覧）・
  `tests_ui/test_destination_kind_confirm.py:147` 付近（E2 の exports と他の種類の exports への保存）・`tests_ui/test_config_io_characterization_keymap_set_startup.py:914` 以降（Export の初期値。今は検査していない）・
  `tests_ui/test_startup_dir_skeleton.py:35`（呼び出しだけを見ている。実際の作成と同じ名前のファイルがあるときの継続は別に確かめる）

## §10 Export の既定の保存先とファイル名（v0.6 追加・idea_88）

起票元: [idea_88](../backlog/idea_88_export_dedicated_folder_and_filename.md)（task_05 の実機目視でのユーザー要望 2026-12-06）。決定（ユーザー 2026-12-06）: フォルダ = `user/exports/` を起動時に作る / ファイル名 = 日時入り / exports を §3 の判定に加える / phase 91 の task_05b で行う。

- **現状**: `export_config`（`keymap_set_io.py:367`）の初期フォルダ = `user/`（無ければ `base_dir`）、初期のファイル名 = 固定の `config.json`。どの構成セットの書き出しか分からず、起動設定と同じ名前になる
- **フォルダ**: `config/user/exports/`。起動時に他の `user/` のフォルダと同じ処理（`ensure_split_config_dirs`）で作る
  - **R9**: `exports` だけは作れなくても（同じ名前の通常ファイルがある・権限など `OSError`）**例外を外へ出さず**、理由をログに残して続ける（`ensure_split_config_dirs` は起動〔`app.py:131`〕と構成セットの保存の前〔`save_plan_execution.py:183`〕の両方から呼ばれ、どちらも止めてはいけない）。同じ名前の既存のファイルは消さない・動かさない
- **初期フォルダ**: `user/exports/` がフォルダとしてあればそこ。無ければ今までどおり（`user/` があれば `user/`、無ければ `base_dir`）
- **初期のファイル名**: `<stem>_export_<YYYYMMDD_HHMM>.json`
  - `<stem>` = 開いている構成セットのファイル名の拡張子を除いた部分（例 `default.json` → `default`）。ファイルの無い構成セットは `keymap_set`（構成セットの名前を付けて保存の既定 `keymap_set.json` と同じ）
  - **R12**: `<stem>` は先頭から **100 文字**までにする（書き込みが `<path>.tmp` を使うため、長い名前で提案名のまま書けなくなるのを避ける。100 文字なら UTF-8 で 3 バイトの文字でも 255 バイトに収まる）
  - `<YYYYMMDD_HHMM>` = ファイル選択を開く時点のローカル時刻（例 `default_export_20261206_1530.json`）
  - 同じ分に 2 回書き出して同じ名前になったときは、ファイル選択の既存の上書き確認に任せる（採番しない）
  - 利用者がファイル選択で名前・フォルダを変えたら、それに従う（今までどおり）
- **§3 の判定**: `user/exports/` を種類 Export の既定のフォルダに加える
  - **R10**: E2 だけの分岐は作らず、§3 の共通の判定（`needs_kind_confirmation`）に任せる。起動設定・アプリの設定フォルダが優先し、複数の種類に当たれば §3 の規則のまま
  - E2 で `user/exports/` を選んだら、種類だけで決まる場合は確認を出さない（保存する種類と同じ）。他の既定のフォルダ・アプリの設定フォルダでは今までどおり出す
  - 他の種類（E1・E3〜E7）で `user/exports/` を選んだら「選んだフォルダ <フォルダ> は Export 用の保存先です」の確認を出す（種類の表示名は §4 の表の Export）
  - `user/exports/` は `user/` 直下ではないので、アプリの設定フォルダには当たらない
- **R11（既知の制約・受容）**: 確認のあと構成セットを `user/exports/` に保存すると、未使用ファイルの整理はそのセットを自動では走査しない（自動の走査は `user/keymap_sets/` と起動・編集中のセット。`orphan_scan.py:104-115`）。`user/` 直下など既定のフォルダ以外の場所と同じ既存の制約（正本 §5.8.9）で、走査先へ手で足せる。確認の文言は変えない
- **層**: フォルダを作るのは application（`ConfigService.ensure_split_config_dirs`）、パスの組み立てと判定は presentation の `ConfigPaths`、初期値の決定は `KeymapSetIo.export_config`。スキーマ変更なし

## 関連

- [idea_86](../backlog/idea_86_cross_kind_child_path_reservation.md)（種類をまたぐ予約・本書の背景）
- 正本 `data_schema.md` §5.4・§5.7・§5.8.3・§5.8.7・§5.8.10 / `ui_terms.md` A12・D10
