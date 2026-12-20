# コード構造

## エントリーポイント

main.py

- 最初の窓を作る前に AppUserModelID（`APP_USER_MODEL_ID = "K-KeyBridge.app"`）を `get_backend().app.apply_process_identity` で設定し、App を起動する（phase 71・タスクバーにアイコンの差し替えを出すため）
- `keyseq/__init__.py` の `__version__`（`0.1.0`）が版の唯一の定義。バージョン情報はこれを参照する
- 起動時の作業フォルダを記録し、`mainloop()` の後に `ime.finish_own_open_switch()`（phase 106）を呼び、`app.restart_requested` が真なら `get_backend().app.relaunch(startup_cwd)` で起動し直す（言語の切り替え後の「今すぐ再起動」・phase 72）。失敗は main が messagebox で知らせる（`relaunch` は例外を返すだけで画面・文言に依存しない）

---

## アーキテクチャ

オニオンアーキテクチャ構成

presentation
- UI（tkinter）
- イベント処理

application
- ユースケース
- 実行制御

domain
- トリガー
- アクション
- ロジック

shared（phase 72・全層から依存可・他の層に依存しない・標準ライブラリのみ。`spec_detail/architecture.md` §3.2）
- `keyseq/shared/i18n/`: 画面の文言の多言語対応（下の「画面の文言の多言語対応」）

infrastructure
- keyboard フック
- JSON入出力
- `keyseq/infrastructure/bundled_layouts.py`: `install_bundled_layouts(source_dir, user_root)` が `user/keylayout` 未作成時だけ同梱 JSON を一時フォルダ経由でコピー（既存内容は上書きしない）
- `keyseq/infrastructure/os_backend/windows/win32_window.py`: Win32 の前面窓・ウィンドウ位置・物理マウスボタン状態の問い合わせ / モニタの列挙・クリック素通しの窓のスタイル・VK の変換（phase 56）/ `set_app_user_model_id`（shell32・失敗は偽とログ・phase 71）。`WindowsWindowBackend` / `WindowsTkKeyTranslator` / `WindowsAppIdentity` がモジュール属性経由で委譲する
- `keyseq/infrastructure/os_backend/app_relaunch.py`: `relaunch_app(startup_cwd)` = 同じ Python・引数・作業フォルダでアプリを起動し直す（frozen では executable 重複を除く・失敗は例外を返しログ）。Windows / Mac の `AppIdentity.relaunch` が委譲する
- `keyseq/infrastructure/os_backend/{windows,macos}/instance_lock.py`: `acquire_instance_lock(lock_path)` = 多重起動のロック（Windows = `msvcrt.locking`・macOS = `fcntl.flock`）。`InstanceLock` / `InstanceLockStatus` は `contracts.py`。各 OS の `AppIdentity.acquire_instance_lock` が委譲する（phase 117・`architecture.md` §3.6）
- `keyseq/infrastructure/os_backend/`: `get_backend()` が OS 実装をキャッシュし、`contracts.py` が `ImeBackend` / `WindowBackend` / `TkKeyTranslator`（VK 変換・テンキー判定）/ `AppIdentity`（`apply_process_identity` / `relaunch` / `app_data_root(dev_root)` = 設定の基点。開発実行は dev_root・ビルド後は Windows = exe のフォルダ / Mac = `~/Library/Application Support/K-KeyBridge`）/ `Capabilities` / `OsBackend` を定義。`KeyboardBackend.set_layout_key_ids`（選択中のレイアウトの id の集合・`layout_controller._refresh_active_layout` が渡す・Windows は何もしない・phase 75）。`OsBackend` の `ime` / `window` / `tk_keys` / `app` を公開し、`windows/` に Windows 実装を配置。窓を受ける API は Tk 窓オブジェクトを受け、`window_handle` の識別子は不透明な値として等値比較と重なり順指定だけに用いる。`WindowBackend.hands_grab_to_active_child_window()`（phase 83）= ダイアログの子の窓へ前面の間だけ grab を受け渡すか（macOS = True〔Tk の aqua はローカル grab の間 grab の窓以外にクリックが届かない〕/ Windows = False・`presentation/help/grab_handoff.py` と、phase 86 の `dialogs/grid_editor_window.py`〔真なら ①グローバル grab ②ポインタ位置での入力先の切り替え〔キーウインドウだと Tk がパネル上のクリックを編集の窓へ回すため〕③窓とパネルの `<Map>` での重なり順の付け直し、の 3 つを入れる〕が使う）
- `keyseq/infrastructure/os_backend/macos/backend.py`: macOS 用の `create_backend()` と組み立て（phase 75）。実装は `macos/keyboard_backend.py`（`MacKeyboardBackend`・`_Hook`・`_normalize_key_name`・`_physical_flags`・`_unicode_chunks`・キーボード用定数と `_PHYSICAL_FLAGS_FAILURE_LOGGED`）、`mouse_backend.py`（`MacMouseBackend`・`PIXELS_PER_NOTCH`）、`window_backend.py`（`MacWindowBackend`・`_OVERLAY_ALPHA`）、`tk_key_translator.py`（`MacTkKeyTranslator`）、`ime_backend.py`（`MacImeBackend`）、`app_identity.py`（`MacAppIdentity`）へ分割。window は keyboard の `_physical_flags` を参照する。`MacKeyboardBackend` のフック 3 メソッドは `EventTap` を 1 つだけ遅延生成し、登録されたフックを Windows の keyboard ライブラリと同じ順（suppress の全体フックを登録順 → そのキーの suppress フック → 観測フック）で合成する（最初の登録で開始・最後の解除で停止）。送信（phase 75 task_09）= `resolve_send`（Shift の要る文字 → 既知の名前〔送信だけの別名 `command` 等を含む〕→ レイアウトの `scan_code` が 1 つの vk に決まる → `ValueError`）・`press_send` / `release_send`（`CGEventPost`・全イベントに `OWN_EVENT_MARK`・フラグは backend が自分で押している修飾の記録だけで明示・`mac_shift` のときだけ物理 Shift の共通ビットを足す）・`identity_of`（Windows と同じ `(scan_code, extended)`）・`write_text`（`CGEventKeyboardSetUnicodeString`・UTF-16 で 20 単位ごと）・`send_native_hotkey` は常に False。`set_layout_key_ids` で JIS の判定（`is_jis_layout`）を属性へ代入し、受信名を選択中のレイアウトに合わせる。`MacWindowBackend` は `is_shift_down` / `is_ctrl_alt_win_down`（`CGEventSourceFlagsState` の共通ビット）と `is_own_process_foreground`（`NSWorkspace.frontmostApplication` の pid・前面が取れなければ真・例外は偽・task_11）と `is_mouse_button_down`（`CGEventSourceButtonState` の左右・物理のボタンだけ・task_11a）を実装。`MacMouseBackend` は `PyAutoGuiMouseBackend` を継承し、スクロール・回数つきのクリック・押す / 離す・ドラッグを Quartz で送る（task_11a・暫定 57 v0.14。押すの保持中は `macos/mouse_hold_tap.py` の `MouseHoldTap` が手で動かした移動を Dragged に書き換える）。`MacKeyboardBackend.repeat_timing` はグローバル設定の `InitialKeyRepeat` / `KeyRepeat`（`CFPreferencesAppSynchronize` の後に毎回読み 15 ms 単位で換算・無効な値はその値だけ既定値 500 / 33・task_11・NSEvent は設定を反映しないため使わない）。窓と画面（task_11b・暫定 57 v0.15）= `macos/ns_window.py` の `ns_window_for`（Tk の `Tk_MacOSXGetNSWindowForDrawable` を ctypes で引き `winfo_id()` から NSWindow・UI スレッド専用・毎回引く）で、`window_handle` = `windowNumber`（0 以下・引けなければ None）・`foreground_own_window` = `NSApplication.sharedApplication().keyWindow()` の番号（アプリが前面のときだけ）・`place_window_below` = `orderWindow_relativeTo_(NSWindowBelow, 番号)`・`list_monitor_rects` = `NSScreen.screens()` の `frame` を主画面の高さで左上原点に変換・`make_click_through_overlay(window, color)` = 色が一致する子孫の背景を黒に塗り替え・窓全体を `-alpha` 0.5（Tk 9.1 の `-transparent` は描画すると黒になるため・v0.16）・`setIgnoresMouseEvents_(True)` と `setLevel_(NSStatusWindowLevel)`（Tk が表示のたびに戻すので `<Map>` の後の `after(0)` でかけ直す）。能力フラグはクリック透過・窓の重なり順が True（状態のアイコン・IME は False）。`default_profile` は `MACOS_DEFAULT_PROFILE`。`queued_hook_dispatch=True`
- `keyseq/infrastructure/os_backend/macos/event_tap.py`: 単一の active な CGEventTap（専用スレッドの CFRunLoop）。Quartz は `load_quartz()` で遅延 import（注入可）。無効化通知で再有効化と修飾状態の消去・自分の印（`OWN_EVENT_MARK`）のイベントは素通し・CapsLock（57）と fn（63）は常に素通し・例外時は素通し。`KeyEvent.command` = イベント自身のフラグ（書き換え前）の Command（phase 107）。通すイベントのフラグは `ModifierState.rewrite_flags`（抑止中か送信側があるとき「物理側〔押されていて抑止中でない〕+ 送信側〔backend の `_sent_modifier_snapshot`〕」）で付け直す（暫定 57 v0.9 §5.1）。`physical_modifiers()` を公開
- `keyseq/infrastructure/os_backend/macos/key_table.py`: 受信の表 `vk → MacKey(scan_code, is_keypad, name)`（互換走査コード・US の名前・テンキー 16 個）・JIS の受信名の上書き表と `is_jis_layout`（id に `yen` か `ro`）・`key_for_vk(vk, jis=)` / `vk_for_name(name, jis=)`（JIS は上書きした vk を除いた 1 枚の表）・送信だけの別名・Shift の要る文字の表（US / JIS）・修飾キーの keycode と機種依存ビットの定数（pyobjc を import しない）。Command / Option の受信・送信は `command` / `option` 系で、送信別名は `command` / `left option`。`MODIFIER_NAMES` は旧 `windows_*` / `alt_*` の名前を保ち、新しい `command_*` / `option_*` を追加（task_09e・暫定 57 §5.3.4）
- `keyseq/infrastructure/os_backend/macos/modifier_state.py`: 修飾キーの左右別の押下・抑止中の管理（FlagsChanged → down / up・down を抑止したら対の up も抑止・`physical_modifiers`・`rewrite_flags`・`clear`）と純関数 `modifier_flags(keys, base)`（修飾の vk の集合 → フラグ。backend の送信も使う）。pyobjc を import しない
- `keyseq/infrastructure/os_backend/macos/input_source.py`: TIS（入力ソース）の ctypes の口（Carbon.framework / CoreFoundation を初回に読む・現在 / ASCII 可能の取得・ASCII 可能か・ID の文字列・保持と解放・同期の選択 `select`〔終了時だけ〕・メインキューへ渡す選択 `select_later`〔`dispatch_group_async_f`・Python を挟まない〕・切替待ちか `has_pending`・phase 106）。`ime_backend.py` の `MacImeBackend` が記録中の入力ソースの切替に使う: `_capture`（元・元の状態・切替先）と `_requested`（最後の要求・状態）を自分の参照で持ち、`finish_own_open_switch` を `main.py` が `mainloop()` の直後に呼ぶ（仕様 = `key_input.md` §7.9「記録中の入力ソース」）。`MacTkKeyTranslator` は aqua の keycode の上位 8 ビットを vk として `key_table.key_for_vk` で解釈（0xFF は解釈しない・JIS は `MacKeyboardBackend` の判定を読む・phase 75 task_09a）
- `OsBackend.queued_hook_dispatch`（phase 75 task_08・既定 False）: 真ならフックの受け渡しをキュー版のディスパッチャにする（`presentation/hook_dispatcher.py`）。Windows は False（即時版 = `after(0)`）
- `OsBackend.platform_key`（phase 75 task_13a・既定 `win32`）: Windows は `win32`、Mac は `darwin`。第三者ライセンス表を presentation が実行中 OS ごとに絞るために使う。
- `OsBackend.default_profile`（phase 75 task_07b）: OS ごとの既定のホットキー・プリセットとサンプル（`domain/default_profile.py` の `DefaultProfile`）。App の組み立てで `ConfigService(repository, default_profile=backend.default_profile)` へ渡し、既定の作成（`new_base_data` / `new_default_data`）と欠損時の補完（`ensure_config_compatibility(..., profile=)`）で使う
- `TkKeyTranslator.modifier_name(keysym, sided=)`（phase 75 task_09e）: Tk の修飾キー名を backend から取得する。Mac は Meta → `command`、Alt → `option`（`sided=True` は左右つき）、Windows は従来の名前。`presentation/tk_keys.py` とキーボードUIの記録が利用する。Mac の既定プリセット・サンプルも `command` / `option` 系で持つ。`OsBackend` の修飾キー表示名の注入は撤去。
- `TkKeyTranslator.input_key_name(keysym)`（phase 118 task_02）: 入力側の記録だけで使う名前の補正。Windows は大文字小文字を区別せず `Scroll_Lock` → `scroll lock`・`Num_Lock` → `num lock`・`App` → `menu`、それ以外と Mac は `None`。`resolve_input_key_name` がテンキー・レイアウトの走査コードで決まらなかった場合に、Tk の正規化による fallback の直前で使う。出力側の正規化と保存済みの値は変更しない。
- `KeyboardBackend.accepts_key_name(name)`（phase 75 task_09f）: trim・小文字・`_` → 空白で他方の OS の修飾キー名だけを拒否する。`InputGateway.accepts_key_name` が横流しし、両 backend の `resolve_send` も先頭で検査（Windows は keyboard の解決より前）。保存済みの設定の読み込みは検査・変換しない。
- phase 75 task_10: `KeyboardBackend.input_permission_granted` / `open_input_permission_settings` / `set_hook_failure_listener` は同名の `InputGateway` の口を通す。Mac は遅延 import の `ApplicationServices.AXIsProcessTrusted`（取得失敗時は tap 作成に任せる）・アクセシビリティ設定を開く操作・`EventTap` の障害通知へ接続。Windows は True / False・listener の保持だけ。登録の署名は変更しない。`EventTap.start` は未許可または tap 作成が NULL なら標準の `PermissionError`。稼働中の権限喪失・再有効化失敗・run loop 例外は素通しへ移り、ロック外で稼働ごとに 1 回だけ通知（listener 例外はログ）。
- `keyseq/infrastructure/os_backend/windows/ime_control.py`: 送信中の送り先（別プロセスの前面の窓）の IME の OFF と遅延の復元（phase 41・下の「キーの送信」）/ `own_ime_status.py`: アプリ自身の UI スレッドの IME の開閉を読む・変える状態なしの口（キーの記録中・phase 60）

---

- `packaging/`（phase 75・リポジトリ直下・アプリのコードではない）: PyInstaller の配布ビルドの定義。`windows/keyseq.spec`・`macos/keyseq.spec`（OS ごとに別ファイル・共通化しない）・`requirements-build.txt`（版の固定）・`README.md`（手順）・`README_dist.txt` / `macos/README_dist.txt`（配布物に同梱する README）。`packaging/sources/`（依存の sdist）は gitignore。仕様 = `features.md` §4.6「バージョン情報・ライセンス」の配布物の条項

## presentation のフォルダ構成

- `keyseq/presentation/window_menubar.py`（phase 87・`features.md` §4.8「付属の窓のメニュー」）: App の Menu を付属の窓に付ける。モジュールの状態 = 登録の Menu（`_menu`）と付けた窓（`_windows`）。`register(menu)`（`build_menu_bar` が呼ぶ。別の Menu なら `menu.after(0, _reattach)` で付けた窓へ付け直す・同じ Menu なら何もしない）/ `attach(window)`（aqua・登録あり・Menu が存在・`overrideredirect()` が偽のときだけ `config(menu=...)` して覚える・`<Destroy>` で忘れる・`TclError` は吸収）。呼ぶ側 = `modal.grab_modal`（二重呼び出しの早期 return の後）・`GridEditorPanel` / `HelpWindow` / `_LicenseWindow`（ライセンスの 2 つの窓の基底）/ `KeyboardWindow` の `__init__`。テスト = `tests/test_window_menubar.py`
- `keyseq/presentation/tk_platform.py`: Tk の windowingsystem（aqua か）に基づく共通判定（phase 75）。`is_aqua` / `primary_modifier`（Control ↔ Command）/ accelerator 表記 / `screen_distance`（Tk 9 の単位つきの長さを `winfo_pixels` で）/ `key_label_font_family`（キーボードUIのキーの文字のフォント。aqua では Helvetica）。右クリックは全 OS で `<Button-3>`（切替なし）

計画04で **種類別フォルダ**（`controllers/` / `views/`）へ再編し、View 専用 Widget は
`views/full_view/` / `views/compact_view/` の**所有者フォルダ**へ配置した。

```text
keyseq/presentation/
    app.py                     # Tk ルート・生成と配線（組み立て）・View切替・調整役・dialogs向け契約
    ui_vars.py                 # UiVars: View / コントローラ間で共有する Tk 変数ホルダー（ステータスの表示用 / 全文用を保持）
    controllers/               # 種類別フォルダ
        config_io/             # 構成セット・個別JSONの保存/読込を7クラスへ分割（所有者フォルダ・計画04）
            keymap_set_io.py   # KeymapSetIo: 構成セット+ 専用ヘルパ。`save_keymap_set_to(..., save_as=False)`（名前を付けて保存は `save_as=True`）は保存の開始時に `ConfigService.read_child_save_location` で記録を 1 回読み、`save_location_decision.decide_save_location` で問いかけの要否・`split_base_dir`・付け替えの有無・書く記録を決める（phase 89）。問いかけ `ask_save_location` は `ask_choice` の id（`nearby` / `default` / × / Esc = `dismissed` / 選ばずに消えた = `abort`）を返し、`abort` は中止（`save_keymap_set_to` は書き込まずに `False`。依存の確認の `DEPENDENCY_ABORTED` も同じく中止・phase 85）。付け替える保存（問いかけで nearby）では保存の開始時に `ConfigService.resolve_relocation` で `RelocationPlan`（`application/save_plan.py`・`moved` = 移す子 / `required_parents` = 直接の親）を 1 回だけ作り、行の組み立て（`child_save_rows`・`allow_skip=False`）と計算し直しへ渡す
            save_location_decision.py  # decide_save_location（純関数・phase 89）: 構成フォルダの中か・名前を付けて保存か・読んだ記録・問いかけの関数から `SaveLocationDecision`（`split_base_dir` / `relocate` / `record`）か中止の `None` を返す（`data_schema` §5.4 の表）
            keymap_set_child_save_collection.py  # KeymapSetChildSaveCollector（`KeymapSetIo._child_save`）: 構成セットの保存の子ファイル保存の計画の収集（`_collect_child_save_plan`）・計算し直し・依存の確認（phase 88 task_05_refactor で keymap_set_io.py から移動・提案書 32）。`_relocation_targets_changed` で保存先がずれた行を計算し直しへ回し、`_confirm_recalculated_overwrites` は確認が要る行が無くなるまで計算し直しを繰り返す（確認済みの「行 × 保存先」は聞き直さない・上限は行の数 + 1・phase 88）。phase 90: 付け替えの無い保存でも同じ `relocate_existing` で照合し、一覧に出ない「保存」の子が既存ファイルへ書くとき（`_unlisted_overwrite_rows`）も確認へ回す。`_original_source_paths` で一覧外の行を元の source_path の実在で判定する。通知は付け替えかトリガーセットの保存先の変化で再計算に入ったときだけ
            keymap_set_deferred_parents.py  # DeferredParentTracker（`KeymapSetIo._deferred`）: 見送った親の持ち越し（トリガーセットは見送った時点のメンバー全員の id で追う）。phase 116: 個別保存・個別読込で子の参照先が変わった親も `remember`（`KeymapSetIo.remember_unrecorded_parent`）で加え、`prune` で刈り取る。共有のトリガーセットは覚えたメンバーのうち一覧が未保存の人が 1 人でもいれば解けず、個別読込で共有に加わったメンバーを足す・保存ごとの刈り取り・保存確認のあとの「続ける / やめる」（`ask_choice`）と「やめる」での通知の出し直し（phase 115・正本 §5.8.6・task_03 で keymap_set_io.py から移動・提案書 38）
            startup_io.py      # StartupIo: 起動設定（startup.json）read/write
            hotkey_presets_io.py  # HotkeyPresetsIo: プリセットの即時保存（共通プリセット / 構成セット専用プリセット。唯一の書き手）+ 拒否表示 / 上書き確認の 3 択モーダル
            io_dialogs.py      # IoDialogs: 共有ダイアログヘルパ（保存パス衝突 / ラベル連動）。衝突からの「名前を付けて保存」は保存する種類を受け取り、保存先のフォルダの種類の確認を通す（phase 91）
            destination_kind_confirm.py  # 保存先のフォルダの種類の確認（phase 91・`data_schema.md` §5.8.11）: `ask_save_destination`（save / cancel / abort）と `confirm_save_destination`（bool）。判定は `ConfigPaths`、ダイアログは `choice_dialog.ask_choice` をモジュール経由で呼ぶ。全 7 入口（構成セット・Export・子の別名保存・個別の名前を付けて保存・衝突）がファイル選択の直後に呼ぶ
            import_os_adaptation.py  # Import の OS への読み替えの確認と結果の知らせ（phase 97・`key_input.md` §7.10・`features.md` §4.4）: `current_os_name`（`get_backend().platform_key` から。`sys.platform` は使わない）/ `confirm_adaptation`（askyesnocancel・None = キャンセル）/ `format_adaptation_report`（件数 + 一覧最大 10 行・改行は `\n` 表記）。`keymap_set_io.import_config` が読込の後・runtime へ入れる前に呼ぶ。`export_config` は `source_os=current_os_name()` を渡す
            choice_dialog.py   # ask_choice: 操作名をボタンに表示する選択式モーダルダイアログ（上書き / 別名保存… / キャンセル等）。`abort=` を渡すと結果の初期値が「中止」になり、終了の流れが閉じた窓は ✕ でも `abort` を返す（phase 85）
            keymap_file_io.py  # KeymapFileIo: キーマップ個別 JSON（phase 90: 絞り込み前の `app.data` を `reservation_runtime` として渡し、依存の親の判定も同じ予約で）
            individual_save_recheck.py  # 個別保存（キーマップ・トリガーセット）の共通部（phase 90）: `resolve_targets`（絞り込み前の予約で最終の保存先）・`retarget_rows`・`original_source_paths`（一覧外の行の元パス）・`confirm_recalculated_overwrites`（表示からずれた行・一覧外の行の上書き確認。`rebuild` の閉包は呼び出し元の `rows` をその場で伸ばすことに依存）
            trigger_set_file_io.py  # TriggerSetFileIo: トリガーセット個別 JSON
            sequence_file_io.py     # SequenceFileIo: 出力シーケンス個別 JSON（phase 90: runtime 全体と構成セットのパスを渡して書き込み前の照合・別名保存の中止でラベルを戻す）
            child_save_rows.py      # 子ファイルの共有状況判定と行モデル（判定名 / 表示文言 / 既定アクション）
            child_save_dialog.py    # ChildSaveDialog: 子一覧 / 依存確認 / 再計算先の上書き確認（共有 hover_tooltip を使用）。依存の確認が選ばずに消えたら `DEPENDENCY_ABORTED`（phase 85）
            child_save_columns.py   # ChildSaveColumns: 子一覧の列幅（保存先パスだけ weight）・見出しの境界 3 つのドラッグ・開いたときの大きさと最小の大きさ（phase 44）
            child_save_plan.py      # 行の選択・確定エントリ・既定規則から保存計画を組み立てる（`original_paths` があれば一覧外の行を元の source_path の実在で判定・phase 90）。`build_child_rows` は一覧外の子の確認用の行を一覧と同じ作りで組む
            save_target_snapshot.py # 保存の対象のトリガー一覧の実体と行の並びの固定（capture_all / capture_active）と書き込み直前の照合（snapshot_matches）（phase 43）
            reference_cleanup_io.py # ReferenceCleanupIo: 参照元の掃除のフロー（保存確認→検査→確認→除去→通知）
            orphan_sweep_io.py      # OrphanSweepIo: 未使用ファイルの整理のフロー（保存確認→走査→候補一覧→確認→退避→通知）+ 走査先設定の保存（→ StartupIo）
            quarantine_manage_io.py # QuarantineManageIo: 退避したファイルの管理のフロー（一覧→回の選択→復元 / 削除の確認→実行→通知）
            keymap_set_history_io.py # KeymapSetHistoryIo: 読み込み履歴の記録の単一の口 record() + 履歴ダイアログの開閉と編集 6 メソッド（phase 27・`data_schema.md` §5.12）
        dirty_state.py
        button_width.py        # apply_fixed_button_width: TButton のフォントで文言を測り、ボタンの width を最大文言幅で固定（phase 19）/ apply_combobox_width: 選択欄の width を一番長い項目に合わせる（今の幅が下限・phase 103）
        hook_controller.py
        quit_flow_controller.py # QuitFlowController（app.quit_flow）: App の終了の要求の受け付けと流れの段（phase 85）
        mac_quit_entry.py      # install_mac_quit_entry(app)（phase 104）: aqua のとき `::tk::mac::Quit` を登録し、入口で判定してメニューの「終了」と同じ口へ渡す（ホットキーの記録中〔`capture_accepts_command()`〕は捨てる・phase 107）
        key_capture.py         # SingleKeyCaptureController: 停止キー / トグルキーの記録（記録中の IME = key_capture_ime・phase 60）
        keymap_panel/          # キーマップ管理（所有者フォルダ・phase 34 task_09）
            __init__.py        # KeymapPanelController の再輸出
            keymap_panel_controller.py  # KeymapPanelController: 一覧・選択 = アクティブ化・編集・削除・グレー表示
            keymap_add_flow.py # KeymapAddFlow: キーマップを増やす 3 つの流れ（追加・個別読込・貼り付け）を 1 経路で処理（切替キーのまとめて設定 → 一括確定・アクティブ不変・phase 43）
            keymap_list_edit.py   # KeymapListEditFlow: キーマップ一覧の範囲確定 = アクティブ化・ドラッグ並べ替え（禁止条件・代表の付け替え）・範囲削除・Ctrl+C/V（phase 43）
        layout_controller.py
        pane_layout/           # 詳細表示の幅配分（所有者フォルダ・phase 18）
            __init__.py        # PaneLayoutController の再輸出
            pane_layout_controller.py  # PaneLayoutController: 境界線ドラッグ・最小幅・収まらない場合の適用・幅の保存と復元・最小の高さ（phase 20）
            pane_measure.py    # measure_min_widths: 各枠の最小幅 / measure_header_window_width: ヘッダの要求幅から求めたウィンドウ幅を実ウィジェットから測る / measure_window_min_height: 最小の高さ（ウィンドウの要求高さ − PanedWindow の要求高さ + ceil(H/2)・一時メッセージは 1 行分・phase 58）/ measure_main_area_basis_height: H = 3 枠の「飾り + スクロール領域の中身の要求高さ」の最大。最小幅は各枠のスクロール領域の中身から測り、スクロールバーの要求幅を足す。測る前に 3 枠の `scroll_area.sync()`
        trigger_panel/          # トリガー/出力シーケンス管理（所有者フォルダ・phase 37 task_09）
            __init__.py        # TriggerPanelController の再輸出
            trigger_panel_controller.py  # TriggerPanelController: トリガー一覧・描画・状態表示・アクション編集の委譲
            action_edit.py     # ActionEditFlow: 出力シーケンスの選択・追加・編集・削除・移動
            trigger_row_edit.py  # TriggerRowEditFlow: トリガー行の追加・改名・削除（controller から遅延生成して委譲）
            trigger_list_edit.py  # TriggerListEditFlow: 詳細表示のトリガー範囲移動・削除・コピー/末尾貼り付け（有効行交代の口を使用）
            effective_row_transition.py  # 有効な行の交代の口: 交代するキーに進行中の実行があれば拒否・交代したキーの状態を削除と同じく消す（phase 43）
        call_view_controller.py    # CallViewController: 呼び出し先の表示枠（詳細表示 / 簡易表示の 2 つの置き場〔_CallViewHost〕・開閉はトリガーごとに共有・高さは置き場ごと・要約の問い合わせと描画・境界線の高さの保存。phase 45。置き場ごとの配置役 = `_FullCallViewLayout`〔詳細表示の測定・配置の予約・境界線イベント〕/ `_CompactCallViewLayout`〔簡易表示は配置・ドラッグ・保存を `CompactPaneLayout` へ委ねる〕・phase 48）
        compact_sequence_controller.py  # CompactSequenceController（`app.compact_sequence`）: 簡易表示の出力シーケンス欄の描画（`refresh_actions` から `render`）・見出しの開閉・押した行で離したときだけ次に実行を変える / キー操作（共有処理 `TriggerPanelController.set_next_action_index(idx, refuse_running_callee=True)` を呼ぶ）・押している間の取り消し（phase 48）
        compact_pane_layout.py     # CompactPaneLayout（`app.compact_pane_layout`）: 簡易表示の縦の PanedWindow（トリガー一覧 / 出力シーケンス欄 / 呼び出し先の枠）の配置・ドラッグ・高さの保存を 1 か所で受け持つ（欄の高さは paneconfigure height で明示し、境界を置く前に update_idletasks・phase 48）
        compact_window_controller.py  # CompactWindowController（`app.compact_window`）: 簡易表示のウィンドウの大きさの適用・最小の高さ（`refresh_minimum_height`）・500ms の遅延保存（`compact_window_size`・phase 48）。最小の高さは開いたキーマップの欄を一覧 2 行で数える（`compact_keymap_layout.extra_height()` を引く・phase 96）
        compact_keymap_layout.py   # CompactKeymapLayout（`app.compact_keymap_layout`）: 簡易表示のキーマップ一覧の高さ（既定 4 行・最小 2 行・上限 = 窓の空き）の当て直し（`apply`: 簡易表示へ入る・窓の高さの変化・欄の開閉・フォント変更の後）・境界のドラッグ（伸び縮みはトリガー一覧の欄）・`compact_keymap_view` の保存（離したとき高さが変わった場合のみ・phase 96）
        compact_header_controller.py  # CompactHeaderController（`app.compact_header`）: 簡易表示の上部の「フック」「表示」の枠と「キーマップ」の欄（phase 96）の開閉（見出しのクリック / Tab で選んで Enter・Space〔キー操作ではフォーカスを同じ区画の見出しへ・task_06a〕・閉じる枠の中のフォーカスをトリガー一覧へ・最小の高さの測り直し）と `compact_header_view` の保存（3 つの値・起動時は書かない・phase 58 / 96）。開閉のたびに測り直した後で `compact_keymap_layout.apply()`
        action_list_rendering.py   # build_action_rows / format_next_action_summary: 出力シーケンス一覧の 1 行の文字列と背景色（tkinter 非依存・phase 37）
    views/                     # 種類別フォルダ（__init__.py は空のパッケージマーカー）
        menu_bar.py            # build_menu_bar(app) / bind_menu_shortcuts(app)
        menu_item_state.py     # 制限の間のメニュー項目の状態・ガイド / FAQ の即時（phase 87）
        status_bar.py          # build_status_area(app, parent): ステータス3欄に見切れ時の全文ツールチップ
        full_view/             # 所有者フォルダ
            full_view.py       # FullView: Widget の生成と pack/grid 配置のみ
            hook_frame.py      # FullHookFrame（記録/クリアボタン付き）
            display_frame.py   # FullDisplayFrame
            file_frame.py      # FileFrame
            keymap_box.py      # KeymapBox
            trigger_box.py     # FullTriggerBox（編集ボタン・suppress 付き）
            sequence_box.py    # SequenceBox（一覧と呼び出し先の表示枠を縦の PanedWindow で上下に分ける・phase 45）
            scroll_area.py     # VerticalScrollArea: 3 枠で共通の縦スクロール領域（Canvas + content + Scrollbar・要求の大きさ = 中身・中身の窓の高さ = max(実際, 要求)・収まらないときだけバー・隠すとき先頭へ・`sync()`・`bind_wheel(skip)`〔枠本体と領域の下・一覧は除外〕・phase 58）
            call_view_frame.py # CallViewFrame: 呼び出し先の表示枠の Widget（見出しの Expander・読み取り専用の一覧）/ list_minimum_height（3 行の高さ）。簡易表示からも使う（phase 45）
        compact_view/
            compact_view.py    # CompactView
            hook_frame.py      # CompactHookFrame（表示のみ）
            display_frame.py   # CompactDisplayFrame
            keymap_frame.py    # CompactKeymapFrame: 簡易表示のキーマップ一覧の欄（高さ固定の `list_area` に一覧 + スクロールバー・下端の境界のつまみ `sash`・範囲選択 / ドラッグ / コピー・貼り付け / ダブルクリック / Delete / `<B1-Leave>` は何もしない・phase 96）
            trigger_box.py     # CompactTriggerBox（一覧 + 出力シーケンス欄 + 呼び出し先の表示枠〔縦の PanedWindow・phase 45 / 48〕）
            sequence_frame.py  # CompactSequenceFrame: 簡易表示の出力シーケンス欄の Widget（見出しの Expander・一覧・閉じた見出しの置き場の移動・Tk 既定の選択 / ドラッグ系イベントの無効化・phase 48）
    config_paths.py            # 以下は presentation 直下（複数種から使われる共有モジュール）
    dialogs/                   # ダイアログ群（計画07 項目2 で dialogs.py 1026 行から分割・1クラス1ファイル）
      __init__.py              # 公開面（明示列挙の再輸出のみ。tk / messagebox は持たない）
      action_dialog.py         # ActionDialog（+ キーキャプチャ）。mode = add / edit / edit_loop（phase 37）。種別ごとの表示 = `_sync_capture_ui` → `_sync_type_visibility` / `_sync_hotkey_controls` / `_sync_mouse_visibility`（grid_remove）・非表示の欄からのフォーカス移動 = `_focus_is_hidden_for_type`・初期フォーカス = `_initial_focus_widget`（phase 47）。key_hold のリピート設定の組み直し（phase 52）
      action_control_fields.py # 制御（system）の入力欄の組み立て・値の読み取り・検証（ActionDialog 専用の補助・再輸出しない・phase 37。カウンターの欄は phase 109 で action_counter_fields へ）
      action_counter_fields.py # 種類「カウンター」（画面の上だけ・`counter_group`）の枠: 操作（増やす / リセット / 値を入力 / ファイルの行）・共有のカウンター名と開始値の入れ直し・`load` / `build_result`（保存は counter_inc / counter_reset / counter_text / file_line の今の形・ActionDialog 専用・再輸出しない・phase 109）
      grid_visibility.py       # show_in_grid: grid の表示 / 非表示の切替（ActionDialog・action_control_fields・action_counter_fields で共用・再輸出しない・phase 109 提案書 37）
      coordinate_capture_hint.py # coordinate_capture_hint: 座標の取得の説明の行（FixedHint）を作る（mouse_click・ドラッグ・mouse_scroll・key_hold で共用・phase 103）
      preset_manager.py        # PresetManagerDialog + format_preset_manager_source_labels（純関数）
      preset_dialog.py         # PresetDialog（プリセットの追加・編集）
      trigger_dialog.py        # TriggerDialog（記録ボタンは最大文言幅で固定 = `apply_fixed_button_width`・phase 43）
      keymap_edit_dialog.py    # KeymapEditDialog（1 キーマップの切替キー + ラベルの編集・記録できないキー・`??` を取らない〔`??` は案内の欄に理由・phase 59・全入口共通は phase 60〕・記録ボタンは最大文言幅で固定（apply_fixed_button_width）。phase 43 以降はダブルクリック編集だけで使う。「カーソルグリッドを使う」/「カーソルグリッドを編集…」・phase 56）
      grid_editor_window.py    # GridEditorWindow: カーソルグリッドの編集の窓（KeymapEditDialog の子・フックは親が止める・半透明の全画面・境界のドラッグ・キーの取り込み・OK の検査・phase 56）
      keymap_switch_batch_dialog.py  # KeymapSwitchBatchDialog（切替キーのまとめて設定・記録できないキー・`??` を取らない〔phase 59・全入口共通は phase 60〕・クリアボタンなし・記録ボタンは最大文言幅で固定（apply_fixed_button_width）・行ごとのラベル / 切替キー・検証エラーで閉じずその行へフォーカス・1 行なら見出しを省く・行/スクロール領域/ボタンとバインドの生成は専用メソッド・phase 43）
      layout_delete_dialog.py  # LayoutDeleteDialog
      escape_close.py          # bind_escape_close（Esc に別用途がある 4 ダイアログの Escape 結線。印はクロージャに持つ・提案書 11 / phase 28 task_07）
      orphan_sweep_dialog.py   # OrphanSweepDialog（未使用ファイルの整理の入口・走査先一覧の編集。保存は OrphanSweepIo → StartupIo）
      quarantine_manage_dialog.py  # QuarantineManageDialog（退避したファイルの管理・回のリスト選択 + 復元 / 削除ボタン）
      reference_cleanup_dialog.py  # ReferenceCleanupDialog（確認 1 枚・読み取り専用。header / run_label で文言とボタンを引数化し、掃除 / 退避 / 復元 / 削除で再利用）
      keymap_set_history_dialog.py # KeymapSetHistoryDialog（読み込み履歴・**リポジトリ唯一の ttk.Treeview**〔2 列 / 名前列は stretch=False〕・操作のたびに永続化済みの履歴を読み直して再描画）+ CategoryChooserDialog（コピー先の分類選択・同ファイル内のネストした子）
    keyboard_layouts.py        # レイアウトの読込・検証 / `resolve_layout_key_id_from_scan_code`（走査コード → `id`・レイアウトの `scan_code` と `extra_scan_codes` だけで引く〔行ごとに `scan_code` → `extra_scan_codes`・phase 63〕・フックの実行時 / カーソルグリッドの編集の窓〔`LayoutController` 経由〕/ キーボードUIでキーを記録するときに使う・phase 61 / 62）/ `resolve_layout_scan_code_from_key_name`（キー名 → `scan_code`・最初の行・1〜255・送信用・phase 62）
    keyboard_window.py         # KeyboardWindow: キーボード表示の窓（タイトル表示・縦横比の補正・phase 55）。`_LOOKUP_KEY_BY_ID` = レイアウトの id → 引くキー名（左右の修飾キーを分ける・`alt_gr` → `alt gr`・phase 59）/ 禁止の枠の色 `"prohibited"`・禁止の枠は左クリックで編集しない（phase 59）/ 編集のキーの名前 `_normalize_tk_key` は VK を `get_backend().tk_keys.vk_to_scan_code` で走査コードへ変換してレイアウトだけで引く（`tk_keys.resolve_tk_event_key_name` 経由・phase 75 task_09d）（phase 61・`key_input.md` §7.4・テスト = `tests_ui/test_keyboard_window_scan_code.py`・`tests/test_keyboard_layout_files.py`） / 押下だけのキーの直接置換の枠の色 `"keymap_make_only"`（地 `#e4ebe1`・枠 `#7f9a74`・文字 `#2f4429`・phase 63）
    keyboard_window_size.py    # キーボード表示の縦横比と大きさの計算（tkinter 非依存・phase 55）/ レイアウトごとの最小 `minimum_size(extent)`（1u = 27px・`layout_extent`）・幅の記録の解釈 `parse_keyboard_window_widths`（config.json の `keyboard_window_widths`・phase 69）
    keyboard_key_text.py       # キーの文字合わせの純関数 `fit_key_text`（改行の指定でだけ行に分け、計測の関数を受け取りキーの内側に収まる px を決める・tkinter 非依存・phase 69）
    listbox_utils.py
    listbox_range_drag.py      # ListboxRangeDrag / bind_listbox_range_drag: 対象 4 一覧の連続範囲選択・ドラッグ移動のプレビューと確定・Escape の取り消し・自動スクロール・Tk 既定バインドの置き換え。range_or_index: 有効な選択範囲か代替の 1 行を取得（compact は範囲を無視・phase 43）
    list_clipboard.py          # ListClipboard: 一覧の Ctrl+C / V のアプリ内保管庫（種類つきの写し・構成セットの読込 / 新規作成で空にする・phase 43）
    message_box.py             # messagebox の唯一の入口（phase 75 task_11f・暫定 57 v0.19）: tkinter.messagebox と同じ関数名。parent が無ければ `_default_parent()`（台帳の内側の表示中のモーダル → 表示中のルート → なし）を補い、`modal.enter_message_box()` / `leave_message_box()` で出入りを知らせ（モーダル中と同じく最前面を外す）、showerror / showwarning は `get_backend().window.bring_app_to_front()`（aqua = アプリを前面）。presentation は `from keyseq.presentation import message_box as messagebox`（静的テスト `tests/test_message_box_imports.py`）
    file_dialog.py             # OS のファイル選択の唯一の入口（phase 104・暫定 75）: askopenfilename / asksaveasfilename / askdirectory。開いている間の数（`modal.enter_file_dialog` / `leave_file_dialog`）を増減するだけ。`tkinter.filedialog` の関数は呼ぶ時点で引く（テストの差し替えが効く）。直接の呼び出しは `tests/test_file_dialog_imports.py` が禁止
    modal/                     # 親フォルダ方式のパッケージ（phase 85 task_05_refactor・提案書 31）。`from keyseq.presentation import modal` / `modal.<公開名>` で使う（`__init__.py` は公開名の再輸出のみ）
        __init__.py            # 公開名の再輸出 + `state`
        state.py               # 共有の状態（_active_modals・_custody_window・_app_minimized・_original_close_commands・_global_grab_windows〔phase 86〕など）。テストは `modal.state` を patch する
        modal.py               # grab_modal: モーダル化と破棄時の grab 復元（dialogs/ と controllers/config_io/ の両方から使う）/ 最小化中の grab 預かりと復元時のフォーカス復帰・前面判定は get_backend().window に委譲（台帳と通知・入力先・閉じる操作の保護・メッセージボックスの数・grab_modal）
        minimize_custody.py    # 最小化の預かりと復元（is_app_foreground … install_minimize_grab_custody・_return_grab）。`modal.resolve_grab_holder` へだけ依存する
    child_kind_labels.py       # 子ファイルの種別の文言キーの表 + 親の種類名。kind_label / parent_kind_label の呼出時に shared.i18n.tr で表示名を解決
    reference_cleanup_text.py  # 参照元の掃除の提示テキスト整形（tkinter 非依存・呼出時に翻訳）
    welcome/                   # 初回の Welcome と再表示（phase 73・下の「Welcome とサンプル」）
    help/                      # ヘルプ・バージョン情報・ライセンス（phase 70・下の「ヘルプ」節）
      help_window_controller.py # HelpWindowController: ヘルプの単一性・前面化・いちばん手前のダイアログへの付け替え（phase 83）
      help_window.py           # HelpWindow: 絞り込み欄・タブ・入力欄のフォーカス中だけフックを一時停止・状態の書き出しと復元
      help_tab_view.py         # HelpTabView: 2 段の開閉・本文の選択とコピー・絞り込みの表示とハイライト・状態の書き出しと復元
      grab_handoff.py          # install_grab_handoff: macOS で前面のヘルプと持ち主の間の grab の受け渡し（phase 83）
      help_content.py          # 本文の読込・形式検査とデータ型（HelpContent 等）
      help_filter.py           # 正規化・AND 一致・元の文字位置のハイライト範囲（Tk 非依存）
      help_button.py           # add_help_button: ダイアログ下端の「?」とツールチップ
      help_targets.py          # ダイアログから飛ぶタブと大分類 id の対応
      version_dialog.py        # open_version_dialog: バージョン情報のモーダル
      license_window.py        # AppLicenseWindow / ThirdPartyLicenseWindow / LicenseWindowController: ライセンスの 2 つの窓と単一性・前面化
      third_party.py           # 同梱物の一覧・全文と本体 LICENSE の読込（platforms による OS 絞込）
      content/                 # help_<言語コード>.json（ja・en・de。同じ id・phase 72）/ third_party/（third_party.json + ライセンス全文 26 個・OS ごとの行は platforms）
    screen_grid/               # カーソルグリッド（phase 56・下の「カーソルグリッド」節）
      screen_grid_controller.py  # ScreenGridController: ScreenGridSession と infrastructure / 窓の配線・sync / handle / 失敗時に畳む・on_font_changed
      grid_overlay_window.py   # GridOverlayWindow: 今の画面に 1 枚の透過・クリック素通しの窓（遅延生成）
      grid_editor_panel.py     # GridEditorPanel: 編集の窓の操作パネル（GridEditorWindow の補助・Toplevel・grab しない）
      grid_editor_command_keys.py  # GridEditorCommandKeys: macOS の編集の窓とパネルの Command 付きのキー（`<Command-KeyPress>` / `<Command-Escape>` を受けて記録しない・Cmd+Q で `::tk::mac::Quit` を呼ぶ・`is_leftover_repeat` = Command を先に離した残りのリピートの判定。GridEditorWindow が aqua のときだけ作る・phase 107）
      grid_editor_pointer_focus.py  # install_pointer_focus: macOS でポインタがパネルに入ったらパネルへ・出たらキャンバスへ focus_force（50ms の位置の見張り・編集の窓がいちばん内側でメッセージボックスが無く、本アプリが前面〔`modal.is_own_process_foreground`〕で最小化しておらず両窓が表示中のときだけ・変わり目だけ動かす・GridEditorWindow 専用・phase 86）
      cell_label.py            # マスのキーの描画（中央 / 左上 + 下地・文字の収まり）。カーソルグリッドの窓と編集の窓で共用
    call_view_heights.py       # 呼び出し先の表示枠の希望の高さの検証・既定・表示の高さ（`call_view_heights`・tkinter 非依存・phase 45）
    compact_pane_heights.py    # 簡易表示の 3 段の表示の高さの計算（下の欄の最小を優先・見出しを残す）と `compact_sequence_view` の検証（tkinter 非依存・phase 48）
    compact_header_view.py     # `compact_header_view` の検証（`parse_compact_header_view`: 値ごとに bool 以外は `hook` / `display` は開く・`keymap` は閉じる・dict でなければ同じ既定・tkinter 非依存・phase 58 / 96）
    compact_keymap_view.py     # `compact_keymap_view` の検証（`parse_compact_keymap_view`: 正の int 以外は None）と `fit_keymap_list_height`（最小〜上限へ収める・tkinter 非依存・phase 96）
    compact_window_size.py     # `compact_window_size` の検証と簡易表示の大きさの計算（最小の高さ・主モニタへの切り詰め・tkinter 非依存・phase 48）
    hover_tooltip.py           # HoverTooltip / bind_hover_tooltip: callable の全文をホバーで表示・refresh で差し替え / 閉じる（phase 49）
    status_text.py             # one_line: 簡易表示中のステータス欄・ステータスバーの文言の改行を空白へ（phase 48）/ hook_display_state・HOOK_STATE_LABELS: フックの 3 状態の判定（OFF 優先）と文言。ステータス欄とアイコンで共用（phase 71）
    bundled_paths.py           # bundled_root: 同梱データの基準位置（frozen は _MEIPASS）/ bundled_keylayout_dir: 同梱レイアウト見本 / 各パスの解決を集約・status_icon_dir
    status_icon/               # タスクバーのアイコン（phase 71・下の「メニュー / ステータス」）
      badge_shapes.py          # badge_pixels / pixel_runs: 印の形の画素と行ごとのまとめ（Tk 非依存）・BADGE_COLORS
      status_icon.py           # StatusIcon: 土台の画像の読込・印の合成（失敗は印だけ）・apply(state) でルートの既定のアイコンを差し替え（同じ状態は省略・成功時だけ記録）
      images/                  # app_icon_16.png / app_icon_32.png（サンプル・ユーザーが差し替える）
    pane_width_rules.py        # 詳細表示の幅配分の純関数（保存値の検証・最小幅・可動範囲・収まらない場合の最終値〔ヘッダ幅込み〕・ドラッグ後の最小幅・既定幅と 780 基準・起動時の保存値更新の判定。tkinter 非依存）
    fixed_hint.py              # FixedHint: 記録・取得で文言が変わる説明の行（折り返し・取りうる文言の最大の高さで固定・`show(text)` で替える・phase 103。`dialogs/` に置くと `screen_grid/` からの import が循環する）
    button_width_rules.py      # fixed_button_width_chars: 文言幅の最大 ÷ 「0」1 文字の幅（`font.measure("0")`）の切り上げ（ttk の文字数単位。純関数・phase 19）
    key_capture_ime.py         # KeyCaptureImeTracker / begin_key_capture・end_key_capture: キーの記録中は IME を OFF にする寿命の部品（入口ごとの数と「OFF にした」印・開始 / 終了の冪等・窓自身の `<Destroy>` で終了・既定インスタンスはモジュール変数・phase 60）/ 受け取りの関数 `on_hook_key`・世代・フォーカスの窓への受け渡し `deliver`・記録用のフックの設定 `configure_capture_hook`（phase 66）/ `begin_key_capture(..., accepts_command=)` と、最後に始めた入口の値を返す `capture_accepts_command()`（記録用のフックと `mac_quit_entry` が読む・phase 107）
    capture_field_clipboard.py # block_clipboard_events / unblock_clipboard_events: キーの記録中だけ記録欄のクラスの bindtag を <<Paste>>・<<Cut>>・<<Copy>> を除いた写しの tag に差し替える（phase 94）
    key_capture_hook.py        # KeyCaptureHook: キーの記録中だけ使う suppress フック（レイアウトの行に当たるキーを抑止して名前を渡す・押下中・余韻・前面の判定。infrastructure は呼び出し可能な値で受ける・phase 66）。受け渡しは注入の `dispatch`（False の down は素通し中の集合へ入れ、その up まで抑止しない・素通し中も押下中と同じに数えて解除を待つ・phase 75 task_08）。Command 付きの新しい押下は `accepts_command()` が偽なら素通し中へ（抑止したまま押し続けているキー `_suppressed_down` は除く・phase 107）
    hook_dispatcher.py         # フックのスレッド → UI スレッドの受け渡し（暫定 57 §5.1.1・phase 75 task_08。Tk 非依存）: HookDispatcher（Protocol）/ ImmediateHookDispatcher（after(0)・Windows）/ QueuedHookDispatcher（通常用・優先用の 2 本・上限 64 で False・期限 1 秒で on_discard・世代 invalidate・10 ms ごとの排出・macOS）/ create_hook_dispatcher
    hook_button_texts.py       # フック切替ボタンの文言キー・capture_idle_text / capture_active_text / capture_texts / unknown_capture_key_hint_text の実行時翻訳とキーボード選択幅（phase 72 task_05）
    orphan_sweep_text.py       # 未使用ファイルの整理の提示テキスト整形（警告 / 候補一覧 / 退避結果。呼出時に翻訳。公開文言定数はキー）
    quarantine_manage_text.py  # 退避したファイルの管理の提示テキスト整形（回の一覧 / 復元・削除の計画と結果。呼出時に翻訳）
    keymap_set_history_text.py # 読み込み履歴の表示文言キーと、不在ファイルの名前・確認文・失敗理由等の呼出時翻訳。公開定数は dialogs / config_io の表示時に翻訳（phase 72 task_05）
    already_running.py         # show_already_running: 多重起動の 2 つ目の知らせ（起動設定から言語を決めるだけ・何も書かない・phase 117）
    startup_settings.py        # load_startup_settings: startup.json 読込+型ガード+正規化（config_service 直依存・未知キー全保持・UI通知は on_read_error 注入）
    theme.py                   # フォント/テーマ適用 + coerce_font_delta（フォント差分 -3..+3 正規化の唯一点）
    tk_keys.py                 # Tk のキーイベント → キー名（テンキーは get_backend().tk_keys.numpad_name に委譲・key_hold の左右）・aqua では `Meta_L` / `Meta_R` = Command → `windows`・`Super_L` / `Super_R` = fn → `??`（`tk_platform.is_aqua(event.widget)`・phase 75）/ `is_unresolved_capture_key`（`??`・phase 60）/ `resolve_input_key_name(event, owner)`（**入力側の記録の名前**・phase 105・`owner.layout` から配列を引く・`key_input.md` §7.4。テンキー → 配列の走査コード〔テンキー名は採らない〕→ 修飾なしの文字 → `normalize_tk_key_event`。`??` と keycode が無い / 0 のイベントは文字で決めない。グリッド・トリガー・停止 / トグル・切替キー 2 か所が使う）/ `resolve_tk_event_key_name(event, layout)`（keycode → 走査コード → レイアウトの id・既知の keysym とテンキー以外・引けなければ空・キーボードUIが使う）/ `resolve_modified_char_key_name(event, resolve_name)`（`event.char` が非 ASCII 1 文字・keysym が非 ASCII 1 文字 / `U....` のときだけ keycode から物理キーを引く = レイアウトの走査コード → `vk_to_char`・記号 1 文字は `KEY_SYMBOLS` を逆引きして単語名・hotkey の記録と key_hold の「1キーを記録」が先に呼び、空なら従来の正規化・Mac の Option の文字・Windows の AltGr / 非 ASCII の文字・phase 75 task_09d）
```

- **FullView と CompactView で Widget は共通化しない**（部品構成・配置が異なるため View ごとに専用 Widget を持つ）。
  クラス名は `Full` / `Compact` 接頭辞で衝突を避ける。
- 各 Widget は `ttk.LabelFrame` を継承し `__init__(self, parent, app)` で生成する。
  Widget からコントローラへの参照は `app.<コントローラ名>` 経由。

---

## 主な責務

### App

- Tk ルートウィンドウ管理（title / geometry / topmost / フォント適用 / 終了処理）
- 起動時の表示（フェーズ外・2026-12-10・`features.md` §4.6「起動時の表示」）: `super().__init__()` 直後に `-alpha` 0。`reveal_startup_window()`（1 回だけ `-alpha` 1.0・保険タイマーを `after_cancel`・`TclError` は吸収）を `pane_layout.apply_initial_widths` の `finally` が呼ぶ。保険 = `__init__` 末尾で `after(STARTUP_REVEAL_FALLBACK_MS=3000, reveal_startup_window)`（初回起動の Welcome より後に予約）。テスト = `tests/test_startup_reveal.py`・`tests/test_pane_layout_initial_apply.py`
- 生成と配線（各サービス・コントローラの生成。コールバックはラムダで包み、実行時に `self.<コントローラ>.…` を解決）
- View切替（`show_full_view` / `show_compact_view` と geometry の退避・復元）。`show_full_view` は表示内容の更新（選択同期・出力シーケンス一覧・ステータス）を済ませてから末尾で `pane_layout.on_full_view_shown()` を呼ぶ（最小の高さを 1 行のステータスで測るため・phase 20）。geometry の復元の前に `pane_layout.release_window_min_size()` で簡易表示の最小を外す（残ると復元した高さがそこで止まる・phase 58）。`show_compact_view` は逆に、ステータス欄・ステータスバーを 1 行化してから `compact_window.apply()` で大きさと最小の高さを当てる（簡易表示の 2 行のステータスで測るため・phase 48）
- 調整役メソッド（キャプチャ相互排他: `toggle_stop_key_capture` / `start_stop_key_capture` / `toggle_toggle_key_capture` / `start_toggle_key_capture`、ダーティ既定解決: `mark_keymap_dirty` / `mark_sequence_dirty`、フラッシュメッセージ、`_sync_control_vars_from_data`）
- hook キーの個別指定（`spec_detail/data_schema.md` §5.9）: `toggle_hook_keys_individual`（Var → data + dirty +
  ON→OFF で個別値を退避 / OFF→ON で復元・退避が無ければ両キーを `""`。フラグを data へ書いた**後**に
  `apply_global_hook_key_defaults` を呼ぶ）と `discard_retained_hook_keys`。
  退避先は **App の `_retained_hook_keys`**（`app.data` に持たないためスキーマ・保存経路に影響しない）。
  data → Var の同期は `_sync_control_vars_from_data` の 1 本（**ここに退避の破棄を入れない**）
- プリセット（`spec_detail/data_schema.md` §5.10）: `save_hotkey_presets(presets, *,
  individual=None, loaded_presets=None, on_overwrite_conflict=None) -> bool` が確定点。
  **書き込み前の判定はここに 1 本化されている**（順序は §5.10.3 のとおり
  **保存先算出〔`resolve_hotkey_presets_save_path`〕→ 拒否判定〔`individual_hotkey_presets_save_rejection_reason`〕
  → 上書き確認〔`describe_individual_hotkey_presets_overwrite`〕→ `hotkey_presets_io.write_presets`**）。
  **判定は application・モーダルは presentation**（`on_overwrite_conflict` は
  `"overwrite" / "adopt" / "cancel"` を返すコールバックで、**`overwrite` 以外は書かずに `False`**）。
  **成功したときだけ** `app.data` へ反映する（`PresetManagerDialog.on_ok` は戻り値が真のときだけ閉じる）。
  **プリセットの内容編集は構成セットを dirty にしない**が、
  **`hotkey_presets_path` の値が変わったとき / 個別フラグを切り替えたときは dirty にする**（§5.10.3）
  - 切替 UI は `PresetManagerDialog`（`dialogs/preset_manager.py`）。
    「この構成セット専用にする」チェックと保存先表示を持ち、
    **トグルでの一覧の読み直し（`_reload_presets_for_individual_toggle`）・破棄確認・
    OFF で開いた時点の一覧確定・「既存を読み込む」での差し替え**は**すべてダイアログ内の表示**に閉じる。
    **runtime へ反映するのは OK のときだけ**（§5.8.8 の P1。プリセット単独の注入 API は作らない）。
    **破棄確認の比較基準（直近に読み込んだ一覧）も差し替え時に更新する**
    （更新し忘れると「既存を読み込む」の後の OK で確認が再発する）
- dialogs 向け契約（`validate_hotkey` / `_dialog_result` / `open_preset_manager`）・`_perform_action`（`SequenceRunner` へ注入。executor の戻り値を返す・phase 31）と、状態依存でパスを詰め替える薄メソッド（`suggest_keymap_set_dialog_path` / `suggest_keymap_set_dialog_dir` / `keymap_set_file_stem`）
  - `validate_hotkey` は**検証ロジックを持たず** `HotkeyService.validate`（application）への**薄い委譲**（実体は下記 HotkeyService / `domain/hotkey.py`）。dialogs 契約維持のため残す
- 配線用の薄いヘルパ（`_get_send_guard_count` / `_find_trigger_by_key` / `_find_keymap_target` / `_find_keymap_switch_target_id`）
- 起動時に設定フォルダ骨格
  （`config/user/{keymap_sets,keymaps,trigger_sets,hotkey_presets,hotkey_presets/global,sequences,exports}`。`exports` だけは作れなくても warning を残して続ける・phase 91）を
  `config_service.ensure_split_config_dirs` で一括作成する。**`config/config.json` は起動時に書かない**
  （最初に設定が永続化された時点で作成。構成セット保存 / フォント変更 / 起動時読込先の指定）
- 分離JSONの現在の構成セットパス（keymap_set_path）・startup 設定を保持
  - `keymap_set_path` は「新規作成 / Import 成功 / 起動時に stored セットが読めない」の 3 経路で**空**になる
    （＝ファイルなし。次の保存が別名保存になる。仕様は `spec_detail/data_schema.md` §5.4）
  - 起動設定の**読込ロジックは持たず** `startup_settings.load_startup_settings`（presentation・`config_service` 直依存）へ委譲し、
    UI 通知（`messagebox`）だけを `on_read_error` ラムダで注入する（`__init__` 内）。フォント差分の正規化は `theme.coerce_font_delta`
- フォントサイズ設定（`_ui_font_delta_pt` を App 保持）: `_apply_font_delta`（状態更新・`apply_global_theme`・`startup_io.write_startup` 永続化）と
  `set_ui_font_delta`（メニュー再構築 `build_menu_bar` のみ + フラッシュ通知）に分割。差分なしは早期 return（`bind_menu_shortcuts` は呼ばない）

### UiVars（ui_vars.py）

- View / コントローラ間で共有する **Tk 変数（StringVar / BooleanVar / IntVar 等）のホルダー**。
  App 生成直後に 1 度だけ作られ、差し替わらない（`app.ui_vars.<変数名>` で参照）。
- **App private を直読みしない**: `ui_font_delta_var` の初期値は `__init__(self, master, ui_font_delta_pt: int, ui_language: object = None)` の
  引数で受け取る（`master._ui_font_delta_pt` の直読みを廃止）。`ui_language_var` = 保存済みの言語を `resolve_language` した値（メニュー「Language」のチェック・phase 72）。他の初期値は `master.data.get(...)` から取得。
- **`AppState`（application 層）とは別物**。UiVars は Tk に依存する presentation 層の部品であり、
  選択インデックス等のアプリ状態は引き続き `AppState` が持つ。混ぜない。
- ステータス3欄は表示用の `status_var / file_status_var / flash_message_var` と、1 行化前の全文用の `status_full_var / file_status_full_var / flash_message_full_var` を対にして保持する（phase 49）。
- 停止 / トグルキーは `stop_key_var / toggle_key_var` を保持する。Full / Compact の読み取り専用 Entry は同じ変数を共有し、キー名そのものを表示する（phase 75・task_09e）。
- Tk 変数はアプリ生存中に差し替わらないため、Widget・コントローラがコンストラクタで受け取って保持してよい。
- `hook_keys_individual_var`（BooleanVar）は **full / compact が同一インスタンスを共有**する
  （compact 側は `state="disabled"` の表示専用）。

### コントローラ（controllers/）

計画02で App の責務を以下のコントローラ／ヘルパへ分割し、計画03で **views / dialogs / keyboard_window は
App の委譲メソッドを介さず、コントローラを `app.<名前>`（`app.keymap_set_io` / `app.hook` / `app.layout` /
`app.keymap_panel` / `app.trigger_panel` / `app.dirty_tracker` / `app.stop_key_capture` /
`app.toggle_key_capture` / `app.paths`）経由で直接参照する**ようにした（App から委譲ボイラープレートを削除）:

- ConfigPaths（config_paths.py ※presentation 直下）: 設定ファイルの配置規約とパス解決。phase 117: 設定のルートを求める `resolve_config_root(identity)`（`App` と `main.py` で共用）。phase 91: 保存先のフォルダの種類の判定 `classify_save_destination`（`SaveDestinationKind` = アプリの設定フォルダか・当たった種類・起動設定のファイルか）と確認の要否（同モジュールの関数 `needs_kind_confirmation`・`data_schema.md` §5.8.11）、Export の初期フォルダ `suggest_export_dialog_dir`・初期のファイル名 `suggest_export_filename`
- DirtyStateTracker（controllers/dirty_state.py）: 未保存状態の一元管理（phase 34: トリガーセットの状態はキーマップ要素の内部キーが正・実体を省略したらアクティブの実体。移行先キーマップの未保存化 `mark_migrated_keymap_dirty`）
- SingleKeyCaptureController（controllers/key_capture.py）: 停止キー/トグルキーのキャプチャ。
  **hook キーへの書き込みは `_apply_key` の 1 本のみ**（capture / clear の双方がここを通る）。
  個別指定 ON = `app.data` 更新 + Var 反映 + dirty / OFF = `startup_io.write_global_hook_keys` で
  config.json を更新し**成功時のみ** `app.data` と Var を確定する。OFF 経路は
  `dirty_tracker.capture_dirty_snapshot` / `restore_dirty_snapshot` を `try`/`finally` で使い、
  例外経路でも構成セットを dirty にしない（仕様は `spec_detail/data_schema.md` §5.9.4）。
  記録ボタンは `register_widgets` 時と `apply_fixed_button_width()` で最大文言幅に固定する（phase 19）。
  App の `_apply_fixed_button_widths()` が HookController と 2 つのキャプチャの幅を当て直す（`_apply_font_delta` で `apply_global_theme` の後・`pane_layout.on_font_changed()` の前）
- config_io/（controllers/config_io/）: 構成セット・個別JSONの保存/読込フローを**7クラスへ分割**（計画04で `config_io_controller.py` を廃止）。App が各クラスを直接公開し、`app.<名前>.<method>` で参照する:
  - KeymapSetIo（keymap_set_io.py = `app.keymap_set_io`）: 構成セットの new/save/save_as/load/import/export/restore + 起動構成セット指定・読込データのUI適用。子ファイル保存の計画の収集は `self._child_save`（`KeymapSetChildSaveCollector`・keymap_set_child_save_collection.py）に委ねる（テストの差し替えも `keymap_set_io._child_save` を対象にする）。見送った親の持ち越しと保存確認のあとの確認は `self._deferred`（`DeferredParentTracker`・keymap_set_deferred_parents.py・phase 115）
    - 新規作成は `keymap_set_path` を空にし、`save_keymap_set` は空パスなら `save_as` へ委譲する（別名保存の初期名は `keymap_set.json`）。Import 成功時は**無条件で**空にする
    - **全体既定の注入（`config_service.apply_global_defaults`）を呼ぶのは入口台帳の 5 経路**
      （E1 `App.__init__` / E2 `new_config` / E3 `restore_default` / E5 Import /
      E4 起動時の空データフォールバック〔StartupIo〕）。**hook キーとプリセットをこの 1 本で供給する**。
      **runtime を新規化・置換する入口を増やしたらここも足す**（漏れるとその経路だけ供給されない）。
      台帳と供給規則は `spec_detail/data_schema.md` **§5.8.8**（通常読込 L1〜L3 は経由しない /
      再正規化 N1 は供給不要 / **単独注入が残るのは ON→OFF だけ**）
    - **個別値の退避（`app._retained_hook_keys`）の破棄点は 4 箇所**: `save_keymap_set_to` の
      **保存実行の直前**（`save_runtime_data` 呼び出し前）/ `apply_loaded_data_to_ui` の先頭 /
      `new_config` / `restore_default`
    - 保存成功時は `config_service.save_runtime_data` が startup payload ごと `config/config.json` を書き直す（`write_startup` は経由しない）。`startup_entry_loaded`（キーワード専用・既定 False）を `save_runtime_data` → `build_split_save_payloads` → `build_startup_payload` へ渡し、application の `build_startup_payload` が既存の非空文字列かつ読込成功なら `keymap_set_path` を据え置き、それ以外は保存先へ更新する。他キーは従来どおり保存する
  - StartupIo（startup_io.py = `app.startup_io`）: 起動設定（`config/config.json`。旧 `settings/startup.json` は読込フォールバックのみ）の read/write
    - `entry_loaded`（初期 False）は起動エントリの読込成功の事実のみを保持し、更新要否は判定しない。起動読込成功 / 構成セット保存成功 / メニューでの起動対象指定成功の 3 契機で True にする（`write_startup` 自体では変更しない）
    - 起動時は stored `keymap_set_path` が実在すれば読み込み、無い / 読めない場合は**無言で空データ起動**し `keymap_set_path` を空にする
    - `write_startup(data) -> bool`（成功 True / 例外捕捉で False・`showerror` は従来どおり）と
      `write_global_hook_keys(*, stop_key, toggle_key) -> bool`（hook キーの全体既定書き込み）。
      **全体既定を書くのはこの 1 本のみ**。ConfigService 側に read-modify-write な保存 API を
      作らない（`_startup_settings` と config.json が乖離すると次の `write_startup` が hook キーを消す）
    - `write_environment_settings(updates) -> bool`（phase 98）: キーボード配列などの 5 キーのうち `_startup_settings`（正規化済み）と違うキーだけを 1 回の `write_startup` で書き、成功したら `_startup_settings` と runtime に当てる（失敗時は当てない・呼び出し元が画面の部品だけ戻す）
    - `write_startup` の保存失敗表示（`showerror`）は `hook.suspend_hook_for_dialog()` → `finally: resume_hook_after_dialog()` で囲む
      （表示中はフック停止。フォント変更・幅の保存など全呼び出し元に効く。phase 18）
  - HotkeyPresetsIo（hotkey_presets_io.py = `app.hotkey_presets_io`）: プリセットの即時保存。
    `write_presets(presets, *, stored_path) -> bool`（**空文字なら共通プリセット / 非空なら構成セット専用プリセットのファイル**。
    成功 True / 例外捕捉で `showerror` + False）。
    **プリセットファイルを書くのはこの 1 本のみ**（保存カスケードは書かない。
    仕様は `spec_detail/data_schema.md` §5.10.3）。
    保存先の**拒否理由の表示**（`show_save_path_rejection`。`reserved_dir` / `global_conflict` の 2 文言）と
    **上書き確認の 3 択モーダル**（`confirm_overwrite` → `"overwrite" / "adopt" / "cancel"`）も持つ。
    3 択は `messagebox` で表現できないため **`child_save_dialog.py` と同型の自作 Toplevel**。
    **保存先が読めない（破損）ときは「既存を読み込む」を出さず 2 択**にする
  - IoDialogs（io_dialogs.py = `app.io_dialogs`）: 共有ダイアログヘルパ（保存パス衝突解決 / ラベル連動ファイル名）
  - KeymapFileIo（keymap_file_io.py = `app.keymap_io`）: キーマップ個別 JSON の保存/読込
  - TriggerSetFileIo（trigger_set_file_io.py = `app.trigger_set_io`）: トリガーセット個別 JSON の保存/読込
  - SequenceFileIo（sequence_file_io.py = `app.sequence_io`）: 出力シーケンス個別 JSON の保存/読込
  - 離れたパスの一覧 V への記録（phase 93・`data_schema` §5.8.2）: presentation は ConfigService の委譲メソッドを呼ぶだけ。呼ぶ箇所 = トリガーセットの個別読込（`trigger_set_file_io.py` `record_vacated_trigger_set_replacement`）/ 出力シーケンスの個別読込（`sequence_file_io.py` `record_vacated_rows_leaving`）/ キーマップの削除（`keymap_panel_controller.py` `record_vacated_keymap_removal`）/ 行の削除・差し替え（単一・範囲。`effective_row_transition.py` `record_vacated_rows_leaving`）/ キーマップの個別保存（`keymap_file_io.py` `merge_vacated_paths`）。保存の記録は application 側で行う
  - **子ファイル保存（Phase β。仕様は `spec_detail/data_schema.md` §5.8）**: 保存計画は
    **presentation が決定し application が実行する**（application に tkinter 依存を持ち込まない）
    - child_save_rows.py: 保存先の `_parent_refs` と現在の親ファイルから**共有状況を判定**し、行モデル
      （判定名 / 表示文言 / 既定アクション）を組み立てる。**分岐は判定名で行い、表示文言では分岐しない**
    - ChildSaveDialog（child_save_dialog.py = `app.child_save_dialog`）: 子一覧ダイアログ・
      依存確認（4 択）・再計算先の上書き確認。見切れたセルの全文表示は共有部品 `hover_tooltip.bind_hover_tooltip` を使う
      子一覧は見出し・全行・ボタンの高さで開き、タイトルバー込みで画面の高さの 6 割を上限とする（最小高さ優先）。
      見出しは一覧の上の独立 frame（スクロール領域外）に置き、canvas と同じ grid 列で幅を揃える。
      `child_save_columns.py` が見出し・一覧共通の列幅・最小サイズと見出しの3境界のドラッグを担当し、保存先パスだけ weight=1 で幅の変化を受け持つ。
      対象名の上限は OPENING_WIDTH（960px）基準の一覧幅の3割。最小幅が画面を超えるときは対象名・共有状況・種別の順に縮める（操作列は固定、各列の最小幅でも収まらない場合は受容）。
    - child_save_plan.py: 一覧の選択 > 確定エントリ > 既定規則（保存先に実体があれば保存しない /
      無ければ保存。source_path を持つ移さない子は元の source_path の実在で・phase 90）の優先順位で `SavePlan` を組み立てる
    - **カスケードが書くのは startup / 構成セット / トリガーセット / 出力シーケンス / キーマップ**。
      **プリセットは書かない**（§5.10.3。書き手は `HotkeyPresetsIo` の 1 本）
    - KeymapSetIo が上記を束ね、`config_service.save_runtime_data` へ計画を渡す。
      束ねる本体は `_collect_child_save_plan`（**保存計画が確定するまでのループ**）で、
      1 周は「行と保存先の収集 → 子一覧ダイアログ → 保存先が変わったなら再計算と上書き確認 →
      依存確認（トリガーセット）」の並び。各ステップは private メソッドへ分割済み（計画05 項目 2）。
      **依存確認で「選び直す」が選ばれた場合はモジュール定数 `_RETRY` を返して一覧へ戻る**
      （戻り値がキャンセル / 再試行 / 確定の 3 系統あるため `None` と区別する）
  - **参照元の掃除（phase 10。仕様は `spec_detail/data_schema.md` §5.8.1）**:
    - ReferenceCleanupIo（reference_cleanup_io.py = `app.reference_cleanup_io`）: **フローだけ**を持つ。
      未保存なら保存確認 → **いいえ / 保存失敗なら検査もせず終了** → 検査 → **対象 0 件なら一覧を出さず通知** →
      確認ダイアログ → **キャンセルなら 1 件も書かない** → 除去 → 結果通知。**runtime・dirty は変えない**
    - 検査・除去は `config_service` へ委譲し、文言は `reference_cleanup_text` が呼出時に翻訳して組み立てる
      （**このクラス自身は検査・除去・文言のロジックを持たない**。0 件の分岐だけはフロー側にもある）
    - ReferenceCleanupDialog（dialogs/reference_cleanup_dialog.py）: 読み取り専用の一覧 + 実行 / キャンセル。
      `tk.Toplevel` 継承。**フックの停止はウィンドウを渡して行い、解除は破棄時に自動**
      （`layout_delete_dialog.py` と同型。`destroy()` override は持たない）。
      **`result` の既定は `False`**（× / Esc で実行しない）
    - reference_cleanup_text.py（presentation 直下）: 提示テキストの整形（**tkinter 非依存・呼出時に翻訳**。
      `dialogs/` に置くと `__init__` が tkinter / pynput を巻き込むため直下）
    - **メニュー配線は `views/menu_bar.py` の設定メニュー 1 行**
  - KeymapSetHistoryIo（keymap_set_history_io.py = `app.keymap_set_history_io`）: 構成セットの読み込み履歴
    （phase 27・仕様は `data_schema.md` §5.12）。**記録の単一の口 `record(path)`** と履歴ダイアログのフロー。
    - **記録の呼び出し点は 3 経路**: パス指定の共通読込入口 `KeymapSetIo.load_keymap_set_path` /
      起動時に読む構成セットの指定 / 構成セットの保存成功。**起動時の自動読込では呼ばない**（§5.12.3）。
      `record()` は**境界で例外を握って `(False, 理由)` へ変換する**（呼び出し点がいずれも既存の `try` の
      内側にあり、漏らすと「成功した保存を失敗と表示」「読込済みデータを捨てて空起動」になるため）
    - 編集 6 メソッド（分類の追加 / 名前変更 / 削除 / 分類へコピー / 直近の削除 / 分類内の削除）は
      **毎回ディスクから読み直し → `domain/keymap_set_history.py` の純関数 → 保存成功時のみ `(True, "")`**。
      比較キーは `ConfigService.canonical_path`（presentation で `normpath`/`normcase` を組まない）
    - `KeymapSetIo.load_keymap_set_path(path)`: **パス指定の共通読込入口**（メニュー読込と履歴ダイアログの
      双方が使う。成否を `KEYMAP_SET_LOAD_OK` / `..._FAILED` で返す）
    - **メニュー配線は `views/menu_bar.py` のファイルメニュー 1 行**（「読込（構成セット）…」の直後）
- LayoutController（controllers/layout_controller.py）: キーボードレイアウトと KeyboardWindow 管理・キーボードUIの前面化と一時解除の監視（phase 55）/ 走査コード → キー名 `resolve_key_name_from_scan_code`・キー名 → 走査コード `resolve_scan_code_from_key_name`（どちらもレイアウトの写し `_active_layout` を 1 回読むだけ・`App` が後者を `InputGateway` へ注入）/ 写し `_active_layout`（phase 65・不変の `KeyboardLayout`・初期値は組み込みの既定・`get_current_keyboard_layout` もこれを返す〔ファイルを読み直さない〕・差し替えは `_refresh_active_layout` を `sync_keyboard_layout_controls` が id を決めた直後に毎回〔UI スレッド〕）/ レイアウトの読み直し（起動・追加・削除・構成の読込〔`App._sync_control_vars_from_data`〕・ドロップダウンの選択 `on_keyboard_layout_selected`〔同じレイアウトでも `reload_keyboard_layouts`・phase 65〕）・選ぶ id の変更の前に `held_inputs.release_all`（`_release_held_inputs_before_layout_change`）/ デバッグ出力（`debug_jis_special_key_events`）の対象 = 走査コードが選んでいるレイアウトの `scan_code`・`extra_scan_codes`（phase 63）を持つ行に当たる押下（phase 62）/ テスト = `tests/test_layout_controller_scan_code.py`・`tests/test_keyboard_layout_files.py`・`tests/test_input_gateway_send.py`
- PaneLayoutController（controllers/pane_layout/ = `app.pane_layout`）: 詳細表示の幅配分（仕様は `spec_detail/features.md` §4.6「詳細表示の幅配分」・
  `data_schema.md` §5.4）。計算は `pane_width_rules.py` の純関数、最小幅の実測は `pane_measure.py`。
  - 初回適用（FullView の `PanedWindow` の最初の `<Configure>`）: 最小幅とヘッダ幅の実測 → 保存値の検証 or 既定幅（780 基準）→ 一括適用 →
    **有効な保存値（切り詰め前）が適用後のウィンドウ幅より狭ければ、適用後の幅を 1 回 `write_startup`**（`startup_window_width_to_save`・phase 19）。
    終わりに（失敗しても `finally` で）`app.reveal_startup_window()` を呼ぶ（起動時の透明化の解除・下記 App「起動時の表示」）
  - **ヘッダ幅** `header_window_width`: `header_area.winfo_reqwidth()` + 外側の余白。最小幅を測る 3 箇所（初回適用 / `on_font_changed` の非簡易表示経路 / `on_full_view_shown` の再測定）で一緒に測り保持する。
    ボタン幅の固定（App が先に行う）→ `update_idletasks` → 測定の順
  - ドラッグ: サッシュ上の左ボタンだけを個別バインドで処理し `"break"`（可動範囲の制限・中ボタン無効）。移動は `after_idle` で間引き、
    離したときに接する側の希望幅を更新して `startup_io.write_startup` で `full_view_pane_widths` を保存
  - `apply_layout`: 収まらない場合の最終値を `resolve_layout(..., header_window_width=)` で計算して `wm minsize` / geometry / 両端の幅を 1 回で適用
    （ウィンドウ最小幅 = max(メイン, ヘッダ)・縮小目標 = max(画面幅, ヘッダ)）。ドラッグ後の最小幅は `window_min_width_after_drag`（縮小規則を通さない）。
    **最小の高さ** `window_min_height`: `apply_layout` の前半は保持している前回の値を `minsize` に使い、幅を変える geometry の高さを max(現在, 前回の最小) にする。
    末尾（両端の `paneconfigure` の後）で `measure_window_min_height` により測り直し、normal 状態で「現在の高さ < 新しい最小」または「新しい最小 < 前回の最小」なら
    `geometry(現在の幅x max(現在の高さ, 最小))` で Tk の記憶する高さを確定させてから（広げた高さ・最大化解除で広がった高さが後で縮まない）`minsize(最小幅, 最小の高さ)`。
    ドラッグ後の `minsize` も同じ高さを使う（phase 20）。
    `on_font_changed`（簡易表示中は印だけ）/ `on_full_view_shown` / `release_window_min_size`（簡易表示へ入る前 / 詳細表示へ戻るときの高さの復元の前・phase 58）を App が呼ぶ
  - **自動決定幅** `_auto_window_width`: 初回適用後は常に、`apply_layout` で geometry を変えたときだけ記録。
    ユーザーが幅を変えたと判定したら無効化（`None`）する
  - **ウィンドウ幅の保存**: App の `<Configure>`（App 自身・幅の変化のみ）で 500ms 後に `_save_window_width` を予約し直す。
    **判定は予約の実行時**（`wm_state() != "normal"` / 簡易表示中 / 初回適用前は何もせず自動決定幅も触らない →
    自動決定幅と同じなら書かない → 異なれば無効化 → 保存値と同じなら書かない）。
    予約は `on_close`（`cancel_window_width_save`）と App の `<Destroy>` で取り消す。**終了時には書かない**
- KeymapPanelController（controllers/keymap_panel/keymap_panel_controller.py）: キーマップ管理パネル。`refresh_keymap_list_ui` は詳細表示と簡易表示の両方の一覧を同じ行で描く（簡易表示は有効な行だけ選択・phase 96）。簡易表示の一覧の選択 = `on_compact_keymap_list_select`（有効化）・離した後の起点の合わせ直し = `sync_compact_keymap_active_row`。追加フローは `KeymapAddFlow`（同フォルダ `keymap_add_flow.py`）へ委譲
- TriggerPanelController（controllers/trigger_panel/trigger_panel_controller.py）: トリガー/出力シーケンスパネルとステータス表示。アクション編集は `ActionEditFlow`（同フォルダ `action_edit.py`）、詳細表示のトリガー範囲操作は `TriggerListEditFlow`（`trigger_list_edit.py`）、トリガー行の追加・改名・削除は `TriggerRowEditFlow`（`trigger_row_edit.py`）へ遅延生成して委譲。編集再描画では範囲と下線の行を維持し、実行による選択は単一選択へ戻す
- HookController（controllers/hook_controller.py）: フック開始/停止・サスペンド・入力イベント入口。終了の流れの口 = `hold_for_quit`（一時停止を 1 つ持ち開始を断る印を立てる・印は例外でも立てる）/ `release_for_quit`（印があればその 1 つだけ外す）。`start_hook` は `_shutting_down` か印の間は何もしない（phase 85・`key_input.md` §7.2）
- QuitFlowController（controllers/quit_flow_controller.py = `app.quit_flow`・phase 85・`features.md` §4.6「モーダルの間の終了」）: `request_quit()` が App の ✕（`app.py` の `WM_DELETE_WINDOW`）とメニューの「終了」の入口。受け付け（流れの途中 `_pending` / `_active`・`app._closing`・`modal.message_box_open()` なら捨てる。`on_close` の処理中は `on_close` が先に `_closing` を立てるのでここで捨てる）→ モーダルでなく `wm_state()` が `iconic` でなければ `on_close` を直に呼ぶ / それ以外は段を `after` で予約: `_prepare`（`menu_commands.hold` / `discard_quit`・`hook.hold_for_quit`）→ `_close_next` / `_close_window` / `_observe`（窓ごとに `modal.mark_closed_unchosen` → 観測の予約を先に入れて `modal.close_with_original` を 1 回・`_called` で 2 回呼ばない）→ `_restore`（`wm_state` が `iconic` なら `deiconify`）→ `_wait_restored`（`iconic` でなく `modal.app_minimized()` も偽になるまで 50 ms ごと・2 秒で打ち切り）→ `_confirm`（メッセージボックスなら待つ・台帳に窓があれば `_close_next` へ戻る・`on_close`）。`_abort` = 世代を進めて印を外し `release_for_quit` → `discard_quit` → `resume` → `modal.present_innermost`。段の例外はログして中止。App の窓の状態は `wm_state()` で見る（`App.state` は `AppState`）。phase 87 = `in_progress`（`_pending` / `_active` / `_confirming`〔`_confirm` の `on_close` の間・`finally` と `_abort` で戻す〕）と `on_state_changed`（App が `apply_menu_item_state` を渡す・受け付けの直後と `_abort` の最後に呼ぶ・例外はログ）
  - macOS の Cmd+Q・Dock の「終了」・ログアウト（phase 104・`features.md` §4.8「OS からの終了の要求」）: `controllers/mac_quit_entry.py` の `install_mac_quit_entry(app)` を `app.py` が `WM_DELETE_WINDOW` の直後で呼ぶ。`app.tk.createcommand` で登録し、handler は確定後の無操作 → 捨てる条件 → `menu_commands.defer_quit(request_quit)` の順。例外は外へ出さずログに残す
  - phase 75 task_10: 開始前に gateway の障害 listener を設定し、停止・開始失敗時に外す。稼働中の障害は過負荷と同じ優先経路で 1 回だけ停止（古い稼働番号は無視）。権限がなければ操作名付き選択ダイアログでアクセシビリティ設定を開く案内、あれば `hook.tap_failure.*` を通知。権限不足による開始失敗も `HookCoordinator.start` の `on_permission_required` から UI スレッドへ予約して同じ案内を表示。自動再開はしない。`HookCoordinator` は登録失敗で両 OS とも False を返し、通常の失敗は従来の `install_failed`、`PermissionError` は権限案内（callback がなければ `on_error`）へ渡す。
  - `HookController(app, dispatch=None)` はフックスレッドの通常入力と make-only の UI 予約を注入された `HookDispatcher` に渡す（`None` は `ImmediateHookDispatcher(app.after)`）。App は `backend.queued_hook_dispatch` で `create_hook_dispatcher` を 1 つ作り `self.hook_dispatcher` に置き、`KeyCaptureHook` にも `dispatch` を渡す・`on_close` で `close()`。他の UI 予約は従来どおり。
  - phase 75 task_08（暫定 57 §5.1.1）: 稼働番号（`start_hook` で登録前に進める）・切替の予約番号（`SelectKeymapAction` の `on_discard` は番号一致時だけ切替中の印を下ろす）・過負荷の印。`StopHookAction` は `priority=True` で稼働番号が違えば何もしない。`dispatch` が `False` なら印を立てて素通しし、停止を優先で 1 回だけ渡して `hook.overload.*` を警告。印の間は `input_router` に渡さない（`start_hook` で下ろす）。`stop_hook` で `invalidate()`
  - `register_hook_buttons(hook_btn, trigger_btn, *, fixed_width=False)`: `fixed_width=True`（FullHookFrame のみ）の組は登録時と `apply_fixed_button_widths()` で最大文言幅に固定する
  - **`suspend_hook_for_dialog(window)` はウィンドウを渡すと破棄時に自動で解除する**
    （渡さなければ呼び出し側が解除する＝try/finally 形）。
    `features.md` §4.6「モーダルダイアログの作法」/ `key_input.md` §7.2。
    破棄時の解除は `<Destroy>` から **`after(0)` で予約**される（即時ではない）。**テストで破棄後の解除を確かめるときは
    `tests_ui/hook_resume_wait.py` の `wait_for_hook_pause_count`**（`update()` を回して実時間の期限まで待つ。`update()` 1 回では負荷下で取りこぼす）。
    破棄直後の未解除・解除が起きないこと・同期解除の確認には使わない（phase 32）。
    `dialogs/` のトップレベルのダイアログが `suspend_hook_for_dialog(self)` を 1 回呼ぶこと・`dialogs/*.py` のどこも `resume` を呼ばないことは
    `tests_ui/test_dialog_teardown_flows.py` の静的検査（発見ベース・phase 33）が固定する。**常に親がフックを止めている間にだけ開かれ、
    自分では止めない子を足したら、同テストの `NESTED_CHILD_DIALOGS`（(ファイル名, クラス名) の組）へ追加する**
    （両方から開く `PresetManagerDialog` のような子は自分で止めるので含めない）。
  - **アプリ終了が確定したらフックを再開しない**（終了ガード。解除経路によらず効く）。
- listbox_utils.py（presentation 直下）: Listbox 選択ヘルパ（モジュール関数）。一覧の選択と下線（active）の同期（phase 42）。**phase 43 以降、詳細表示の 3 一覧のクリック・ドラッグは `listbox_range_drag.bind_listbox_range_drag` が受け持ち、`bind_listbox_click_selection_sync` を使うのは簡易表示のトリガー一覧だけ**（`sync_listbox_selection_to_focus` はトリガー / 出力シーケンスの選択の同期で引き続き使う）:
  `sync_listbox_selection_to_focus(..., prefer_selection=)` = クリック（`<<ListboxSelect>>`）は選択の行を正・キー操作（`<KeyRelease>`）は下線の行を正 /
  `bind_listbox_click_selection_sync(listbox, callback)` = 一覧自体の `<ButtonPress-1>` / `<ButtonRelease-1>`（`add="+"`・クラスより先に動く）で押下中の印を管理し、
  離したら `after_idle`（Tk の `activate @x,y` の後）で `callback` を呼ぶ。押下中（`listbox_mouse_button_is_down`）の `<<ListboxSelect>>` は帯だけでアプリ側の状態を変えない
  （ドラッグの途中・キーマップの切替拒否・Shift クリックで下線がずれない）。各一覧の反映は `on_*_mouse_release`。テスト = `tests_ui/test_listbox_click_selection_sync.py`
- modal/（presentation 直下のパッケージ・上のツリー。以下の関数は `modal/modal.py` と `modal/minimize_custody.py` にあり、状態は `modal/state.py`）: `grab_modal(window, parent=None, *, focus=None, help_follow=True, global_grab=False)` = モーダル化（二重呼び出しの早期 return の後で `window_menubar.attach(window)`・phase 87。`global_grab` が真なら `_global_grab_windows` に覚えてグローバル grab。grab の取り直し〔初回・`restore_grab` で前の持ち主へ・最小化からの `_return_grab`〕は `_regrab` = 覚えた種類で取り直し、グローバルの失敗は警告してローカルへ。**グローバル grab の窓に `grab_set()` を直接呼ばない**〔ローカルに落ちる〕・phase 86）・
  `install_minimize_grab_custody(app)` は最小化の準備と bind を行い、`app` を受け取るモジュール非公開関数 `_belongs_to_app`・`_deferred_check`・`_take_custody`・`_return_custody`・`_deferred_return` が預かり・復元を処理する。
  **初期キーボードフォーカス**・**破棄時の grab 復元**・**最小化中の grab 預かりと復元時のフォーカス復帰**
  （`features.md` §4.6「モーダルダイアログの作法」）。**`dialogs/` と `controllers/config_io/` の
  すべてのモーダルがここを通す**（`grab_set` / `transient` を直呼びしない）。
  - **3 段目以降の transient の切り離し**（phase 80・`features.md` §4.6 の例外（Windows））: `get_backend().window.detaches_deep_transients_during_minimize()` が真（Windows）のとき、
    `_deferred_check` が `_transient_depth(app, window)`（App の直接の transient = 1）が 3 以上の台帳の窓の transient を外して withdraw し、元の親を `_detached_transients` に記録・`_hidden_by_minimize` へ加える。
    `_deferred_return` が表示し直して grab を戻した後、`_REATTACH_DELAY_MS`（300）後に `_reattach_transients` が付け直す（withdrawn になったら deiconify・窓か親が消えていれば何もしない）。
    付け直す前の再最小化は `_take_custody` が予約を取り消し、記録済みの窓も隠し直す。Tk（8.6.15・Windows）は transient 3 段以上の窓の中身の HWND を最小化からの復元で失うため（`instructions/phase/80_win_d_restore_blank_dialog/task01_measurement.md`）
  - `is_app_foreground(app)`（phase 83 で公開名に）は `get_backend().window.foreground_own_window()` と `window_handle(app)` を比較する（メイン窓が前面か・最小化から戻したときのフォーカスの規則用）。Windows の前面窓取得は `windows/win32_window.py` に委譲する。`is_own_process_foreground()`（phase 83・task_07a）は `WindowBackend.foreground_own_window()` が値を返すか = このプロセスの窓が前面と確かに分かるときだけ真・前面の窓が分からないときは偽（ヘルプの付け替えのフォーカスの戻し用。`WindowBackend.is_own_process_foreground()` は分からないとき真になるので使わない）
  - **ヘルプの付け替えのための口（phase 83・`features.md` §4.6「ヘルプの窓」の「ダイアログとの関係」）**: `set_modal_front_listener(callback)`（台帳の末尾の変化・`grab_modal` で存在の通知のあと / `restore_grab` の最後にどの return でも 1 回・登録は 1 つ・例外は記録して吸収・App が `app.help.on_modal_front_changed` を登録）/ `front_modal()`（台帳を末尾から見て存在していて `help_follow` が偽でない窓）/ `last_input(window)`（台帳の窓ごとの最後の入力先・初期値 = `focus`・窓の `<FocusIn>` で窓の中の部品のときだけ更新）/ `mark_grab_delegate(window)` と `resolve_grab_holder(holder)`（ヘルプの印・印の窓は印の無い master へ読み替え。`grab_modal` の前の持ち主・`_deferred_check` の預かり〔預かると決まったときだけ印の窓の grab を外す〕・`_restore_modal_focus`・`controllers/config_io/choice_dialog._grab_holder` で使う）。`dialogs/grid_editor_window.py` は `help_follow=False`
  - **OS のファイル選択の数（phase 104）**: `file_dialog_open()` / `enter_file_dialog()` / `leave_file_dialog()`（`state._file_dialogs`・0 未満にしない）。`is_modal_active()` に含めず、モーダルの有無の通知も出さない
  - **閉じる操作の保護と終了の流れの口（phase 85・`features.md` §4.6「閉じる操作」「モーダルの間の終了」「選ばずに消えたダイアログの結果」「待ちの後の保護」）**: `grab_modal` が早期 return の後に `_protect_modal_close` で `WM_DELETE_WINDOW` の元のコマンドを `_original_close_commands` に覚え、判定（`_close_allowed` = メッセージボックスが無く、いちばん内側がその窓）を前に置いたハンドラで登録し直す（同じ窓は包み直さない）。**`grab_modal` の後で `WM_DELETE_WINDOW` を登録し直さない**。止めたら `present_innermost()`（表示中のいちばん内側を `lift` + `last_input` へ `focus_force`）。`protect_close(window, handler, *, owner)` = 台帳の外の窓（グリッド編集の操作パネル）を持ち主の条件で包む。`close_with_original(window)` = 判定を通さず元の閉じ方を呼ぶ（終了の流れ用）。`innermost_modal()` / `message_box_open()` / `app_minimized()`（`<Unmap>` / `<Map>` で立て下ろしする最小化の印）。窓ごとの「流れが閉じる」印 = `mark_closed_unchosen` / `closed_unchosen` / `clear_closed_unchosen`（`_closed_unchosen`。台帳の窓は `restore_grab` で外す）。`window_alive(window)`（`TclError` を含めて安全に存在を見る・`wait_window` の後の保護 4 か所 = `action_dialog.py`・`keymap_edit_dialog.py`・`app.py` の `open_preset_manager`・`orphan_sweep_io.py`）。破棄時の `restore_grab` は元のコマンド・印・`_detached_transients` から外し、預かり `_custody_window` がその窓なら生きている `previous`（無ければ `None`）へ引き継ぐ
  - **`focus` = 初期フォーカス先**（**省略時は窓自身**）。`grab_set()` の直後に `_apply_initial_focus` が
    `focus_set()` する（**`focus_force` / `lift` は呼ばない**・破棄中の `TclError` は握る）。
    **入力先を持つダイアログはここへ渡す**（`__init__` 内で別途 `focus_set` しない）。
    **二重呼び出し・預かり中の窓では要求を出し直さない**（早期 return）。
    **初期フォーカスでは**推測型（`focus_lastfor()` / `after_idle`）は**不採用**（未マップ時の `focus_set` が Tk 内で保留され
    明示指定を奪う。判断は `decisions_archive/28`。最小化からの復元は表示済みの窓の記録を読むので別物＝下の項）
  - **Escape の結線**（`grab_modal` の外・各ダイアログ側）: **× と同じ閉じ方へ結線する**
    （`io_dialogs.py` のみ `on_cancel`、他は `destroy`）。**Esc の別用途がある
    `ActionDialog` / `TriggerDialog` / `KeymapEditDialog` は `dialogs/escape_close.py` の
    `bind_escape_close(window, *, is_busy, stop)` で単一ハンドラ + 状態分岐**
    （`KeymapSwitchBatchDialog`〔phase 43〕は記録中の Esc を同じ判定順で自前の `_on_escape` / `_on_escape_release` に持つ。
    `PresetManagerDialog` は `bind_escape_close` で単一ハンドラにまとめる)
    （記録中は停止して `"break"`。同一 widget では `<Escape>` が `<KeyPress>` より優先して
    単独発火するため、ハンドラを重ねると停止処理が死ぬ）。
    **判定順 = `is_busy()`（停止して印を立てる）→ 印（閉じない）→ 閉じる**。印は**クロージャに持つ**（ウィジェット属性を増やさない）。
    印は同関数が結線する `<KeyRelease-Escape>` で消す＝**押しっぱなしのリピートでは閉じない**
    （Windows の Tk はリピート中に KeyRelease を挟まない。判定順を逆にすると印が残ったまま再開した記録を Esc で止められない）。
    固定テスト = `tests_ui/test_modal_grab.py`（`focus_set` を 1 回・`focus_force` / `lift` を呼ばない）/
    `tests_ui/test_dialog_initial_focus.py`（初期フォーカス。**初期フォーカスの欠落を検出するのはここだけ**）/
    `tests_ui/test_dialog_escape_binding.py`（Escape の結線と実配送）。
    実配送のヘルパは `tests_ui/escape_delivery.py` の `send_escape`（フォーカスを期限つきで確保してから送り、
    破棄を待つ）。**ヘルパ自身もダイアログへ `focus_force` するため初期フォーカスの欠落は隠れる**
    （配送の検査であって初期フォーカスの検査ではない）
  - **第 2 引数 = 前面維持の相手**（`transient`）。**ネストして開く場合は呼び出し元のダイアログを渡す**
    （App を渡すと「App より前」としか指定されず、**呼び出し元を掴んで動かしたとき前に出る**）。
    **渡さなければ `transient` を設定しない**（既定 `None`。production の 15 箇所はすべて渡している）。
    **所有関係（`master`）は App のままで、この引数では変わらない**。
    渡す側は `PresetManagerDialog(..., transient_parent=...)`（**省略時は `parent` = App**）/
    `confirm_overwrite(..., transient_parent=...)`（キーワード必須）
  - **直前の grab 保持者を記録し `<Destroy>` イベントで戻す**（`destroy()` override ではないので
    × 閉じでも働く）。**記録はクロージャに持ちウィジェット属性を増やさない**
    （`object.__new__` で作られたインスタンスでも壊れない）
  - **`<Destroy>` は `add="+"` で結線する**（上書きすると他のハンドラを足したときに復元が無言で消える）
  - **呼び出しは初期化の最後の文に置く**（grab 取得後に失敗し得るコードを残さない）。
    **`tests_ui/test_nested_modal_grab.py` の静的検査がこの規約を固定している**ので、
    後ろに処理を足すとテストが落ちる。**落ちたらテストを緩めず、grab 取得後の失敗を
    どう回収するかをユーザーへ諮る**（phase 14 の確定運用）。
    検査対象は**発見ベース**（phase 33・発見は `tests_ui/dialog_discovery.py`）: `dialogs/` 直下の `Toplevel` 継承クラス +
    `controllers/config_io/` で `grab_modal` を呼ぶファイル（呼び出し場所はこの 2 か所だけ・式文以外の呼び出しも数える）。
    **新しいダイアログは列挙へ足さなくても検査される**。`dialogs/` に非モーダルの `Toplevel` を置くと落ちる /
    config_io に呼び出しを足したらテストの期待件数の辞書へ追加する。`Toplevel` の別名 import・多段継承は発見しない
  - **`install_minimize_grab_custody(app)` = 最小化中だけ grab を預かる**（`features.md` §4.6 の
    最小化の条項。`app.py` の `__init__` 末尾で 1 度だけ呼ぶ）。App の `<Unmap>` で**非表示になった保持者**
    から grab を外して預かり、`<Map>` で**記録窓 → 台帳の最内**の順に「生存かつ表示中」の窓へ張り直す。
    ガード = **App 自身のイベントのみ**（`pack_forget` でも `<Unmap>` が飛ぶ）/ **`grab_current()` が
    解決不能（stdlib ダイアログ）なら触らない** / **既に預かり中なら預かり直さない** /
    **破棄済み・表示中の保持者は預からない** / **別の窓が grab 中なら上書きしない**。
    **`deiconify` / `lift` を呼ばない**（`deiconify` は中間窓が消える・`lift` は WM が戻すので不要）。
    **復元時のフォーカス復帰**: `return_custody` は**どの経路でも最後に `app.after_idle(_restore_modal_focus, app)` を予約**する
    （**App の `<Map>` 全般で**予約する。grab の返却は `<Map>` 内で即時。**即時に `focus_set` しない**＝実 App の 3 段ネストで
    外側の窓が非表示のまま残る）。`_restore_modal_focus` は**予約の実行時点の** `grab_current()` が台帳に `is` で含まれ・
    最小化中に開いた窓でなく・生存かつ表示中なら、`focus_lastfor() or window` へ `focus_set`。さらに **`app.focus_get() is None`
    かつ `_is_app_foreground(app)`** のときだけ同じ先へ **`focus_force`**（タスクバー復元ではアクティブ化の時点で grab が預かり中のため
    Tk の振り向けが働かず、Tk がフォーカスを持たない）。`TclError` / `KeyError` は握り、最後に `_opened_while_minimized` を空にする。
    `_is_app_foreground` = 専用 `ctypes.WinDLL("user32")` の `GetForegroundWindow`（`argtypes=[]`・`restype=HWND`・`@cache` の
    `_foreground_window_fn`）と `int(app.wm_frame(), 16)` の比較。**presentation で `ctypes` を使うのはここだけ**・共有の
    `ctypes.windll.user32` は変えない・NULL / 例外は偽（判断は `decisions_archive/29`）
  - モジュール状態は 4 つ: `_active_modals`（アクティブなモーダルの台帳。**`grab_modal` を通った窓だけ**・
    末尾 = 最内）/ `_custody_window`（預かり中の窓）/ `_app_minimized`（最小化中フラグ）/
    `_opened_while_minimized`（最小化中に `grab_modal` した窓。復帰の対象外にする・**その回の復元の処理で空にする**・破棄時にも除く）。
    `grab_modal` 側は **預かり中に開いたモーダルなら預かり窓を直前の保持者にする** /
    **最小化中に復元できなかった直前の保持者は（預かりが空なら）預かりへ戻す**。
    **phase 75 task_11c（暫定 57 v0.17）**: 冒頭で `get_backend().window.install_minimize_preparation(app)`（aqua = しまう直前に子の窓のつながりを外し残像を防ぐ・Windows は何もしない）。
    `<Unmap>` / `<Map>` の判断は `after(0)` へ遅らせる（aqua は子の窓を `iconify()` / `deiconify()` の後に隠す・表示し直すため。予約の id は `_minimize_check_id` / `_restore_check_id`・逆のイベントで取り消す）。
    遅らせた最小化の処理は `wm_state() == "iconic"` のときだけ、台帳を内側から辿り、transient の鎖が App に届く窓を、表示中なら `withdraw()` + `order_out` して `_hidden_by_minimize` に開いた順で記録・Tk が隠した窓は `order_out` だけ（aqua は withdraw しても NSWindow が残る）。
    遅らせた復元は記録窓を開いた順に `deiconify()` してから `_return_grab(app, shown)`（表示し直した直後の窓は viewable の判定を省く）。
    `grab_modal` は grab の前に `disable_minimize_button(window)`（aqua = `-stylemask` から `miniaturizable` を外す）。
    **phase 75 task_11e（暫定 57 v0.18）**: `set_modal_presence_listener(callback)` / `is_modal_active()` = 台帳が空 ↔ 空でないに変わったときだけ通知（`grab_modal` で積んだ後・`restore_grab` で外した後）。`App` は `_on_modal_presence_changed` を登録し、backend の `releases_topmost_during_modal()`（aqua = True・Windows = False）が真のときだけ `_apply_always_on_top` をかけ直す。`App.effective_always_on_top()` = チェック and not（モーダル中 and 外す OS）を、メイン・ヘルプ・ライセンスの 2 つの窓が使う（キーボードUIの `apply_keyboard_topmost` も同じ条件で外す・task_11f）（aqua は grab を持つダイアログのクリックで Tk がレベルを 0 に戻すため、モーダルの間は最前面を外す）。
    固定テスト = `tests_ui/test_minimize_grab_custody.py`（テストは `setUp` でモジュール状態を patch して独立させ、
    `_is_app_foreground` を既定 `False` に差し替える）/ `tests_ui/test_modal_app_foreground.py`（前面判定と FFI の型設定）

### View → コントローラのウィジェット登録（計画04 W5）

View が App へウィジェット参照を生やす逆流（`app.hook_toggle_btn = ...`）は廃止した。現在は次の2方式:

1. **登録方式（複数 View に同種ウィジェットがあるもの）** — Widget が生成時に自分をコントローラへ登録し、
   同期メソッドは登録済みウィジェットを走査する（走査順は登録順 = full → compact）:
   - `HookController.register_hook_buttons(hook_btn, trigger_btn, *, fixed_width=False)` ← FullHookFrame（`fixed_width=True`）/ CompactHookFrame
   - `LayoutController.register_layout_combo(combo)` ← FullDisplayFrame / CompactDisplayFrame
   - `TriggerPanelController.register_trigger_list(listbox)` ← FullTriggerBox / CompactTriggerBox
   - `SingleKeyCaptureController.register_widgets(entry, capture_btn, clear_btn)` ← FullHookFrame（キャプチャUIは Full のみ）
2. **所有 Widget の属性（単一 View にしかないもの）** — コントローラからは
   `app.full_view.keymap_box.keymap_listbox` のように **App → View → Widget のパス**で辿る
   （`app.full_view.sequence_box.run_to_end_delay_entry` 等）。

### ConfigService（`application/config_service/` パッケージ）

**単一ファイルではなくパッケージ**（計画05 項目 1 で分割・挙動不変）。責務ごとに 19 ファイル:

| ファイル | 責務 |
|---|---|
| `__init__.py` | **`ConfigService` 本体**。公開面 / パス基盤（`canonical_path` / `is_path_within` / `to_config_relative_or_absolute`）/ 起動時ロード / 個別キーマップの読込と計画なし保存 / 出力シーケンスの正規化 / プリセットの委譲 / `_parent_refs` 操作。phase 93: 離れたパスの一覧の内部キー `INTERNAL_VACATED_PATHS`（`_vacated_paths`）と委譲メソッド（`record_vacated_rows_leaving` / `record_vacated_keymap_removal` / `record_vacated_trigger_set_replacement` / `merge_vacated_paths`。`record_vacated_path_change` は本体からは呼ばずテストだけが使う） |
| `keymap_save_plan.py` | **個別キーマップの保存計画一式**（phase 36 で `__init__.py` から切り出し）。入口 `save_keymap_with_plan(service, ...)`（`ConfigService.save_keymap_file` から呼ぶ）。保存先の検証・payload の書込み・保存後の未保存フラグの解除と保留分の印。phase 90: `reservation_runtime` で予約・依存の親・K を絞り込み前で計算し、W に構成セット本体・起動設定・履歴を加える。phase 93: 照合の根は `parent_ref`（開いている構成セット・中身はディスク）で `disk_reference_check.prepare_disk_check` を通す。書いた後、`reservation_runtime` の V を写してから保存で離れた子を記録し、`vacated_paths.prune` で掃除する（presentation の `keymap_file_io.py` が `merge_vacated_paths(replace=True)` で表示側の runtime へ戻す） |
| `child_file_io.py` | **出力シーケンス/トリガーセットファイル単体の読み書き**（phase 36 で `__init__.py` から切り出し）。`ConfigService` の `load_sequence_file` / `save_sequence_file` / `load_trigger_set_file` / `save_trigger_set_file` は同シグネチャの 1 行委譲（presentation が呼び、テストが `patch.object` で差し替えるため）。phase 90: `save_trigger_set_file` は予約と照合（`_validate_trigger_set_destinations`）を作ってから書く。phase 92: 予約は `_trigger_set_save_reservations` が表示側と同じ条件（採番は持ち主だけに絞った正規化後の runtime・予約は絞り込み前の正規化後の runtime 全体・計画に持ち主のキーマップの項目とトリガーセット自身の別名保存を補う）で `split_payloads.prepare_split_keymaps` を通して作る（3 種共有）。行のキーと合成キーをここで往復変換する。`save_sequence_file` は `runtime_data` を渡されたときだけ照合する（`_validate_sequence_destination`・K から外すのは自分の元ファイルと同じ出力シーケンスの参照だけ・phase 92）。phase 93: 両方の個別保存でディスク上の参照の照合（`disk_reference_check`）を行い、トリガーセット自身は種類と元パスを持つ書く子として渡す。成功後に V へ記録して掃除する（presentation 側では記録しない） |
| `contracts.py` | **公開面**（phase 12 で新設）。**判定名・理由コード・結果型（dataclass）の唯一の定義**（定数 34 / 型 9）。**`config_service` 内の他モジュールを import しない**（依存は実装モジュール → `contracts` の一方向）。**presentation はこのモジュールと `ConfigService` の委譲メソッドだけを見る**（`spec_detail/architecture.md` §3.2）。実装モジュール側は `from . import contracts` + `contracts.NAME` で参照する（`from .contracts import NAME` は名前が再束縛され逆戻り防止テストが書けないため不可）。**内部表現（`QUARANTINE_DIR_NAME` / `UNIT_ID_PATTERN` / `ENTRY_*` / `CANDIDATE_DIRS`）はここへ置かない** |
| `save_plan_execution.py` | 保存計画の実行（事前検証 / 保存後パスの適用 / 依存判定）。`relocate_existing=True`（nearby の付け替え・`data_schema` §5.8.10）では書き込み前の照合（`_validate_destination_overlaps`）が移す子の元ファイルと書く先（子・構成セット本体・起動設定・`additional_destination_paths`）を比較用表記・realpath・samefile で照合し、重なれば `SavePlanError`（`relocation_source_overwrite`）。`preview_child_payloads` は書かずに同じ検証を通す（個別プリセットの複製の前に使う）。phase 90: 個別保存の「アプリのファイル」（構成セット本体・起動設定・履歴）は `app_file_destinations` で組む。書き込み前の照合は `_validate_destination_overlaps` 1 本（W = 書く子・`additional_destination_paths`〔構成セット本体・起動設定・履歴・プリセット〕/ K = 書かない子・移す子の元ファイル・`additional_unsaved_source_paths`。理由は元ファイル → 書かない子 → ディスク上の参照 → W の重複の順。phase 93 で 1 段の補い `_save_as_sources_with_unsaved_parents` を削除し、`disk_reference_check.prepare_disk_check` の照合〔D・V*〕を同じ箇所で行う。保存の成功後に離れた子を V に足して `vacated_paths.prune` で掃除する）。`outside_child_source_paths` は絞り込みの外の子の source_path を集める。`resolve_child_save_targets` / `find_dependency_blocked_parents` は `reservation_runtime` で絞り込み前の予約を使える |
| `split_payloads.py` | 保存 payload の構築（キーマップ/トリガーセット/出力シーケンス）。すべての構成セットの保存で、`reservation_runtime`（無ければ渡された runtime）の既存の子の source_path を子ごとに先に予約する（予約の関数は `child_path_reservation.py`・phase 89 → 90）。別名保存の明示先は 3 種とも採番の前に使用済みにする。phase 92: `prepare_split_keymaps` が 3 種共有の予約を 1 つ作り、先に採番するキーマップの保存先に印を付ける（`build_split_save_payloads` とトリガーセットの個別保存の書き込み側が共用）。`build_keymap_set_payload` は渡された `child_save_location` を空でなければ書く |
| `import_adaptation.py` | **Import / Export の OS の入口**（phase 97）。`load_import_candidate`（`load_legacy_runtime_data` で読み、`source_os` を取り除いて `decide_adaptation`・`ImportCandidate(data, decision)`）/ `adapt_import_data`（domain の `adapt_runtime` へ委譲）/ `apply_export_source_os`（`export_runtime_data` が sanitize の後の payload に当てる・無効な OS なら取り除く）。`ConfigService` は委譲だけ |
| `sample_install.py` | **初回のサンプルのインストール**（phase 77）。`install_sample` が `config/user/` へ見本の構成セットと子を保存計画つきで書く（`save_runtime_data` を直接呼ぶ・構成フォルダの中）。既存の子との衝突の確認（`_find_conflicting_children`）・`check_sample_complete` |
| `child_save_location.py` | **構成セットの保存場所の記録の読み取り**（phase 89・`data_schema` §5.3 `child_save_location`）。`read_child_save_location`（通常のファイルでない・読めない・`RecursionError`・不正な値は `""` = 未記録）・`normalize_child_save_location`。`ConfigService.read_child_save_location` は 1 行委譲。runtime には載せない |
| `child_path_reservation.py` | **子の保存先の予約**（phase 90 task_06_refactor で `split_payloads.py` から分離・提案書 33）。`reserve_sources`（子ごとの予約・上書き保存の持ち主・明示先の印）/ `reserve_existing_children`（3 種の予約を 1 つの `PathReservations` に入れて返す・絞り込み前の runtime・文字列でない ID のキーマップは飛ばす・phase 92）/ `release_reserved_source`（上書き保存の子が自分の予約〔`(種類, キー)`〕を外す）/ `used_save_as_paths`（別名保存の明示先を使用済みに）。`split_payloads.py` が使う（`child_file_io.py` は `split_payloads.prepare_split_keymaps` 経由）。予約の入れ物は `save_path_resolution.PathReservations` |
| `disk_reference_chain.py` | **保存後の参照の鎖**（phase 93・`data_schema` §5.8.3）。`collect_disk_references` が根（構成セットの保存は保存先 + 書く payload / 個別保存はディスク上の開いている構成セット）から読込と同じ参照を辿り、`DiskReferenceChain`（D = 中身が変わらないファイルに記録された参照・`read_files`・`root_read`・`reached_files`・`unread_files` = 読めなかった出力シーケンス以外のファイル）を返す。`reads_written_payload` はパスを開くと書く payload が読まれるか（置き換える項目 = フォルダの realpath + ファイル名・リンクを 1 段ずつ解決）。通常のファイルでないものは開かない。`reference_scan.py` とは共有しない（あちらは整理用でパスの集合だけを返す） |
| `vacated_paths.py` | **離れたパスの一覧 V**（phase 93・`data_schema` §5.8.2・内部キー `INTERNAL_VACATED_PATHS` = `_vacated_paths`）。足す処理（`record_leave`・親のファイルの候補 `keymap_parents` / `trigger_set_parents` / `sequence_parents`・行の離脱 `rows_leaving`〔同じ実体に X に残る行があれば記録しない〕・キーマップの削除・トリガーセットの差し替え・保存で離れる子 `record_saved_child_leaves` / `record_saved_sequence_leaves` / `record_saved_trigger_set`）と掃除 `prune`（読めない祖先は `chain.unread_files` で判定）・照合用の写し `copy_runtime`。presentation は ConfigService の委譲メソッド（`record_vacated_*`・`merge_vacated_paths`）だけを呼ぶ |
| `disk_reference_check.py` | **ディスク上の参照の照合**（phase 93・`data_schema` §5.8.3）。`prepare_disk_check` が鎖を作り、`planned_vacated` で V* を求め、`validate_disk_references` が実際に書く先（`WriteTarget` = 種類・元パスつき）と D を (a)(b) で照らして `destination_overlaps_disk_reference` の `SavePlanError` を出す。構成セットの保存・3 種の個別保存・複製前のプレビューから使う |
| `save_path_resolution.py` | 保存先の解決と既定命名（`slugify_file_stem` の実体・一意パス採番）。nearby の付け替えでは `is_relocated_source`（source のフォルダが移す先と違うか）・`relocated_save_path`（移す先 + 元のファイル名・使用済みなら `<stem>_N.json`）。phase 92: `PathReservations`（パス → `ChildRef = (種類, キー)` の集合・`overwrite_owners`・種類つきの使用済みの印 `used_paths` / `explicit_only_paths`）。`can_use_source_path`（上書き保存の子の source_path・同じ種類だけを見る）/ `can_use_path`（採番・全種類を見る）/ `mark_used_path`（種類つきで印を付ける） |
| `split_loading.py` | split 構成の読込（構成セット→キーマップ/トリガーセット/出力シーケンスの再構成） |
| `hotkey_presets_files.py` | **プリセットのファイル解決と読込**（提案書 14 で `split_loading.py` から切り出し・phase 36 task_09）。全体 / 個別のプリセットファイルの場所の解決・読込・構成セット専用プリセットの保存先・上書き確認・出所の表示。`ConfigService` のプリセット系メソッドと `split_loading` / `orphan_scan` から呼ぶ。`split_loading` / `__init__` を import しない |
| `parent_refs_cleanup.py` | **参照元の掃除**（phase 10）。検査（子の列挙 / 実在判定 / 保護対象の分離 / 判定名 / 重複排除）と `prune_parent_refs`（除去） |
| `reference_scan.py` | **参照集合の構築**（phase 11）。構成セットの列挙と **3 段辿り**（構成セット→キーマップ→トリガーセット→出力シーケンス・phase 34。旧形式の構成セットの `trigger_set_path` も参照に数える・`mappings` を持つ JSON は構成セットと判定しない）。読めなかった参照側を理由コード付きで返す |
| `orphan_scan.py` | **走査と未使用ファイルの判定**（phase 11）。候補側の列挙と形状検証 / 保護対象の適用 / 判定名 4 種 / `normalize_scan_dirs` |
| `quarantine.py` | **退避**（phase 11）。退避先フォルダの遅延作成・**退避の記録の原子書込み（移動より先）**・1 件ずつの移動 |
| `quarantine_manage.py` | **退避したファイルの管理**（phase 11）。回の一覧 / 復元 / **削除**（回 ID + 4 検証・不可逆） |
| `candidate_dirs.py` | **候補フォルダの唯一の定義**（`CANDIDATE_DIRS` / `RESERVED_DIR`。計画08 で新設）。**未使用ファイル判定の対象範囲**（`orphan_scan`）と**復元先ガードの許可範囲**（`quarantine_manage`）が同じ定義を見る。片方だけ変えると「退避はできるが復元できない」ズレが出るため。**添字で結び付けない**（`zip(strict=True)` を使う） |
| `keymap_set_history.py` | **構成セットの読み込み履歴**（phase 27・仕様は `data_schema.md` §5.12）。読込（不在と破損の区別 / `*.broken*.json` への退避 = 連番 5 で打ち止め）・原子的書込み・**記録**（保存表記への正規化と `canonical_path` による先頭一致 no-op）。規則そのものは `domain/keymap_set_history.py` の純関数が持つ。`ConfigService` からは `load_keymap_set_history` / `save_keymap_set_history` / `record_keymap_set_history` の 3 つを 1 行委譲 |
| `path_boundary.py` | **`is_real_path_within` の唯一の定義**（実体〔realpath〕基準の境界判定。ジャンクションを解決する）。**リダイレクト判定 `_is_redirected` は `quarantine.py` / `quarantine_manage.py` が各自持ち、`ConfigService.is_path_within` は別物**（比較専用の表記判定で**同一パスも配下と判定する**）。`orphan_scan` / `quarantine` / `quarantine_manage` が import する。**再定義しない**（`quarantine.py` → `orphan_scan` の import があるため逆向きは循環になる） |

- テスト 5 箇所（`tests/test_config_service.py` 3 / `tests/test_config_paths.py` 1 / `tests/test_child_save_rows.py` 1）が
  `patch("keyseq.application.config_service.os.path", ntpath)` を使う。この patch は `config_service` の名前空間ではなく
  **`os` モジュールの `path` 属性をプロセス全体で**差し替える（phase 36 の完了判定前レビューで判明・実測済み）。
  守るべき制約は **①`__init__.py` が `os` を import していること ②どのモジュールでも `from os.path import ...` で事前束縛しないこと**の 2 つだけで、
  パス基盤メソッドを兄弟モジュールへ移すこと自体は妨げない（phase 36 では安全側に倒して動かしていない）。
- 兄弟モジュールの関数は **`service` を第 1 引数に取るモジュール関数**（`service.X` で本体を参照）。
  兄弟から `__init__` を import しない（循環回避）。private ヘルパの互換ラッパは置かない。

責務の内訳:

- 単一JSON互換の読込/書出
- split構成の読込/保存
- config配下は相対、外部は絶対のパス保存ルールを扱う
  - `normalize_scan_dirs` は `orphan_scan.py` へ委譲し、走査先設定の読み出し・保存で
    非文字列・空文字・同一パスの重複を除く。実在確認はせず、保存表記を返す。
- **未使用ファイルの整理のファサードを持つ**（実体は上表の 4 モジュール。仕様は
  `spec_detail/data_schema.md` §5.8.9）。いずれも**1 行委譲**で、`__init__.py` に実ロジックを置かない:
  `collect_reference_paths` / `scan_orphans` / `collect_protected_paths` / `normalize_scan_dirs` /
  `quarantine_orphans` / `list_quarantine_units` / `restore_quarantine_unit` /
  `collect_unit_paths` / `delete_quarantine_unit`
- トリガーセットと出力シーケンスの分離保存・読込を扱う
- キーマップ / トリガーセット / 出力シーケンスの個別ファイル保存・読込を扱う
- **hook キーの解決点を持つ**（仕様は `spec_detail/data_schema.md` §5.9）。分岐点は次の 4 つで、
  **これ以外へ解決ロジックを置かない**（フック層・UI 層へ分散させない）:
  - `split_loading.load_global_hook_keys(service, *, config_root)` — config.json の全体既定の
    **読み出し**（正規化・失敗時は `("", "")` へ縮退）。それ自体は選択をしない
  - `split_loading.build_runtime_data_from_split` — **通常の構成セット読込での選択**。
    `resolve_hook_keys_individual(keymap_set)` の結果を runtime へ確定させ、
    OFF のときだけ `load_global_hook_keys` の値を注入する
  - `ConfigService.apply_global_hook_key_defaults(runtime, *, config_root)` — **hook キー単独の注入**。
    冪等で、先頭で `hook_keys_individual` の既定（`False`）を補う。**通常読込はこの API を経由しない**。
    **直接の呼び出しは `App.toggle_hook_keys_individual` の ON→OFF だけ**
    （runtime の新規化・置換時は下記 `apply_global_defaults` が内部で呼ぶ）
  - `split_payloads.build_keymap_set_payload` — **保存側**。OFF のとき書くのは**常に `""`**
    （runtime の解決済み値を書くと全体既定が構成セットへ焼き付く）
- **全体既定の注入口を 1 本に束ねる**（仕様は `spec_detail/data_schema.md` §5.8.8 の入口台帳）:
  - `ConfigService.apply_global_defaults(runtime, *, config_root)` — **runtime を新規化・置換した直後**に
    呼ぶ唯一の注入 API。`apply_global_hook_key_defaults` を呼んだ上で**共通プリセットを供給**する。
    **冪等・例外を投げない**（読めなければ縮退）。呼ぶのは**入口台帳 E1〜E5**
  - **通常読込（L1〜L3）はこの API を経由しない**が、プリセットの**供給規則は共通**
- **プリセットの解決点を持つ**（仕様は `spec_detail/data_schema.md` §5.10）。
  **共通プリセットと個別の分岐・保存先の算出・拒否 / 上書きの判定はすべて application 側**に置き、
  presentation へ二重化しない。分岐点:
  - `split_loading.load_global_hotkey_presets_path(service, *, config_root)` — config.json の
    `hotkey_presets_path` の**読み出し**（未設定・空・非文字列・読込失敗は既定へ縮退。
    既定は **`user/hotkey_presets/global/default.json`**）。
    返すのは**保存表記のまま**なので、書き込み・存在確認では `resolve_config_path` を通す
  - `split_loading.load_hotkey_presets_file(service, stored_path, *, config_root) -> list | None` —
    **1 ファイルの読み出し**（共通プリセット / 個別で共通）。`load_global_hotkey_presets` はこれの薄い包み。
    **読めた＝`list`（空を含む）/ 読めない＝`None`**。戻り値は
    `domain/config.py::normalize_hotkey_presets` を通した**正規化済み**（**「読めたか」の判定は正規化の前**）。
    **正規化はここ 1 箇所**に置く（注入 API 側・保存側には置かない）
  - `split_loading.build_runtime_data_from_split` — **通常読込での選択**（個別 → 読めなければ
    共通プリセット → どちらも読めなければ置き換えない）。**`hotkey_presets_individual` キーを持たない
   構成セットは `hotkey_presets_path` も runtime へ載せない**（§5.10.1 の移行規則。
    フラグ自体は**値**で、残置パスの遮断は**キーの有無**で判定する）
  - **読み出し用と書き込み用でパス解決が分かれる**（意図的な非対称。§5.10.2 / §5.10.3）:
    `resolve_individual_hotkey_presets_read_path(runtime)` = **config 外も許容**（読み出し用）/
    `resolve_individual_hotkey_presets_path(service, runtime, *, config_root)` = **config 配下のみ**（書き込み用）
  - `split_loading.resolve_hotkey_presets_save_path(..., keymap_set_path, individual=None)` —
    **保存先の算出**。個別かつ有効パスが無ければ
    `save_path_resolution.default_individual_hotkey_presets_path`（`user/hotkey_presets/<stem>.json`）へ
    寄せる。**共通プリセット宛は空文字**を返す
  - `split_loading.individual_hotkey_presets_save_rejection_reason(...)` — **保存先ガード**。
    `"reserved_dir"`（`global/` 配下）/ `"global_conflict"`（共通プリセットと同一ファイル。
    判定は `canonical_path`）/ `""`（問題なし）
  - `split_loading.describe_individual_hotkey_presets_overwrite(...)` — **上書き確認の要否**。
    **`{"conflict": bool, "existing": list | None}` を同時に返す**（`existing` は「既存を読み込む」
    が使う。破損時は `None` で、UI 側が 2 択へ縮退する）。比較は正規化済みどうし
  - `ConfigService.load_individual_hotkey_presets(...)` — **個別ファイルの読み出し入口**
    （マネージャのトグルでの読み直しが使う唯一の経路。表示用であり runtime へは反映しない）
  - `split_loading.describe_hotkey_presets_source(...)` — **UI の状態表示**
    （`individual_state` = `off` / `active` / `missing` / `external` / `external_missing`、
    `displayed_source` = `individual` / `global` / `builtin`）
  - `ConfigService.save_hotkey_presets(presets, *, config_root, stored_path)` — **書き込み**
    （`save_global_hotkey_presets` は共通プリセット宛の入口）。
    **例外は握り潰さず送出**し、成否への変換は presentation（`HotkeyPresetsIo`）が行う
  - `ConfigService.clear_individual_hotkey_presets(runtime)` — **Import での強制 OFF**（E5）/
    `relocate_individual_hotkey_presets(...)` — **別名保存での個別ファイル複製と追随**
    （コピー先に実体があれば複製しない / コピー元が無ければ複製しない）
- 移行判定の純関数は `domain/config.py::resolve_hook_keys_individual`。呼び出しは 3 系統で、
  **渡すデータが違う**: 読込＝**生の構成セット dict**（`split_loading`）/ 保存＝**runtime**
  （`split_payloads`。`.get()` の真偽で見ずに必ずこの純関数を通す＝フラグ無しの旧 runtime を
  従来どおり個別値保存にするため）/ 互換化＝`ensure_config_compatibility` 内（hook キー正規化の直後）
- **hook キー名の定義元も `domain/config.py`**（`HOOK_STOP_KEY` / `HOOK_TOGGLE_KEY` /
  対のタプル `HOOK_KEY_FIELDS` / 対の正規化 `normalize_hook_key_pair`）。application / presentation は
  リテラルを書かずこれを参照する。**例外はキーの並び自体が契約になる 3 箇所**
  （`build_base_config` の既定値表 / `split_payloads` の保存 payload の dict キー / `startup_io` の保存 dict キー）で、
  ここは**明示列挙のまま**にする（保存 JSON のキー順が変わらないことの担保）
- **子ファイルの保存計画（`application/save_plan.py` の `SavePlan`）を実行する**
  （仕様は `spec_detail/data_schema.md` §5.8）:
  - 保存対象の解決（`resolve_child_save_targets`）・依存関係の検出・計画の事前検証・
    **書き込み順序による best-effort 保証**（子 → 親ファイル → 構成セット → 起動設定。
    親ファイルの保存先の記録を新パスへ進める前に子の成功を確認する。トランザクション / ロールバックは持たない）
  - `_parent_refs` の読み書き（best-effort マージ）とパス同一性判定（`canonical_path` /
    `is_path_within` の 2 本のみを使う。正規化文字列は比較専用）
  - **計画を決めるのは presentation 側**（`config_io/child_save_*`）。ConfigService は
    渡された計画を実行するだけで、ダイアログを持たない
  - **参照元の掃除**（`parent_refs_cleanup.py`。公開面は `ConfigService` の**委譲 2 本**）。
    設計の芯は 3 つ:
    - **子の列挙は runtime の source_path 3 種のみ**。**`resolve_child_save_targets` を使わない**
      （「次に保存するとしたらどこへ書くか」であり、未実体化の子へ既定パスが割り当てられて
      **無関係な既存ファイルを書き換える**）
    - **保護対象**（現在の構成セット/キーマップ/トリガーセットへの参照）は**実在しなくても除去しない**。
      検査の時点で分離し、提示・件数・0 件警告から外す
    - **除去直前に JSON 全体を読み直して再判定する**（検査時のスナップショットを書き戻さない）。
      除去 0 件なら書かず（冪等）、全件除去は `[]`。1 件の失敗で中止せず記録して継続する

### HotkeyService（application/hotkey_service.py）/ domain/hotkey.py

hotkey 文字列の検証（文法検査 + キー名検証 + 正規化）を担う。フェーズ 02_hotkey_validation で
App から層移設した（挙動不変）。公開契約は `(エラーメッセージ, 正規化hotkey)`。

- **`domain/hotkey.py::validate_hotkey_syntax(hotkey)`** — 純粋な**文法検査**（空 / `+` 前後空 / 重複）と
  正規化（trim + 小文字化 + `+` 連結）。標準ライブラリのみ・注入なし・クラスなし。
  `(error, normalized, parts)` を返す（`parts` は application がキー名検証に使う内部インターフェース）。
- **`HotkeyService.validate(hotkey)`** — domain の文法検査を呼び、エラーが無ければ各キーに
  キー名検証を適用する**合成**役。キー名検証は `validate_key_name: Callable` を DI で受け取る
  （`App` が `input_gateway.validate_key_name` を注入）。文法エラー優先の順序を保つ。
- 呼び出し側: `App.validate_hotkey`（dialogs 経由・薄い委譲。プリセット編集の追加・変更と `ActionDialog.on_ok` の hotkey の保存〔phase 78〕）と `ActionExecutor`（実行時・注入経由）。
  **`ActionExecutor` は `App.validate_hotkey` ではなく `HotkeyService.validate` を注入で受け取る**
  （application → presentation の層の逆転を解消済み）。

---

## UI構成

FullView / CompactView は **Widget の生成と pack/grid 配置のみ**を持つ組み立てクラス。
各 LabelFrame は View 専用の Widget クラスへ分割されている（計画04 W3 / W4）。

### FullView（views/full_view/）
- 編集機能 / トリガー管理 / 出力シーケンス管理 / キーマップ・トリガーセット・出力シーケンスの個別保存ボタン
- メイン領域は `tk.PanedWindow`（横・`view.panes`）に KeymapBox | FullTriggerBox | SequenceBox を入れる。
  両端 `stretch="never"`・トリガー一覧 `stretch="always"`・境界線 12px（phase 18）。幅の制御は PaneLayoutController が持ち、FullView は生成と配置のみ
  一覧の行数指定（KeymapBox・FullTriggerBox = 6 / SequenceBox = 9）は**詳細表示のメイン領域の基準の高さ H の基準**（既定の半分。表示行数は伸びた分で決まる・phase 20。phase 58 から最小の高さは ceil(H/2) 基準で、収まらない枠はスクロール = `features.md` §4.6）
- 構成 Widget:
  - FullHookFrame（hook_frame.py）: フック開始/停止・キーマップ一時停止 / 再開・停止/一時停止・再開キーの表示と**記録・クリア**・
    「フックキーをこの構成セット専用にする」チェック（操作可能なのは FullView のみ）・「全トリガーを選んでから実行」チェック
  - FullDisplayFrame（display_frame.py）: 最前面に表示・簡易表示・キーボードUI・レイアウト選択・キーボードUIを最前面に表示（phase 55）
  - FileFrame（file_frame.py）: 保存 / 別名保存… / 読込… / 新規作成
  - KeymapBox（keymap_box.py）: キーマップ一覧と管理ボタン（追加・変更・削除・保存系。phase 34 で「選択」ボタンを削除し一覧の選択 = アクティブ化）
  - FullTriggerBox（trigger_box.py）: トリガー一覧・編集ボタン・suppress チェック。範囲ドラッグ部品で選択/移動を接続し、一覧内の Ctrl+C/V（大小両方）でトリガーをコピー/末尾貼り付けする。編集対象は下線の行、削除/コピー/移動対象は選択範囲。簡易表示は単一選択のまま
  - SequenceBox（sequence_box.py）: 出力シーケンス一覧・アクション操作・連続実行と間隔(ms)・一覧の下の呼び出し先の表示枠（phase 45）
  - 3 枠とも中身は `box.scroll_area.content`（VerticalScrollArea）の下にある（phase 58。仕様 = `features.md` §4.6「詳細表示の 3 枠のスクロール」）。中身の部品を辿るテスト・測定は `scroll_area.content` 起点

### CompactView（views/compact_view/）
- 簡易表示 / フック制御
- 構成 Widget:
  - CompactHookFrame（hook_frame.py）: フック開始/停止・キーマップ一時停止 / 再開・停止/一時停止・再開キーの**表示のみ**
    （「フックキーをこの構成セット専用にする」チェックも `state="disabled"` の状態表示のみ）・「全トリガーを選んでから実行」チェック
  - CompactDisplayFrame（display_frame.py）: 最前面に表示・詳細表示・キーボードUI・レイアウト選択・キーボードUIを最前面に表示（phase 55）
  - CompactKeymapFrame（keymap_frame.py・phase 96）: キーマップの一覧（選ぶ = 有効化）。表示の枠の下・既定は閉。高さは CompactKeymapLayout。仕様 = `features.md` §4.6「簡易表示のキーマップ一覧」
  - フック・表示の枠とキーマップの欄は見出し（`▾` / `▸`）のクリックで開閉する（開 = 枠の `labelwidget`・閉 = 枠を外して同じ位置に見出しの Label。制御と保存は CompactHeaderController・phase 58。仕様 = `features.md` §4.6「簡易表示の上部の開閉」）
  - CompactTriggerBox（trigger_box.py）: 上から トリガー一覧 / 出力シーケンス欄（CompactSequenceFrame・phase 48）/ 呼び出し先の表示枠（phase 45）。仕様 = `features.md` §4.6「簡易表示の出力シーケンス欄」「簡易表示のウィンドウ」

### メニュー / ステータス
- menu_bar.py: `build_menu_bar(app)`（ファイル / 設定 / ヘルプメニュー）と `bind_menu_shortcuts(app)`（Ctrl 系アクセラレータ）。phase 87 = 末尾で `app.menu_exempt_items`（`{"quit": ((file_menu, ラベル),), "help": ((help_menu, ガイド), (help_menu, FAQ))}`・制限の間も有効にする項目をラベルで照合。同じ下位メニューの中でラベルは重ならず、言語の切り替えは再起動で作り直すため成り立つ）を記録 → `window_menubar.register(menubar)` → `menu_item_state.apply_menu_item_state(app)`。「ガイド」「FAQ」は `_help_command(app, tab)`（aqua かつ `modal.is_modal_active()` なら `app.after(0, ...)` で `open_help_during_modal`・それ以外は組み立て時に 1 回作った `defer` の関数）
- menu_item_state.py（phase 87・`features.md` §4.8「制限の間の項目」）: `apply_menu_item_state(app)`（aqua で `app.menubar` と `app.quit_flow` があるときだけ。最上段の cascade の下位メニューを再帰でたどり、区切り線と tearoff を飛ばして `entryconfigure(state=...)`。元の Menu に当てれば複製に伝わる・`TclError` は吸収）/ `help_allowed_during_modal(app)`（モーダルの間・メッセージの窓なし・終了の流れでない・`front_modal() is innermost_modal()`）/ `open_help_during_modal(app, tab)`（実行時の判定で捨てる → いちばん内側に `help_button.run_before_open` → `app.help.open`）。App の配線 = `_on_modal_presence_changed` の先頭・`_on_modal_front_changed`（`help.on_modal_front_changed` の後）・`QuitFlowController(on_state_changed=...)`。テスト = `tests/test_menu_item_state.py`・`test_menu_bar_deferral.py`・`test_app_menu_item_state_wiring.py`・`tests_ui/test_quit_flow.py`・`test_app_ui_flows.py`
  設定メニューは「参照元を掃除」「**未使用ファイルの整理…**」「**退避したファイルの管理…**」を持つ
  （`features.md` §4.6）。ファイルメニューは「読込（構成セット）…」の直後に
  「**履歴から読み込む…**」を持つ（phase 27・`data_schema.md` §5.12）。**テストはメニュー項目をインデックスで固定しない**
  （top-level menubar には tearoff があり位置がずれる。カスケードとラベルで探す）。
  **build と bind は別関数**（フォントサイズ変更時はメニューのみ再構築し、バインドは再実行しない）。
- menu_command_queue.py（phase 75 task_11g・`features.md` §4.8「メニューの処理」）: `MenuCommandQueue`（App が `app.menu_commands` として 1 つ持つ）。phase 85 = `defer_quit(command)`（「終了」用・aqua でなければそのまま。押した時点でモーダルの間なら `command()` をその場で呼び、そうでなければ `_is_quit_command` の印つきで並べる）/ `hold()`・`resume()`（取り出しを止める・再開。実行中のコマンドはそのまま）/ `discard_quit()`（並んだ「終了」だけ除く）。`defer(command)` は aqua なら待ち行列に積んで `after(0)` で 1 つずつ実行する関数を返し、Windows ではそのまま返す。`modal.is_modal_active()` の間は 100 ms ごとに待ち直す・実行中は次を始めない・例外はログ。`cancel_all()` は `on_close` が窓を破棄する直前に呼ぶ。`menu_bar.py` の `add_command` の全項目（aqua でモーダルの間の「ガイド」「FAQ」を除く・phase 87）・言語のラジオボタン・物理キー名のチェックボタンの保存がこれを通す。phase 104 = `_run_one` は OS のファイル選択の数がある間も次を始めない（モーダルの間と同じく 100 ms 後に見直す）。
- ステータス欄の文言は `TriggerPanelController.update_status`: `フック: ON / OFF / 一時停止`（OFF 優先・`status_text.hook_display_state`）+ `キーマップ: <名前>`（`KeymapPanelController.get_active_keymap_name`。一時メッセージは名前 + 状態の `get_active_keymap_text` のまま・phase 58）
- タスクバーのアイコン（phase 71）: `update_status` が判定の直後・簡易表示の分岐より前に `app.status_icon.apply(state)` を呼ぶ（`status_icon` を持たない App では何もしない）。`App.__init__` が `title` の直後に `StatusIcon(self, status_icon_dir())` を作り `apply("off")`。`iconphoto` の呼び出しは `StatusIcon.apply` の 1 か所（`default=True`・子窓へ個別に設定しない）
- status_bar.py: `build_status_area(app, parent)`（「ステータス」欄 + 下部ステータスバー: ファイル状態 / 一時メッセージ）。
  両方とも `side="bottom"` で本体（`app.outer`）より先に pack する（縦を縮めても押し出されない・phase 48）。簡易表示中の文言は `status_text.one_line` で 1 行化（ステータス欄 2 行 / ステータスバー 1 行）。
  詳細表示 / 簡易表示とも Label の要求幅が実幅（1 より大）を超える3欄だけ、共有 `hover_tooltip` で改行を残した全文を表示する。全文 / 表示変数の書き込みと `<Configure>` から idle 後に `refresh()` し、表示中の文言変更・幅 / フォント変更に追従（見切れ解消・空文言は閉じる・phase 49）

---

## フック関連

- keyboard によるグローバルフック
- suppress=True 使用
- UI操作中は停止
- **停止/トグルキーは解決済みの 1 値のみをフック層が直読みする**（`app.data` の
  `hook_stop_key` / `hook_toggle_key`）。全体既定と個別指定の切替は application 層で解決済みのため、
  `hook_controller` / `input_router` / `keyboard_window` / App のフック供給部は供給源を意識しない
  （仕様は `spec_detail/key_input.md` §7.6 / `spec_detail/data_schema.md` §5.9）

### アクションの実行（application/action_executor.py / sequence_runner.py・phase 31）

- `ActionExecutor.execute(action) -> bool`: `type`（非文字列は空扱い）が `hotkey` / `text` / `mouse_click` なら送って `True`（`key_hold`・`mouse_scroll`・`file_line` は下の各項）
  （内部の hotkey 検証エラー・`x` / `y`〔`to_x` / `to_y`〕不正・mouse_click の送信失敗も通知して `True`。**hotkey / text の送信例外は従来どおり `execute` の外へ抜ける**）。**それ以外は送らず** `on_action_error` へ
  `type` を文字列化した浅いコピーと理由を渡して `False`（`App` が `HookController.show_action_error` を注入）。
- phase 67: `mouse_scroll` は `_execute_mouse_scroll`（`domain/mouse_scroll.py` の `parse_mouse_scroll` → `scroll_deltas` → `InputGateway.scroll_mouse`）。不正・送信の例外は `_report_held_error` で持ち主の押下中を離して通知し `False`（止まる系・通知に `describe_mouse_scroll` とラベル）・成功で `True`。send guard には入らない。phase 82: 任意の引数 `get_scroll_invert`（呼ぶと不変の `ScrollInvert` を返す・None = 反転なし）を行ごとに try の中で 1 回読み、`apply_scroll_invert` で符号を反転してから送る（例外は送信の例外と同じ扱い）。
- phase 37: `system` は executor へ渡らない（runner の `sequence_steps` が処理）。
- phase 38: `file_line` は `execute()` では実行しない（渡されたら通知して `False`）。runner が `begin_file_line(action)`（準備 + 読込要求・札を返す / エラーは通知して `None`）と `poll_file_line(handle)`（未了 `None` / 行を選んで送り `True` / エラーを通知して `False`）を使う。
- `SequenceRunner` は `perform_action`（= `App._perform_action` → `execute`）の戻り値が **`is False`** のときだけ止める:
  run_to_end は `stop_run_to_end`、単発は index を進めない。注入される `perform_action` の実装が `None` を返す場合は従来どおり進む。
- 仕様は `spec_detail/data_schema.md` §5.11.1 / §5.11.5。テスト = `tests/test_action_executor_type.py` / `tests/test_sequence_runner.py`。

### 出力シーケンスの制御アクション（system / file_line・phase 37）

仕様は `spec_detail/features.md` §4.2（実行）・§4.6（一覧の表示・出力シーケンスの編集）/ `data_schema.md` §5.11.6〜5.11.8（JSON・エラー）。判断は `decisions_archive/37_sequence_control_actions.md`。

| モジュール | 責務 |
|---|---|
| `domain/sequence_control.py` | 定数（種別・op〔`OP_STOP` は phase 39〕・深さ上限 9 等）/ `analyze_loops`（括弧の対応・深さ・対応崩れ・深さ超過）/ `enclosing_loop_starts`（位置を囲むループ・終わりの行は内側）/ `loop_depth_style`（深さ → 色相・濃さ）/ `format_control_value`（表示名・runtime 値は引数） |
| `domain/sequence_editing.py` | 編集規則の純関数: 挿入と位置補正 / ループの対の生成・深さ上限 / 対の添字・削除する添字 / 移動の可否（`can_move_block` = 対・対応崩れ・深さ超過を行の実体で比べる・phase 43）/ 範囲の片側のループを補う `closed_loop_range` / 貼り付けの拒否理由 `paste_violation` / 戻す・先頭への単独登録の判定 |
| `domain/list_editing.py` | 一覧の並べ替えの純関数（phase 43）: `move_block` / `shift_block` / `index_after_reorder`（次に実行・選択の付け替え）/ ラベルの連番 `numbered_label(s)` |
| `domain/trigger_duplicates.py` | 同じキーの行の規則（phase 43）: `effective_rows_by_key` / `effective_trigger_index` / `is_effective_trigger`（一番上が有効）/ `shadowed_duplicate_indices`（グレー表示）/ `replaced_effective_keys`（操作の前後で交代したキー）。入力判定・キーボード表示・重なりの表は従来の先頭一致のまま（有効な行と同じ結果）。理由「上のトリガーと重複」は重なりの表とは別に `trigger_panel_controller.refresh_triggers` で付ける |
| `domain/config.py` | `normalize_actions` が新キー（`op` / `counter` / `path` / `encoding` / `out_of_range` / phase 40 の `target`）を種別を問わず trim。`format_action_list_item` は system / file_line を `format_control_value` へ委譲 |
| `application/sequence_steps.py` | ステップの進め方（UI・タイマー非依存）: `advance`（保留の反映 → 周回の整合 → system の処理 → 通常アクションの手前で止まる・呼び出しの文脈の中〔`in_call`〕では待機で `wait_ms` と `StepResume`・それ以外では送る前の待機を読み飛ばす〔phase 40〕）・停止の行〔`stop_ends_run`〕/ `after_normal_action` / `settle_after_normal`（先行処理・カウンターは保留へ）/ エラー通知用の整形 |
| `application/sequence_history.py` | 戻す履歴（`StepSnapshot` / `HistoryEntry`・上限 100）/ 差分の打ち消し / `commit_step`（直前のトリガーの更新）/ `commit_press`（押下の番号つきで各トリガーへ 1 段・phase 45）/ `apply_control`（back / rewind の対象判定と復元・同じ押下の番号の段をまとめて戻す。起点 `_back_origin`・対象のまとまりと検査 `_control_group`・まとめて戻す `_restore_press_group` へ分割・phase 45 task_12）/ 保留中ステップの取り消し |
| `application/sequence_runner/`（phase 38 でパッケージ化）: `sequence_runner.py`（本体）+ `file_line_wait.py`（`FileLineWaitMixin` = file_line の読込中の保留・確認タイマー・`FILE_LINE_POLL_INTERVAL_MS`）+ phase 40 の mixin 4 つと phase 45 の `linked_call.py` / `call_view_notice.py`、task_11 で分けた `send_wait.py`、phase 45 task_12 で分けた `run_to_end.py`（`RunToEndMixin` = 連続実行の開始・一時停止・再開・停止・ステップの予約と実行。呼び出しの連続実行 `call_run_to_end.py` とは別）（下記）。`__init__` が `SequenceRunner` / `FILE_LINE_POLL_INTERVAL_MS` を再輸出 | 実行制御（単発・連続・単発の非同期待機〔保留中ステップ・世代番号〕・連続実行の世代番号・取り消しの公開メソッド `cancel_pending_wait(s)` / `reset_loop_frames`） |
| `application/app_state.py` | runtime 状態: 周回スタック・戻す履歴・保留中のカウンター操作（いずれも trigger_set_id → key）・参照中の印（`call_refs_for`・phase 45）・押下の番号の採番・カウンター・直前のトリガー・保留中ステップ。`reset_indices` / `forget_trigger_set` / `rekey_trigger_set` / `forget_trigger` / `rekey_trigger` で一緒に消す・付け替える |
| `application/file_line_reader.py` | file_line の読込の部品（パス解決 §5.7・`validate_file_line_request`〔I/O なし〕/ `load_file_lines`〔1 MB 上限・utf-8-sig / cp932・改行 3 種のみで分割〕/ `pick_file_line`〔範囲外 3 種〕。`read_file_line` は 3 つの合成で本番からは呼ばない） |
| `application/file_line_loader.py`（phase 38） | `FileLineLoader`: 読込キー（正規化パス, encoding）ごとの登録簿（同時 1 本・待ち合わせ・上限超過の印）と行の一覧のキャッシュ（stat 確認・世代つき全破棄 `clear_cache`）。共有状態はすべて 1 つの `threading.Lock` 下、`stat` / `load` はロック外。ワーカー起動・時計・stat・load は差し替え可能（テスト用） |
| `presentation/controllers/action_list_rendering.py` | 一覧の 1 行（周回・カウンターの値〔保留を反映・phase 76〕）と背景色、簡易表示の要約。色値（薄 / 中 / 濃）: 青 `#DCEBFF` / `#C2DBFF` / `#A8CBFF`・緑 `#DDF3DD` / `#C4E8C4` / `#ABDDAB`・橙 `#FFEBD2` / `#FFDDB3` / `#FFCF94` |
| `presentation/controllers/trigger_panel/trigger_panel_controller.py` / `presentation/controllers/trigger_panel/action_edit.py` / `presentation/controllers/trigger_panel/trigger_row_edit.py` | トリガーパネルの一覧・描画・状態表示 / `ActionEditFlow` による出力シーケンスの選択・追加・編集・削除・移動 / `TriggerRowEditFlow` によるトリガー行の追加・改名・削除 |

- **phase 76（カウンターの拡張・`decisions_archive/76_counter_expansion.md`）**: 実効値（値が入った名前は値 / それ以外は開始値 / 無ければ 0）は `application/counter_values.py`（`CounterValues(dict)`〔開始値 `.starts` を持つ〕・`counter_value` / `counter_start` / `counter_display_values` / `counter_starts_of`）の 1 か所。
  `domain/sequence_control.py` に `counter_amount`（行の `amount` の判定）・`normalize_counter_starts`（構成セットの `counter_starts` の正規化・分離読込〔`split_loading.py`〕と Import〔`domain/config.py`〕で共用・保存は `split_payloads.py`）。
  保留は `(op, name, amount)`。表示の `(=値)` は `sequence_steps.preview_counter_values(counters, deferred)`（写しに保留を反映）を一覧・「次に実行」の要約（`trigger_panel_controller.py`）と `call_view.build_call_view_summary(deferred=)`（`call_view_notice.py` が進行中の段の保留を優先して渡す）が使う。
  開始値の同期 = `App._sync_control_vars_from_data` → `AppState.set_counter_starts`（構成セットを置き換える全経路）/ ダイアログは `_dialog_counter_start` で返し `action_edit._apply_counter_start_result` が行の追加・置換の成立後に書く（描き直しは `refresh_actions`）。
  無視された押下の巻き戻しで消す名前は `call_context.track_counter_additions` が記録（`CallContext.added_counter_names`・連続実行は `_run_to_end_added_counter_names`）。`counter_text` は `ActionExecutor.execute` の 1 分岐（`get_counter` = 実効値）
- 取り消しの配線（presentation）: 一時停止中のものを捨てる `SequenceRunner.discard_paused` は `KeymapPanelController` のキーマップの切替・アクティブの削除から（phase 40）/ `HookController.stop_hook` と `toggle_custom_input_enabled`（無効化）→ `cancel_pending_waits` / `KeymapPanelController.activate_keymap_by_id`（切り替わったとき）→ `cancel_pending_waits` /
  `TriggerPanelController` の位置変更（位置が実際に変わったときだけ）・追加 / 編集 / 削除 / 移動 → `reset_loop_frames`、トリガー削除・改名 → `cancel_pending_wait` と `AppState.forget_trigger` / `rekey_trigger`。
- 一覧の `<KeyRelease>` は `on_action_list_select` へ流れる（フォーカス同期）。**同じ行なら何もしない**（phase 37 統合レビュー H1 の再発防止）。
- phase 38（file_line の非同期読込）: `SequenceRunner` は `begin_file_line` / `poll_file_line` の注入で file_line を読込中の保留にする（単発 = `PendingStep.file_line`〔札〕+ 世代 /
  連続 = `_run_to_end_file_line` + 読込トークン・一時停止で札だけ捨てる）。確認タイマー `FILE_LINE_POLL_INTERVAL_MS = 50`。成功時の後処理は `_finish_single_normal_action` /
  `_finish_run_to_end_normal_action` で通常アクションと共有。連続実行の次ステップ予約は `_schedule_run_to_end_step` に集約。保留の `StepResume` は `sequence_steps.resume_for_pending` で作る。`App` が `FileLineLoader` を作って executor へ渡し、`AppState.reset_listeners` に `clear_cache` と
  `SequenceRunner.on_runtime_reset`（連続実行を停止）を登録（`reset_indices` =構成セットの読込等で呼ばれる）。`AppState` は `PendingStep.file_line`（単発の読込中の札）も持つ。
  テスト: `tests/test_file_line_loader.py` / `tests/test_sequence_runner_file_line.py`。
- phase 39（停止）: `advance` / `settle_after_normal` の `stop_ends_run` 引数（False = 読み飛ばし）と `StepOutcome.stopped` / `SettleOutcome.stopped`。runner は連続実行ごとの印 `_run_to_end_sent`（開始で False・通常アクションの行の実行 / file_line の成功で True）を `advance` の `stop_ends_run` に渡す（先行処理 `settle_after_normal` には送信の直後なので常に True）。`_finish_run_to_end_normal_action` は `(deltas, position, stopped, waiting)` を返し（`waiting` は phase 40）、停止の行では手前の保留を反映して、停止の次から先行処理（停止の行は通過）をしてから終える。テスト: `tests/test_sequence_runner_stop.py`。
- phase 40（呼び出し・入力の受け付け・待機の扱い。仕様 = `features.md` §4.2.5・§4.2.9・§4.2.10 / `data_schema.md` §5.11.6・§5.11.8。判断 = `decisions_archive/40_sequence_call.md`）:
  - `domain/call_graph.py`: 呼び出しの辺の純関数（`call_target`〔正規化済みキー〕/ `rename_call_targets`〔キー変更時の書き換え〕/
    `edit_call_violation`〔編集時の拒否理由・下流の深さ〕）。phase 45 task_10 で写しの収集と `CallEntry` は廃止。
    `sequence_control.OP_CALL` / `MAX_CALL_DEPTH`、`format_control_value` は呼び出し先の解決関数 `resolve_call` を引数で受ける（`action_list_rendering` が配線）。
  - `application/call_context.py`: 連動の実行（`CallContext` = 一覧 ID・呼び出し元・実状態への参照・スタック〔`CallFrame`〕）と「文脈の 1 ステップ」`call_step` / `finish_call_action`
    （戻り値 `CallStep` の kind = action / wait / next / done / error・連鎖・差分・間隔）。単発・連続実行の両経路で共有し、UI・タイマーに依存しない。
    巻き戻し前の settle と保留カウンター適用は `track_counter_additions` で新規名を文脈へ記録する。連続呼び出しの停止後は `send_wait._settle_after_stopped_sequence` に `added_counter_names` を渡し、保存・表示通知をロック外に保つ。
  - runner の mixin（`sequence_runner/`）: `call_wait.py`（`CallWaitMixin` = 単発の呼び出し。`PendingStep.call` / `call_file_line` / `call_paused`）/
    `call_run_to_end.py`（`CallRunToEndMixin` = 連続実行の呼び出し）/ `input_acceptance.py`（`InputAcceptanceMixin` = 押下の受け付けの判定・単発の呼び出しの一時停止 / 再開・
    `paused_keys` / `discard_paused`〔捨てて通知〕・戻す / 先頭への 2 回押し〔`_pending_control_discard` に控える〕）/ `wait_stop.py`（`WaitStopMixin` = 待機中に止めたときの「終えた扱い」）/
    `send_wait.py`（`SendWaitMixin` = 送った後の待機の予約・明け・止めた後 / 停止の後の先行処理。task_11 で `sequence_runner.py` から移動）。
    上限 10,000 と文言は `sequence_steps.MAX_PROCESSED_SYSTEM_ACTIONS` / `PROCESSED_LIMIT_MESSAGE`、「file_line の読込の仕組みが未設定」は `file_line_wait.FILE_LINE_UNAVAILABLE_MESSAGE` と `_file_line_unavailable()` に一本化（task_11）。
  - 待機の扱い: `sequence_steps.settle_after_normal` の `wait_mode`（`stop` = 待機の行で止まる〔既定。呼び出しの文脈の中〈`in_call`〉は常にこの扱い〕/ `wait` = 送った後に待つ / `skip` = 止めた後・停止の後で読み飛ばす）と
    `StepResume.deferred_counters`（待機をまたいで控えるカウンター操作）。`advance` は送る前の待機を読み飛ばす。
  - presentation: `KeymapPanelController` がキーマップの切替・アクティブの削除で `discard_paused` を呼ぶ（実行中の拒否は `AppState.can_switch_keymap`）。押下中入力の全解放は `SequenceRunner.release_all_held` を委譲で呼び、切替はアクティブが実際に変わった場合のみ行う/
    `trigger_panel/action_edit.py` が呼び出し先の候補と `edit_call_violation` を編集ダイアログ（`action_control_fields.py`）へ渡す / `trigger_panel/trigger_row_edit.py` の改名で `rename_call_targets`。
  - テスト: `tests/test_call_graph.py` / `test_call_context.py` / `test_sequence_runner_call.py`（ほか phase 37〜39 のテストへ追補）。
- phase 45（呼び出しのステップ / 一括・呼び出し元と呼び出し先の連動・呼び出し先の表示枠。仕様 = `features.md` §4.2.6・§4.2.8・§4.2.9・§4.2.10・§4.6「呼び出し先の表示枠」/
  `data_schema.md` §5.4・§5.11.6。判断 = `decisions_archive/45_call_step_and_view.md`）:
  - 種類: `domain/sequence_control.is_step_call` / `is_all_call`（`all` の真偽）。一覧の表示 `[call]` / `[call all]`・編集ダイアログのチェックボックス（`action_control_fields.py`）
  - 状態: `AppState.call_refs_for(trigger_set_id)`（参照中の印の集合・キー変更で移る）/ `application/call_chain.chain_from`（印をたどった連鎖・最上段）/
    `sequence_history.commit_press`（押下の番号つきで状態が変わった各トリガーへ 1 段）・`apply_control`（同じ番号の段が一番上のトリガーをまとめて戻す）
  - 実行: `call_context.start_linked_call` で押下（連続実行はステップ）ごとに各トリガー自身の状態から `CallContext` を組み立て、`sequence_runner/linked_call.py`（`LinkedCallMixin`）が書き戻し・
    印の更新・一覧順の完了の伝播・履歴を受け持つ（単発 = `call_wait.py` / 連続実行 = `call_run_to_end.py` が共有）。写しは持たない
  - task 別の補足: phase 45 task_09〜10: 単発・連続実行は `start_linked_call` で押下ごとに実状態（位置・周回・保留）を読み、現在の出力シーケンスを参照する。
    残った段と完了した段を書き戻し、参照印を更新・完了を他の参照元へ伝播し、`commit_press` で同じ番号の履歴を各トリガーへ積む。
    押下の合間に `PendingStep` は残さない。待機・読込・一括実行の処理中と明示的一時停止だけ保持する。
    連続実行も各ステップで `commit_press` し、停止の判定は実行全体の `_run_to_end_sent` を使う。
    `linked_call.py`（`LinkedCallMixin`）へ task_09 の書き戻し・一覧順の完了伝播・履歴処理を移動し、両経路で共有する。
    一時停止中の呼び出し元は完了伝播で先行処理まで進めるが、待機・停止の行ではその行の手前で止める
    （`settle_after_normal(stop_before_stop=True, wait_mode="stop")`）。再開は実状態から再構築し、未処理の待機は予約する。
    末尾なら実行を終え、一時停止中の連続実行のキー自身が別の呼び出しの呼び出し先として完了した場合も終える（task_11b・M4/L1）。
    `SequenceRunner.is_running_chain_callee(key)` は実行中の連続実行の呼び出し先だけを問い合わせる口。
   出力シーケンス欄のクリック確定・ドラッグ・上へ/下へ・貼り付け・複製の入口は、真なら一時メッセージで拒否する。
    一時停止中は変更でき、再開は変更後の状態から（task_11b・M3）。
    連続実行の開始は、最初の行が呼び出しでも単発の待機だけを取り消す。全保留の取消しは停止操作用に維持し、
    一時停止中の呼び出しの破棄は入力受付の §4.2.10 の規則だけで扱う（task_11b）。
    `sequence_history.apply_control` は戻す対象の同じ押下番号のグループを先に検査し、待機・処理中なら全体を拒否。
    印のある対象の最上段の履歴が空なら自身の履歴を起点にする。
    `prepare_targets` / `_prepare_control_targets` は対象グループ全体で2回押しを照合し、一時停止中の対象だけをまとめて破棄する（task_11b・L2）。
    `SequenceRunner` の生成時に渡すコールバック `list_trigger_keys`（`App` が配線・内部は `_list_trigger_keys`）は有効なトリガー一覧の上から順のキー取得（省略時は参照印のキー順）。単発・連続実行の完了伝播の順を決める。
    phase 45 task_11: `call_view_notice.py` の `call_view_summary_for(key)` はアクティブな一覧の参照印を
    `call_chain.chain_from` でたどり、最上段の現在の行・位置・周回・カウンターを複製して返す。
    書き戻し前は実行中の文脈の位置・周回・印を優先し、一時停止中の文脈は使わない（共有状態を参照）。
    `notify_call_view` は引数なしの変更通知。`CallViewController.on_changed` と選択変更は選択キーで問い合わせ、
    トリガー別の Expander を描画する。停止順の文脈管理・前の要約の保持・表示用の段の書き換えは廃止。
    通常の単押しの完了は、末尾の通常行の送信・先行処理の折り返し・system 行だけの末尾到達時に記録する。
    処理中の履歴起点と完了の事実は一覧 ID・キーで保持し、書き込み時の位置・周回からは推定しない（先頭の system 行の先行処理後も完了を伝播する）。
  - task_07a: `SequenceRunner._cancel_calls_for_reset`（`reset_loop_frames` で、変えた呼び出し先を使う一時停止していない単発の呼び出しを取り消し、変えた位置を戻す）/
    `call_context` の `CallStep` kind `paused_callee`（段に入る呼び出し先が単発の呼び出しの一時停止中）→ `input_acceptance._call_step_discarding_paused` が `discard_paused` で捨てて続ける
  - 表示: `application/call_view.py`（`CallViewSummary` = 経路・最上段の行・位置・周回・カウンターの写し）/ `sequence_runner/call_view_notice.py`（`call_view_summary_for(key)`）/
    presentation の `CallViewController`（`app.call_view`）・`views/full_view/call_view_frame.py`・`views/compact_view/trigger_box.py`・`call_view_heights.py`（簡易表示の配置は phase 48 から `CompactPaneLayout`）。
    選択の変化は `trigger_panel_controller` の `refresh_actions`（phase 48 から簡易表示の選び替え・表示の切替も `refresh_actions` を通る）
  - テスト: `tests/test_call_chain*.py` / `test_call_link_lifecycle.py` / `test_sequence_runner_call.py` / `test_call_context.py` / `test_call_view.py` / `test_call_view_heights.py` / `tests_ui/test_call_view_frame.py` / `test_call_view_compact.py`
- phase 46（戻す・先頭への対象トリガー `target`。仕様 = `features.md` §4.1・§4.2.6・§4.2.10・§4.6 / `data_schema.md` §5.11.6。判断 = `decisions_archive/46_back_rewind_target.md`）:
  - domain: `sequence_control.control_target`（`target` の 3 状態の判定の 1 か所: None = キー無し・従来どおり直前のトリガー / "" = 空 / 正規化キー）と
    `format_control_value` の `[back] → f5` 表示（呼び出しと同じ `resolve_call` で参照先なしを解決）/ `domain/control_target.py`（`edit_control_target_violation` = OK 時の 4 文言・
    呼び出しの `edit_call_violation` とは別で循環・深さを見ない / `rename_control_targets` = キー変更時の back・rewind の `target` の書き換え。`call_graph.rename_call_targets` は call だけの契約のまま）
  - application: `sequence_steps.advance` の `on_control(op, target_key)` → runner `_control(key, op, target_key)` → `sequence_history.apply_control(..., target_key=)`
    （`target_key` が None なら直前のトリガー・空 / 自分自身 / 一覧に無いなら `NO_TARGET_MESSAGE`）。直前のトリガーは更新しない。2 回押しの控えは対象の identity のため `input_acceptance.py` は不変
  - presentation: `action_control_fields.py` のチェック「対象のトリガーを指定する」（`control_target_var`）・呼び出し先ドロップダウンの流用・`_build_control_target_result` /
    `trigger_panel/action_edit.py` の `_call_dialog_options` が `edit_control_target_violation` を `control_target_check` として渡す /
    `trigger_panel/trigger_row_edit.py` の改名で `rename_call_targets` に続けて `rename_control_targets`
  - テスト: `tests/test_control_target.py` / `test_sequence_control.py` / `test_sequence_history.py` / `test_sequence_runner.py` / `test_sequence_steps.py` / `test_list_clipboard.py` / `tests_ui/test_action_dialog_control.py` / `test_action_list_rendering.py` / `test_trigger_effective_row.py`
- phase 50（選んでから実行 `select_before_run`・戻す・先頭への対象を一覧の選択へ。仕様 = `features.md` §4.2.5・§4.2.6・§4.2.10・§4.2.11・§4.5・§4.6 / `data_schema.md` §5.3・§5.6・§5.9.1 / `key_input.md` §7.3。判断 = `decisions_archive/50_select_before_run.md`）:
  - 保存: `domain/config.py`（単一 JSON の最上位キー・`normalize_triggers`）/ `config_service/split_loading.py`（構成セットの読込・トリガーセット内の trigger）/ `split_payloads.py`（構成セット・出力シーケンスの保存）/
    `config_service/__init__.py` の `_normalize_sequence_payload`（出力シーケンスの読込・個別読込も同じ）
  - リピートの印: `input_router.py` が down の前の押下状態（`KeyStateManager.is_pressed`）で `TriggerAction.repeat` を付ける → `action_executor.py` が `on_trigger(key, repeat)` → runner `handle_key(key, repeat)`（選ぶだけにしたキー `_select_only_key` のリピートを無視）
  - 判定: `input_acceptance.py` の `_select_only_if_needed`（`_accept_key` の空の判定の後・連続実行の開始 / 単発の前）。runner の注入口（省略可・省略時は機能 OFF）=
    `is_select_before_run_enabled`（全体の設定）・`get_selected_trigger_key`（一覧で選ばれている有効な行のキー・無ければ None）
  - 待機明けの選び直し: `send_wait.py`（注入口の選択が待機していたキーのときだけ選ぶ・注入なしは従来どおり選ぶ）
  - 戻す・先頭への対象: runner `_control` が `get_selected_trigger_key` から候補を取り（自分自身・戻す・先頭へだけ〔`_is_standalone_control`〕を除く）→ `sequence_history.apply_control(selected_key=)`（使えなければ直前のトリガー）。
    `_run_single_action` の `finally` は戻す・先頭へだけのトリガー自身を選ばない
  - presentation: `app.py`（runner への注入・`_sync_control_vars_from_data` の同期）/ `controllers/trigger_panel/select_before_run.py`（出力シーケンス欄のチェックの同期・書き戻し）/
    `views/full_view/hook_frame.py`・`views/compact_view/hook_frame.py`（全体のチェック・個別指定の下の行）/ `views/full_view/sequence_box.py`（トリガーごとのチェック・間隔の下）/ `ui_vars.py`
  - テスト: `tests/test_sequence_runner_select_before_run.py` / `test_input_router.py` / `test_config_service.py` / `test_domain_config.py` / `tests_ui/test_select_before_run_ui.py` / `test_full_view_min_height.py`
- phase 51（キーの押下 / 解放 `key_hold`・自動で離す安全策。仕様 = `features.md` §4.2.3・§4.2.8・§4.2.12・§4.5・§4.6 / `data_schema.md` §5.11.1・§5.11.9 / `key_input.md` §7.7。判断 = `decisions_archive/51_key_press_release_actions.md`）:
  - domain: `domain/key_hold.py`（種類の定数・`parse_key_hold`〔実行時エラーの判定・文字列ならエラー文言〕・`held_display_name`・一覧の書式 `format_key_hold_value`。`format_action_list_item` から使う）
  - 押下中の集合: `application/held_inputs.py` の `HeldInputs`（App で 1 つ作り `ActionExecutor` と `SequenceRunner` で共有）。同じキーの判定はスキャンコード + 拡張フラグ。
    キーの記録 `HeldInput.send` は押したときの送り方（gateway の `resolve_send` の値・application は中身を知らず gateway へ返すだけ・phase 65）。離す・一時的な離しと押し直し（`resume_keyboard` は公開の `press_key` を経由しない）・リピートの送り直し（`_send_repeat(identity, key)`・記録が無ければ止める）・補償の離しは `press_send` / `release_send` で記録の送り方を使う
    解放の口 = `release_owner` / `release_all` / `release_keyboard`（例外は集めて返す）・text の前後 = `suspend_keyboard` / `resume_keyboard`。変化は `on_change` で presentation のステータス更新へ
  - 持ち主の受け渡し: `perform_action` の引数ではなく、runner の `_owner_scope(key)`（`sequence_runner.py:92`）が `HeldInputs.owner_scope` で**最上段のキー**を一時的に差し替え、`ActionExecutor._execute_key_hold` がそれを読む（入れ子・例外時も元に戻る。スコープ外の実行は持ち主 `""`＝`release_all` か、その実行自身のエラーの通知前〔`_report_held_error`〕で離れる）
  - 離す入口（runner・`features.md` §4.2.12 の表の行との対応）: 連続実行の終わり / 一時停止 = `run_to_end.py` の `stop_run_to_end` / `pause_run_to_end`（呼び出し先の中の停止の行の一時停止は `call_run_to_end.py` が `release_held=False`）・開始時の破棄（`run_to_end.py:24`）/
    状態を消す契機 = `run_to_end.py` の `on_runtime_reset`（全部）/ 一時停止中のものを捨てる = `discard_paused` → `stop_run_to_end` / `cancel_pending_wait` 経由 / 単発の呼び出しの一時停止 = `input_acceptance.py` の `_pause_single_call` /
    単発の待機の取り消し = `sequence_runner.py` の `cancel_pending_waits` / トリガーの削除・キー変更・有効な行の交代 = `cancel_pending_wait`（`trigger_row_edit.py` 等から）/ 編集・位置の変更 = `reset_loop_frames` / 先頭へ = `_control` の rewind /
    末尾 = `sequence_runner.py`（単発の回り込みの前）・`send_wait.py`（待機の前）・`call_wait.py`（最上段の末尾だけ）・`call_run_to_end.py` / `file_line_wait.py`（最後の行の停止）/ 連動の末尾 = `linked_call.py` / エラーの通知前 = `_report_error`・`ActionExecutor._report_held_error`。
   キーマップの切替 / アクティブの削除は `release_all_held`（presentation の `keymap_panel_controller.py` が呼ぶ）。離す送信が失敗したものは集合に残る（`held_inputs.py` の `_release_records`・`_press` の補償）
  - 停止後の予約済み入力: `hook_controller.py` の `on_input_event` が `after(0)` のコールバックの実行時に、フック停止中・キーマップ一時停止中なら `TriggerAction` / `SendKeyAction` を実行しない
  - 送信: `infrastructure/input_gateway.py`（マウスのボタンの `mouse_down` / `mouse_up`・FAILSAFE を外す / 拡張キーは `keyboard._listener.is_replaying` を立てて記録に載せない / `write_text` は `restore_state_after=False`）。text の前後の離す / 押し直すは `ActionExecutor._write_text`
  - presentation: `app.py`（`on_close` の finally で `release_all`。キーリピートの配線は phase 52 の項）/ `controllers/hook_controller.py`（`stop_hook` / `toggle_custom_input_enabled` の finally で解放）/
    `controllers/trigger_panel/trigger_panel_controller.py`（ステータスの「押下中: ...」）/ `controllers/action_list_rendering.py`（簡易表示の要約）/
    `dialogs/action_key_hold_fields.py`（ダイアログの入力欄・「1キーを記録」は `tk_keys.normalize_key_hold_tk_key_event` で修飾キーの左右を区別・phase 52）
  - テスト: `tests/test_key_hold.py` / `test_held_inputs.py` / `test_action_executor_key_hold.py` / `test_sequence_runner_key_hold.py` / `tests_ui/test_action_dialog_key_hold.py` / `test_task06_keymap_management_ui.py` / `test_sequence_control_review_fixes.py`
- phase 52（key_hold のキーリピート `repeat`。仕様 = `features.md` §4.2.12「キーリピート」・§4.6 / `data_schema.md` §5.11.9 / `key_input.md` §7.7。判断 = `decisions_archive/52_key_hold_auto_repeat.md`）:
  - domain: `domain/key_hold.py`（`MODIFIER_KEY_NAMES`・`is_modifier_key`・`wants_repeat`・`is_repeat_enabled`・一覧の `（リピート）`）
  - タイマー: `application/key_repeat.py` の `KeyRepeater`（対象は高々 1 つ・世代番号で古い予約を捨てる・`pause_for_text` / `resume_after_text`・`begin_suppress` / `end_suppress` の入れ子）。
    `after` / `after_cancel` / `get_timing` はコンストラクタで、送り直しの送信と失敗の口は `HeldInputs` が `set_callbacks` で渡す（後始末の離すを `HeldInputs` 経由にするため）。送信の callback は `send(identity, key)`（phase 65・key は表示・エラー用）
  - 連携: `HeldInputs`（押す・離す・自動の解放・`suspend_keyboard` の前で止める・`_send_repeat` / `_repeat_failed`・`on_repeat_error`）/ `ActionExecutor`（key_hold で `is_repeat_enabled` を渡す・hotkey・直接置換の前に `stop_repeat_for_keys`）
  - OS の設定: `infrastructure/input_gateway.py` のモジュール関数 `keyboard_repeat_timing` → `get_backend().keyboard.repeat_timing()`（換算・既定値は `infrastructure/os_backend/windows/keyboard_backend.py`）
  - presentation: `app.py`（`KeyRepeater` の生成と注入・`repeat_suppressed`・`_show_runtime_error`）/ `controllers/hook_controller.py` の `show_action_error`（表示中の抑止）/ `dialogs/action_key_hold_fields.py`（チェックと表示の切替）・`dialogs/action_dialog.py`（組み直しで `repeat`）
  - テスト: `tests/test_key_repeat.py` / `test_held_inputs_repeat.py` / `test_input_gateway_repeat.py` / `test_key_hold.py` / `test_action_executor_key_hold.py` / `tests_ui/test_action_dialog_key_hold.py` / `test_key_hold_presentation.py`
- phase 53（アプリの窓が前面のときはキーリピートしない。仕様 = `features.md` §4.2.12「キーリピート」/ `key_input.md` §7.7。判断 = `decisions_archive/53_repeat_stop_on_own_foreground.md`）:
  - 前面判定: `get_backend().window.is_own_process_foreground` → `infrastructure/os_backend/windows/win32_window.py`（`@cache` の `_user32` で専用の user32）
  - `KeyRepeater` の任意引数 `is_blocked`（`_fire` でだけ呼ぶ・真なら `stop`・呼び出しの例外は吸収して止めない〔ログは初回だけ〕）。App の `KeyRepeater` 生成で注入（`app.py`）
  - テスト: `tests/test_key_repeat.py` / `test_input_gateway_repeat.py` / `tests_ui/test_key_hold_presentation.py`
- phase 54（テンキーの区別。仕様 = `key_input.md` §7.7・§7.8 / `data_schema.md` §5.1 / `features.md` §4.2.12。判断 = `decisions_archive/54_numpad_key_distinction.md`）:
  - 名前の表と入力の名前: `domain/numpad_keys.py`（16 名 ↔ スキャンコード + 拡張・`numpad_name_from_event(scan_code, is_keypad)`・予約名 `is_reserved_numpad_name`）。`application/input_router.py` と `key_state_manager.py` の `_extract_key_name` が最初に使い、テンキーでないイベントではレイアウトの表の名前を捨てる
  - 検査・送信・同じキー: `infrastructure/input_gateway.py`（`validate_key_name` が表の名前を許可・予約名を拒否）→ `os_backend/windows/keyboard_backend.py`（`press_key`・`release_key`・`send_hotkey` の送信先は表の名前を `_send_numpad_event`〔専用 user32 の `SendInput` スキャンコード入力・`is_replaying`〕で送る / `key_identity` は表 → 拡張キー表 → keyboard の先頭〔0xE0xx は拡張に読み替え〕→ レイアウトの `scan_code`〔phase 62〕）
  - 記録: `presentation/tk_keys.py` の `numpad_name_from_tk_event(keycode, state)` → `get_backend().tk_keys.numpad_name` → `windows/tk_key_translator.py`（Windows の keycode と extended bit の判定・名前の表）。`resolve_input_key_name`（トリガー / 切替キー / 停止キーの記録・グリッド・phase 105）・`normalize_tk_key_event` / `normalize_key_hold_tk_key_event`（hotkey の記録・key_hold の「1キーを記録」）・`keyboard_window.py` の置換先キーの記録から利用する
  - テスト: `tests/test_numpad_keys.py` / `test_tk_keys.py` / `test_input_router.py` / `test_key_state_manager.py` / `test_key_overlap.py` / `test_input_gateway_send.py` / `tests_ui/test_action_dialog_key_hold.py` / `test_keymap_switch_batch_dialog.py`
- phase 55（キーボードUIのウィンドウ改善。仕様 = `features.md` §4.6「キーボード表示のウィンドウ」。判断 = `decisions_archive/55_keyboard_ui_window.md`）:
  - タイトル: `presentation/keyboard_window.py` の `keyboard_window_title(layout_name, editing_key)`（純関数）→ `_update_title`（ステータス欄は削除）
  - 縦横比: 計算は `presentation/keyboard_window_size.py`（`layout_aspect` / `size_from_width` / `size_from_height` / `minimum_size` / `corrected_size`・tkinter 非依存）。
    補正は `KeyboardWindow` の `<Configure>`（`event.widget is self` のみ）→ 150ms の予約 `_settle_size`（マウスのボタンが押されていれば置き直し）/ `update_layout` は `layout_id`・比率・最小のいずれかが変わったときだけ `_apply_ratio_to_base`（phase 69 で条件を拡張・下記 phase 69）/ 最大化・最小化中は `_ratio_pending` → 通常へ戻った Configure または `<Map>` で `_apply_pending_ratio`
  - 前面化: `LayoutController` の `on_keyboard_topmost_changed` / `apply_keyboard_topmost`（実効値 = `ui_vars.keyboard_always_on_top_var` ∧ ¬`_topmost_released`）/ 監視 `_watch_topmost_tick`（200ms・前面がダイアログ or `grab_current()` 有りで一時解除・ダイアログ前面で入ったときは直下へ置く）
  - `get_backend().window` の `is_mouse_button_down` / `foreground_own_window` / `place_window_below` が `infrastructure/os_backend/windows/win32_window.py` に委譲（`GetAsyncKeyState` 左右・自プロセスの前面 HWND・`SetWindowPos` NOSIZE|NOMOVE|NOACTIVATE）。
    **App が backend のメソッドを属性として注入**（`app.is_mouse_button_down` / `app.foreground_own_window` / `app.place_window_below`）。`LayoutController` は `window_handle` で識別子を取得し、等値比較でダイアログを判定、重なり順の変更には窓オブジェクトを渡す。この経路の presentation は ctypes を呼ばない
  - テスト: `tests/test_keyboard_window_title.py` / `test_keyboard_window_size.py` / `test_win32_window.py` / `tests_ui/test_app_ui_flows.py`（`test_keyboard_window_*`）
- phase 59（キーボードUI の左右の修飾キーの区別と割り当て禁止のキー。仕様 = `features.md` §4.3「割り当て禁止のキー」・§4.6「キーボード表示のウィンドウ」/ `key_input.md` §7.1・§7.4。判断 = `decisions_archive/59_keyboard_ui_left_right_modifiers.md`）:
  - 左右の修飾キー: `presentation/keyboard_window.py` の `_LOOKUP_KEY_BY_ID` だけで決まる（`redraw` で引いたキー名が表示・色・`_key_bounds`・編集・右クリック・タイトルへ渡る）
  - 禁止の判定: `domain/key_identifiers.py` の `PROHIBITED_ASSIGN_KEY_NAMES` / `is_prohibited_assign_key(name)`。使う側 = `keyboard_window.py`（色・左クリック）/ `KeymapPanelController.assign_keymap_from_keyboard_ui`（割り当ての入口で拒否）・`validate_keymap_switch_assignment`（`exclude_switch_key` = 今の切替キーと違うときだけ拒否）/ `application/keymap_switch_batch.validate_switch_batch`（`_current_switches` で今の切替キーを逆引き）/ 2 つの切替キーのダイアログの取得
  - レイアウトの見本: `config/user/keylayout/jis.json`（全キーの JIS）・`jis_test.json`・`de.json`・`us_tkl.json`（phase 69）・Mac 用 `us_mac.json` / `jis_mac.json`（phase 75 task_09b・修飾キーは `command_*` / `option_*`・fn は割り当て禁止の枠・`jis_mac` は `yen` / `ro` で JIS 判定）（`.gitignore` の `config/` に当たるので `git add -f` で追跡）。検査 = `tests/test_keyboard_layout_files.py`
  - テスト: `tests/test_prohibited_assign_keys.py`・`test_keyboard_layout_files.py`・`test_input_router.py`（`alt gr`）・`test_keymap_switch_batch.py` / `tests_ui/test_keyboard_window_left_right.py`・`test_prohibited_assign_keys_ui.py`
- phase 60（キーの記録中は IME を OFF にする。仕様 = `key_input.md` §7.4「記録の入口」「記録中の IME」「判別できないキー」。判断 = `decisions_archive/60_ime_off_during_key_capture.md`）:
  - 口: `infrastructure/os_backend/windows/own_ime_status.py`（状態なし・`_Win32OwnImeApi` は初回に 1 回生成・失敗は `None` / `False`）。送信用の `windows/ime_control.py` とは別物で状態も共有しない
  - 部品: `presentation/key_capture_ime.py` の `KeyCaptureImeTracker`（ルート窓オブジェクトを backend に渡す）。`os_backend` の公開面を通して利用する。入口は既存の開始 / 停止の関数から `begin_key_capture(owner, window)` / `end_key_capture(owner)` を呼ぶ:
    #1 `controllers/key_capture.py`（`start` / `stop`・window = App）/ #2 `dialogs/trigger_dialog.py` / #3 `dialogs/keymap_edit_dialog.py` / #4 `dialogs/keymap_switch_batch_dialog.py`（`_start_capture` / `_stop_capture`）/
    #5 `dialogs/action_dialog.py`（`_start_recording` / `_stop_recording`）/ #6 `dialogs/action_key_hold_fields.py`（`start_recording` / `stop_recording`・owner = 欄・window = ダイアログ）/
    #7 `keyboard_window.py`（`_begin_edit` の編集中でないときだけ / `_cancel_edit`）/ #8 `dialogs/grid_editor_window.py`（`__init__` の `grab_modal` の直前・終了は `<Destroy>` のみ）
  - `??`: 各入口で `tk_keys.is_unresolved_capture_key` を見て記録しない。案内の欄 = #2・#3・#4・#6
  - 前提: `unbind("<Destroy>", funcid)` が自分の結び付けだけを外すのは Python 3.13 以降（それより前は同じ窓の `<Destroy>` を全部外す）
  - テスト: `tests/test_own_ime_status.py`・`test_key_capture_ime.py`・`test_tk_keys.py` / `tests_ui/test_capture_ime_entries.py`（`key_capture_ime._default_tracker` を偽の get / set の tracker に差し替え）。記録を始めるほかの tests_ui は先頭で `capture_tracker_stub.use_stub_capture_tracker()` を呼び、利用者の入力ソースを切り替えない（phase 106）
- phase 66（キーの記録で JIS の特殊キーを記録する。仕様 = `key_input.md` §7.4「記録用のフック」。判断 = `decisions_archive/66_capture_jis_special_keys.md`）:
  - フック: `presentation/key_capture_hook.py` の `KeyCaptureHook`（`App` の `__init__` で `self.layout` の後に作り `configure_capture_hook`・`on_close` で `shutdown_capture_hook`）。tracker の 0 → 1 / 1 → 0 で `activate` / `deactivate`。`accepts_command=capture_accepts_command` を渡す（phase 107）
  - 入口: 8 入口とも KeyPress の処理を「名前を作る」と「名前を受けて記録する（`_record_key` / #5 は `_record_nonmod_key`）」に分け、後者を `begin_key_capture(owner, window, on_hook_key)` に渡す。#7 `keyboard_window._begin_edit` は元キーのクリックごとに begin / #8 `grid_editor_window` は記録先の選択の変更ごとに `_capture_target_changed`（`screen_grid/grid_editor_panel.py` の操作キー・細分化の選択からも呼ぶ）
  - テスト: `tests/test_key_capture_hook.py`・`test_key_capture_ime.py` / `tests_ui/test_capture_hook_entries.py`（tracker の記録用のフックを外して受け取りの関数を直接呼ぶ）。tests_ui の App は差し替えた tracker に本物の記録用のフックを設定するが、既定のレイアウトでは対象のキーが無く素通し
- phase 94（キーの記録中に記録欄が貼り付けをしない。仕様 = `key_input.md` §7.4「記録中の記録欄のクリップボード」。判断 = `decisions_archive/94_capture_field_clipboard_guard.md`）:
  - 部品: `presentation/capture_field_clipboard.py`。`block_clipboard_events(widget)` は `winfo_class()`（例 `TEntry`）の全 bind のうち 3 つの仮想イベント以外を写しの tag `KeyseqCaptureClipboardGuard<クラス名>` へ Tcl で複写し、bindtags のクラスの tag を同じ位置で写しに置き換える（既に写しなら何もしない）。`unblock_clipboard_events(widget)` は元のクラス名へ戻す。`None`・破棄済み（`TclError`）は何もしない。`key_capture_ime.py` には依存しない
  - 方式の理由: 先頭に tag を足して `"break"` を返すと、後続の窓の `<KeyPress>`（記録の処理）まで止まり ⌘C / ⌘V / ⌘X が記録できなくなる（task_02 の実機目視で判明）
  - 入口（記録の開始で block・終了で unblock）: #1 `controllers/key_capture.py`（`start` / `stop`・block した欄を `_clipboard_blocked_entry` に覚えて外す）/ #2 `dialogs/trigger_dialog.py`（`_start_capture` / `_stop_capture`・`key_entry`）/ #5 `dialogs/action_dialog.py`（`_start_recording` / `_stop_recording`・`value_entry`）/ #6 `dialogs/action_key_hold_fields.py`（`start_recording` / `stop_recording`・`key_entry`）
  - テスト: `tests_ui/test_capture_field_clipboard.py`（`::ttk::entry::Paste` / `Cut` / `Copy` を記録用の proc に差し替えて本物のクリップボードに触れない・⌘ / Ctrl 付きの物理キーが窓の `<KeyPress>` に届き proc が呼ばれないこと・4 入口の開始 / 終了）
- phase 63（押下だけが届くキー〔無変換 241・変換 242〕の組み直し。仕様 = `key_input.md` §7.1・§7.2・§7.3「押下だけのキーの組み直し」・§7.7 / `features.md` §4.6「レイアウトの JSON の `extra_scan_codes`」「押下だけのキーの直接置換の枠」。判断 = `decisions_archive/63_make_only_keys.md`）:
  - 表: `domain/make_only_keys.py`（`MAKE_ONLY_SCAN_CODES` = {241, 242}・`is_make_only_scan_code`）
  - 状態機械: `application/make_only_keys.py` の `MakeOnlyKeyFilter`（`handle(event)` は表に無い走査コードなら `None`・ある場合は `MakeOnlyResult`〔accept・routes・generation〕/ `clear()` で世代を上げる / 1 本のロック / 定数 `PAIR_WINDOW_S` = 16 ms・`CONTINUATION_WINDOW_S` = 60 ms / 作るイベント `SyntheticKeyEvent`）。依存は外から注入（`route` = `input_router.handle`・`release_state` = `key_state_manager.handle_event`・`clock` = `time.perf_counter`・`schedule` = `application/delayed_calls.py` の `DelayedCallWorker.schedule`〔1 本のワーカー〕・`get_hook_pause_count`・`get_repeat_delay_ms` = `keyboard_repeat_timing()[0]`・`on_routes`・`trace`）
  - 組み立て: `presentation/app.py`（`self.make_only_keys`・`_make_only_trace` は `debug_jis_special_key_events` が真のときだけ書く）
  - 計測用のデバッグ出力（task_03c・フェーズ後も残す〔ユーザー判断 2026-10-20〕）: `debug_jis_special_key_events` が真のとき標準出力へ `[make-only]`（状態機械の判定の経過・`app._make_only_trace`）/ `[hook]`（**全キー**のイベントの走査コード・名前・accept・actions 数・送信ガード・処理時間・`hook_controller.on_input_event`）/ `[ui]`（予約した actions の実行と世代の照合・`_trace_ui_action`）
  - 呼び出し口: `controllers/hook_controller.py` の `on_input_event` が先に `make_only_keys.handle` を呼び、`None` なら今の経路。actions は `_schedule_make_only_routes` → 注入された dispatch（既定 `after(0)`）で世代つきに予約し `_execute_make_only_action` で世代が違えば捨てる。タイマーの確定は `schedule_make_only_routes`（UI スレッドへ）。消去 = `start_hook` / `stop_hook` で `make_only_keys.clear()`
  - 名前: `keyboard_layouts.py`（`KeySpec.extra_scan_codes`・読込の検証）/ `layout_controller.py`（デバッグ出力の判定で `extra_scan_codes` も見る）/ 見本 `config/user/keylayout/jis.json`
  - テスト: `tests/test_make_only_keys.py`・`test_make_only_keys_integration.py`・`test_keyboard_layout_files.py`・`test_layout_controller_scan_code.py`・`test_hook_coordinator.py` / `tests_ui/test_hook_controller_reserved_actions.py`・`test_hook_controller_teardown.py`・`test_make_only_key_color_ui.py`
- phase 69（キーボードUIのキー名の表示と最小サイズ。仕様 = `features.md` §4.6「キーボード表示のウィンドウ」〔最小の大きさ・幅の記録・キーの文字・レイアウトの JSON の `label` の改行と `key_display_names`〕/ `data_schema.md` §5.4 `keyboard_window_widths`。判断 = `decisions_archive/69_keyboard_ui_key_labels.md`）:
  - 文字合わせ: `presentation/keyboard_key_text.py` の `fit_key_text` → `keyboard_window.redraw`（フォントは px 指定の負の値・`(px, bold)` ごとに `tkfont.Font` を使い回す・`create_text` に `width` を渡さない）
  - 送信先の表示名: `keyboard_layouts.KeyboardLayout.key_display_names`（正規化済みの組の tuple）・`key_display_name(key)` → `keyboard_window.redraw` が kind == keymap の枠で引く（描画のたびに今のレイアウトから引く）
  - 最小と当て直し: `keyboard_window` の `_extent` / `_minimum`・`update_layout` は `layout_id`・比率・最小のいずれかの変化で当て直す・最大化 / 最小化中は `_ratio_pending` で保留し、保留中の Configure は当て直しの予約に回す（補正・記録にしない）
  - 幅の記録: `KeyboardWindow(get_saved_width=, on_width_settled=)` のコールバック（キーボードUIは config を読み書きしない）→ `controllers/layout_controller.py` の `_get_saved_keyboard_window_width` / `_save_keyboard_window_width`（`StartupIo.write_startup` 1 本）。記録は `_settle_size` の利用者の操作の補正の確定でだけ（`_record_settled_width`・保留を解く経路では書かない）
  - 記号キーの表示（phase 74・仕様 = `features.md` §4.6「記号キーのキー名の表示」）: `domain/key_symbols.py` の `display_key_name`（表示専用・保存値は変えない）。`keyboard_window.redraw`（`key_display_names` が優先）・`domain/config.format_trigger_list_item`・`domain/key_hold.format_key_hold_value` から呼ぶ。修飾キーの表示名の差し替えと表示専用の変数・trace は撤去し、一覧・ダイアログ・キー名を差し込む文言にはキー名そのものを表示する（phase 75・task_09e・暫定 57 §5.3.4）。aqua の Command+Option+P は `menu_bar.py` が keycode の上位 8 ビット（35）で判定
  - キー置換の Shift 付きの記号（phase 74・仕様 = `key_input.md`）: 記録 = `keyboard_window._record_key` の `_SHIFTED_TARGET_NAMES`（Shift ありの `yen` / `ro` → `bar` / `underscore`）/ 送信 = `action_executor._send_mapped_key` → `InputGateway.send_mapped_key`（`_needs_shift` = keyboard の先頭候補の修飾）
  - 置換先の英字の大文字（phase 81・仕様 = `key_input.md` §7.4・`data_schema.md` §5.6）: 正規化 = `domain/config.normalize_mapping_target`（`A`〜`Z` の 1 文字だけ大文字を保つ・他は `normalize_key_name`。大文字かの判定は `is_uppercase_mapping_target` に一本化し、両 OS の backend・`keyboard_window` もこれを使う・提案書 29）を読込（`_normalize_keymap_mappings`）・`keymap_service`（置換先の取得・`set_mapping`）・`input_router`・`keyboard_window`（枠の表示・大文字は `key_display_name` を引かない）・`keymap_panel_controller.assign_keymap_from_keyboard_ui` で使う / 記録 = `_record_key` で Shift + `a`〜`z` → 大文字 / 送信 = 各 OS の `resolve_send` が小文字の名前で解き `needs_shift` を真に（macOS は `mac_shift`）・`InputGateway.send_mapped_key` は物理の状態に `KeyboardBackend.sent_modifiers_down`（macOS = 送信済みの修飾・Windows = 常に偽）を合わせて Shift を足すか決める
  - 見本: `config/user/keylayout/us_tkl.json`（内蔵の US TKL と同じ行・`us_tkl_sample`・`git add -f`）・jis.json の `key_display_names` と `label` の改行
  - テスト: `tests/test_keyboard_layout_files.py`（表の読込・見本と内蔵の一致）・`test_keyboard_key_text.py`・`test_keyboard_window_size.py` / `tests_ui/test_keyboard_key_text.py`・`test_app_ui_flows.py`（`test_keyboard_window_*`・`write_startup` と `_startup_settings` を差し替えて実 config に書かない）
- phase 84（レイアウトごとのキー名の記号の上書き。仕様 = `features.md` §4.6「レイアウトの JSON の `key_symbols`」「記号キーのキー名の表示」・§4.5「一時的な案内」の下敷き。判断 = `decisions_archive/84_layout_key_symbols.md`）:
  - 読込: `keyboard_layouts._read_key_symbols`（不正なら例外にせず表を空・理由を 1 つ）→ `KeyboardLayout.key_symbols`（正規化済みの組の tuple）・`key_symbols_invalid_reason`（空 = 不正でない・翻訳済みの理由）・`key_symbol_map`（dict を返すプロパティ）
  - 表示: domain の `key_symbols.display_key_name(name, key_symbols)`（表を `normalize_key_name` で引く → `KEY_SYMBOLS` → キー名）・`config.format_trigger_list_item` / `format_action_list_item` / `key_hold.format_key_hold_value` はキーワード引数 `key_symbols`（既定 None・domain はレイアウトを参照しない）。presentation は `LayoutController.current_key_symbols()`（選んでいるレイアウトの `key_symbol_map`・例外は `_LOG.exception` で記録して None・phase 95）を公開の入口にし、`TriggerPanelController._current_key_symbols`（`app.layout` が無ければ None・あれば委譲）から `refresh_triggers`・`refresh_actions`（`build_action_rows`）・「次に実行」の要約（`format_next_action_summary`）へ、`CallViewController._render_rows` は `app.layout.current_key_symbols()` を直接（`layout` が無ければ None）渡す。`keyboard_window.redraw` は表をループの前に 1 回だけ取り（phase 95）、`key_display_name` → `display_key_name(display, key_symbols)`
  - 描き直し: `LayoutController._refresh_lists_after_layout_change` がレイアウトの変更の後の描き直しの唯一の入口（`trigger_panel` があれば `refresh_triggers` + `refresh_actions`〔キーボードUIは `refresh_triggers` の末尾で描き直す〕・無ければ `refresh_keyboard_window` だけ・phase 95 で 1 操作 1 回に）。`on_keyboard_layout_selected`・`add_external_keyboard_layout`・`delete_keyboard_layout`（選んでいるレイアウトの削除も・phase 98 から config.json に書いて成功した後）は `reload_keyboard_layouts(refresh_window=False)` の直後に 1 回。`sync_keyboard_layout_controls` / `reload_keyboard_layouts` は `refresh_window=True`（既定・起動と構成の読込）でキーボードUIだけ描き直し、一覧は描き直さない
  - 警告: `App.set_flash_underlay` / `_flash_underlay`（一時メッセージ領域の下敷き・欄の文言は `App._show_flash_area`〔一時メッセージ、無ければ下敷き・提案書 30〕の 1 か所で決め、`_set_flash_message` / `_clear_flash_message` / `_refresh_status_bar` / `set_flash_underlay` から呼ぶ・`_flash_message` の意味は不変）。`LayoutController._refresh_active_layout` の末尾で選んでいるレイアウトの理由から決め直す（警告の中の名前は `_layout_display_label` = ドロップダウンの表示と同じ・追加の一時メッセージも同じ・phase 95）。追加は `keyboard.layout.added_key_symbols_ignored`
  - 見本: `config/user/keylayout/jis.json`（`backslash` / `\` / `ro` → `＼`）・`us_tkl.json`（空の `{}`）・`git add -f`。逆引き（`tk_keys.py` の `KEY_SYMBOLS` の逆引き）は不変
  - テスト: `tests/test_key_symbols.py`・`test_domain_config.py`・`test_key_hold.py`・`test_keyboard_layout_files.py`・`test_layout_controller_registration.py`・`test_app_control_sync.py`・`tests_ui/test_action_list_rendering.py`・`test_keyboard_key_text.py`・`test_key_hold_presentation.py`
- テスト: `tests/test_sequence_control.py` / `test_sequence_editing.py` / `test_sequence_steps.py` / `test_sequence_history.py` / `test_sequence_runner.py` / `test_file_line_reader.py` /
  `test_action_executor_file_line.py` / `tests_ui/test_action_dialog_control.py` / `test_trigger_panel_controller_action_edit.py` / `test_action_list_rendering.py` / `test_sequence_control_review_fixes.py`。

### キーの送信（infrastructure/input_gateway.py の InputGateway・phase 21）

- OS 非依存の窓口は `InputGateway`。フック・キー解決・送信・同じキーの判定・Shift 要否・リピート設定は `get_backend().keyboard` → `os_backend/windows/keyboard_backend.py` の `WindowsKeyboardBackend`。拡張キーの表と `_needs_shift`・`_send_numpad_event` も同モジュールにある。フックの名前の言語を揃える表 `_HOOK_KEY_NAMES` と逆引きの表 `_build_hook_name_map`（phase 118・`register_global_hook` が登録前に作り、callback を包んで名前だけ替えた複製を渡す）も同モジュール。
- キー名の受付（phase 75 task_09f・暫定 57 §5.3.4）: `accepts_key_name` をキーボードUIの `redraw`（禁止の色）/ `_on_canvas_left_click`（編集開始）、`KeymapPanelController.assign_keymap_from_keyboard_ui`（置換元の確定）、`TriggerRowEditFlow.add_trigger` / `rename_trigger`（追加・キー変更）、`ActionDialog.on_ok`（hotkey の各要素の保存。続けて `App.validate_hotkey` で全キー名を検査し、正規化した値を保存する・phase 78）で使用する。置換先・key_hold は既存の `validate_key_name` → `resolve_send`。切替 / 停止 / トグルキーは各記録の `_record_key` で受付を検査する。修飾キー単独の読み飛ばしと hotkey の修飾キー収集は `domain.key_hold.is_modifier_key` に統一（key_hold の記録は左右つきのまま）。置換元の新規確定は `assign_keymap_from_keyboard_ui` の 1 経路（`KeymapEditDialog` は切替キー・ラベル等の編集）。
- `KeySend`（不変・kind / values は backend だけが解釈する不透明な値）と `KeyboardBackend` / `MouseBackend` の契約は `os_backend/contracts.py`。`SendInput` の構造体と API は `windows/send_input.py`。`App.__init__` は pyautogui による DPI aware の設定を Tk の最初の窓より前に行うため、`super().__init__()` より前に backend を取得する。

- 呼び出し元は `ActionExecutor` だけ（hotkey アクション = `send_hotkey(normalized)` /キーマップの送信先 = `press_key` → `release_key`。send guard は呼び出し元が張る）。
- **キー名の解決**（phase 62・仕様 = `spec_detail/key_input.md` §7.7「キー名 → 走査コードの解決の順」）: `WindowsKeyboardBackend.resolve_send` が テンキー → 拡張キー → keyboard（成功・非空）→ 注入された `resolve_layout_scan_code`（`InputGateway(resolve_layout_scan_code=...)`・`int` で 1〜255・例外は当たらない）→ `ValueError` の順に `KeySend` を返し、`press_key` / `release_key` / `send_hotkey` / `key_identity` / `validate_key_name` が共通に使う。
  **送り方の値**（phase 65）: `resolve_send(key) -> KeySend`（不変の dataclass・種類・値・キー名）と `press_send` / `release_send` / `identity_of(send)` を公開し、`press_key` / `release_key` / `key_identity` はこれらで書く（挙動は不変・keyboard の種類はキー名で送る）。`HeldInputs` が記録に持ち、押したときの送り方で送り直す。レイアウトのキーは `_send_numpad_event(scan, False, ...)` で送る。`send_hotkey` は全キーが keyboard のときだけ `keyboard.send`
- **Windows の拡張キー**（矢印・Home・End・PageUp/PageDown・Insert・Delete・右 Ctrl / 右 Alt・Windows・menu・PrintScreen・NumLock）は、
  `windows/keyboard_backend.py` 内の表（正規化後のキー名 → 仮想キー / スキャンコード）で解決し、`user32.keybd_event` に KEYEVENTF_EXTENDEDKEY を付けて送る
  （`keyboard` ライブラリは拡張フラグを付けないため、`shift+right` 等がテンキー扱いになり範囲選択にならない。仕様は `spec_detail/key_input.md` §7.7）。
  名前の正規化は公開 API の `keyboard.normalize_name`（別名 `pgup` / `del` / `apps` / `win` 等）。
- `send_hotkey`: 要素に拡張キーもテンキーの名前（`key_input.md` §7.8・phase 54）も無ければ従来どおり `keyboard.send(hotkey)`。含む場合は要素を記述順に押して逆順に離し、途中の例外でも押したキーを逆順に離してから再送出する。
- text（`keyboard.write`）・マウス（`pyautogui`）は対象外（マウスは下記「マウス操作」節）。
- **文字の入力中は送り先の IME をオフにする**（phase 41・仕様 = `spec_detail/key_input.md` §7.7）: `write_text`（text・file_line 共通）が
  `os_backend.get_backend().ime` の `disable_for_text()` → `keyboard.write` → `finally` で `restore_after_text(reservation, len(text))`。空文字は IME に触らない。
  `ImeController` が送り先（`GetGUIThreadInfo` のフォーカスの窓 → `ImmGetDefaultIMEWnd`）の状態を `WM_IME_CONTROL` で読み、オンならオフにして IME 窓ごとに予約（世代つき・`threading.Lock`・送信中の数）。
  Win32 は `SendMessageTimeoutW`（200 ms・`SMTO_ABORTIFHUNG`）を**ロックの外**で呼び、呼び出しの後に世代を再検証する（task_03a）。
  戻すのは非デーモンの `threading.Timer`。戻す時刻 = max(前の時刻, 今 + 200 ms + 40 ms × 文字数)・最後の送信が終わってから張る。戻すときは問い合わせてオフのときだけオン。
  予約中の再送は問い合わせ直し、オンなら再びオフ。タイマーを張れない・文字数 0 ならその場で戻す。終了時は `App.on_close` → `InputGateway.restore_ime_now` → `ImeController.restore_all_now`（全予約をその場で戻し、以後は予約しない）。
  Win32 の失敗は `logging` に記録して送信だけ続ける。Win32 呼び出し（`_Win32ImeApi`）・タイマー・時計は差し替え可能（`tests/test_ime_control.py` / `tests_ui/test_app_ime_shutdown.py`）。

### マウス操作（infrastructure/input_gateway.py の InputGateway・phase 22）

- `InputGateway` のマウス系公開メソッドは `get_backend().mouse` へ委譲する。以下の実体は OS 共通の `os_backend/pyautogui_mouse.py` の `PyAutoGuiMouseBackend`（pyautogui / pynput・phase 75 task_11a で `windows/mouse_backend.py` から移動）。スクロールとクリックは OS ごと: Windows = `windows/mouse_backend.py` の `WindowsMouseBackend.scroll_mouse`（SendInput・`_build_wheel_inputs` も同モジュール）と `WindowsMouseBackend.click_mouse`（絶対座標の移動〔仮想デスクトップ基準〕＋ clicks 回の押下・離しを 1 回の SendInput で送り、移動前に押される競合を防ぐ・`_build_click_inputs` / `_virtual_screen`）、Mac = `macos/mouse_backend.py` の `MacMouseBackend.scroll_mouse`（`CGEventCreateScrollWheelEvent` の Pixel 単位・1 ノッチ = `PIXELS_PER_NOTCH` 10 px・0 でない値は最低 1 px・横は wheel2 の負 = 右・`OWN_EVENT_MARK` を付ける）。Mac は `click_mouse` / `mouse_down` / `mouse_up` / `drag_mouse` も Quartz で上書きする（pyautogui の Mac 実装はダブルクリックとドラッグが効かないため・ボタンの対応表は `mouse_hold_tap.MOUSE_BUTTON_EVENTS`）。
- クリック位置の取得: `ActionDialog._capture_mouse_position` → `get_backend().mouse.capture_next_click(on_capture)`。Windows backend の daemon の `pynput.mouse.Listener` が次の押下で座標を通知して停止する。ダイアログは既存の 4 回の `after(0)` で X/Y・ヒント・ボタン状態を UI スレッドへ反映する。

- 呼び出し元は `ActionExecutor._execute_mouse_click`（`mouse_click` アクション）と、ホイールの `_execute_mouse_scroll`（下の phase 67 の項）。**send guard には入らない**
  （フックはキーボードのみで自己受信しないため。仕様は `spec_detail/data_schema.md` §5.11.2）。
- `click_mouse`（`pyautogui.click`）= 従来の単発クリック。**FailSafe は従来どおり有効**（触らない）。
- `drag_mouse` = `moveTo → mouseDown → moveTo(duration) → mouseUp`。`mouseUp` は `finally` に置き、
  途中で例外が出てもボタンを離す。**実行中だけ `pyautogui.FAILSAFE` を退避して False にし、`finally` で復元する**
  （離す点が画面の隅だと解放自体が FailSafe に遮られるため。仕様は `data_schema.md` §5.11.4）。
  `dragTo` は使わない（try/finally が無い）。`ctypes` も使わない（pyautogui が OS 別実装を内部で選ぶため）。
- **所要時間の算出は application 層**（`action_executor._execute_mouse_drag` が距離 ÷ `drag_speed` を
  0.15〜5.0 秒へクランプして秒数を渡す）。infrastructure は受け取った秒数で動かすだけ。
- **マウスのホイール（phase 67・仕様 = `data_schema.md` §5.11.10・`features.md` §4.6・判断 = `decisions_archive/67_mouse_scroll_action.md`）**:
  - domain: `domain/mouse_scroll.py`（種類の定数・上限・`MouseScrollSpec`・`parse_mouse_scroll`〔実行時エラーの判定・文字列ならエラー文言〕・`scroll_deltas`〔縦横と 1 事象ごとの符号つきの量〕・一覧の書式 `format_mouse_scroll_value`〔`format_action_list_item` から〕・通知用の `describe_mouse_scroll`・phase 82 の向きの反転 = `ScrollInvert`〔frozen〕・`NO_SCROLL_INVERT`・`coerce_scroll_invert`〔config.json の値の正規化〕・`scroll_invert_to_json`・`apply_scroll_invert`）
  - infrastructure: `InputGateway.scroll_mouse(vertical, deltas, position)` = 座標があれば `move_cursor`（FailSafe を外し待ちなし）→ `_build_wheel_inputs` で `INPUT_MOUSE` の配列（`MOUSEEVENTF_WHEEL` / `HWHEEL`・`mouseData` は `& 0xFFFFFFFF`）→ `SendInput` 1 回（送れた数が足りなければ `OSError`）。**pyautogui のスクロールは使わない**（Windows の `hscroll` が縦に回る・量が生のまま・例外を握りつぶすため）
  - presentation: `dialogs/action_mouse_scroll_fields.py`（ダイアログの欄・`load` / `build_action` / `sync_amount` / `sync_coordinates`）・`dialogs/action_dialog.py`（種類の候補・OK の検査・`_set_mouse_capture_state`・隠れる欄のフォーカス）・`controllers/action_list_rendering.py`（「次に実行」の要約は `format_action_list_item` へ）・phase 82 の向きの反転 = `App._scroll_invert`（起動時に `coerce_scroll_invert` で読む・executor へ `lambda: self._scroll_invert`）・`App.set_scroll_invert`（保存済みと同じなら書かない・`write_startup` が失敗したら `ui_vars.scroll_invert_vertical_var` / `_horizontal_var` を戻す・成功で 1 回の代入）・`views/menu_bar.py` の設定 > スクロールの向き（`menu_commands.defer` 経由）
  - テスト: `tests/test_mouse_scroll.py` / `test_action_executor_mouse_scroll.py` / `test_input_gateway_scroll.py` / `tests_ui/test_action_dialog_mouse_scroll.py` / `test_action_list_rendering.py`・phase 82 = `tests/test_scroll_invert_setting.py` / `tests_ui/test_scroll_invert_menu.py`（メニューの遅延の件数は `tests/test_menu_bar_deferral.py`）
- ドラッグの入力 UI は `dialogs/action_dialog.py`（「ドラッグ」チェックで「離す位置X/Y」・「離す位置を取得」ボタン・速度欄を
  `grid_remove` で出し入れし、X/Y ラベルを「掴む位置」へ、回数欄を `disabled` にして保存値を 1 に固定。
  座標取得は掴む用 / 離す用で排他）。一覧表示の整形は `domain/config.py` の `format_action_list_item`。
- **`actions[]` の読込時正規化は `domain/config.py::normalize_actions` に一本化**（dict 以外の要素を除去し
  `label` を整形、`type` / `button` は**キーがある場合のみ** `coerce_label` する純関数・冪等。phase 30）。呼び出しは 2 系統 = `ensure_config_compatibility` 内（split 読込・単一 JSON）と
  `application/config_service::_normalize_sequence_payload`（個別出力シーケンス JSON の単体読込 / 保存後の戻り値）。
  **application 側は整形規則を持たず domain の関数を呼ぶだけ**（規定は `data_schema.md` §5.11）。
- **JSON 読込時の型正規化は `domain/config.py` の `coerce_key_name` / `coerce_label` に一本化**（phase 24）。
  どちらも**非 str なら `""`** を返す純関数で、`coerce_key_name` は str のとき `normalize_key_name`
  （trim + 小文字化）を通す。適用先は**読込経路すべて**（`ensure_config_compatibility` の
  `triggers[].key` / `triggers[].label` / `keymaps[].id` / `keymaps[].label` / `mappings` の target、
  `normalize_actions` の `label`、`config_service` の `_generate_keymap_id` / `load_keymap_file` /
  `_normalize_sequence_payload`、`split_loading` の `load_triggers_from_trigger_set` / `load_keymap_entry`）。
  phase 73: `keymaps[].id`・`event_type`・ファイル名由来の id は `normalize_identifier`（trim + 小文字化のみ・`minus` → `-` の読み替えなし）。
  **`normalize_key_name(value: str)` のシグネチャは変えない**（呼び出しが 158 箇所あり、Any 受けにすると
  全経路の意味が変わるため）。規定は `data_schema.md` §5.1「型不正の共通規則」。
  例外: `mappings` の target は `normalize_mapping_target`（`A`〜`Z` の 1 文字は大文字のまま・phase 81）。
- **パス系・キー名系にも同じ関数を適用する**（phase 25）。**使い分けは
  「パス = `coerce_label`（trim のみ）/ キー名・id = `coerce_key_name`（trim + 小文字化）」**。
  パスに `coerce_key_name` を使うと小文字化でパスが壊れる（規定は `data_schema.md` §5.5 / §5.7）。
  適用先は `split_loading` の `trigger_set_path` / `active_keymap_path` / `keymaps[].path` /
  `keymaps[].switch_key` / 外部レイアウト登録、`domain/config` の `external_keyboard_layouts` /
  `keymap_switch_keys`、および**参照突合経路**（`reference_scan.py::_source_path`。
  未使用ファイルの整理・参照元の掃除はディスクから生 JSON を直接読む別実装で、
  `ensure_config_compatibility` を通らないため個別に適用が要る）。
  **未対応の残件** = `presentation/controllers/config_io/startup_io.py` の `keymap_set_path`
  （config.json の生値。presentation 層のため phase 25 のスコープ外）。
- **外部レイアウトのパス `external_keyboard_layouts[].path`**（phase 64）: 登録（`LayoutController.add_external_keyboard_layout` →
  `ConfigPaths.to_config_relative_or_absolute`）・読込（`split_loading.normalize_external_keyboard_layouts` →
  `ConfigService.to_config_relative_or_absolute`・冪等）・表示（`collect_keyboard_layouts` / `resolve_registered_layout_path` に
  `paths.config_root` を渡す）が**すべて `config_root` 基準**（§5.7）。親基準の旧表記は移行しない
（単一 JSON の取り込み `keymap_set_io` → `load_legacy_runtime_data` は split_loading を通らず生の値のまま入る = 受容）。
  未使用ファイルの検出（`reference_scan._add_external_layout_references`）だけは旧表記も保護するため両基準の superset のまま（§5.8.9）。
- **runtime 内部キーのパス値 3 種**（`_keymap_source_path` / `_sequence_source_path` / `_trigger_set_source_path`）も
  `ensure_config_compatibility` で**キーがある場合のみ** `coerce_label` する（phase 30・`data_schema.md` §5.7）。
  domain は内部キー名を文字列直値で持つ（application の `ConfigService.INTERNAL_*` を import しない）。
  **読み手（`save_path_resolution` / `split_payloads` / presentation の `config_io/*` 等）は正規化済みの値を前提に無修正**。
- **読み込み履歴の規則は `domain/keymap_set_history.py`**（phase 27・`data_schema.md` §5.12）。
  型不正の正規化 / 重複統合 / 上限 20 / 分類の追加・名前変更・削除・コピー / 名前順の整列を
  **I/O に依存しない純関数**として持ち、**比較キーは呼び出し側から `key_of` で受け取る**
  （`config_root` を知らないため）。`domain/config.py`（353 行）へは足さない。
  拒否（空名・同名・不存在・重複・範囲外）は **`None` を返す**で表現し、呼び出し側が理由を付ける。

---

## ヘルプ（phase 70）

仕様は `spec_detail/features.md` §4.6「ヘルプの窓」「バージョン情報・ライセンス」/ `key_input.md` §7.2（絞り込み欄のフック停止）。

- **`presentation/help/`**: 窓・管理役・本文とライセンスの読込・絞り込みの純関数・同梱データを所有する。domain / application には依存を足さない。
- **付け替え（phase 83）**: `HelpWindowController` の持ち主 = `modal.front_modal()` か App。`on_modal_front_changed` → `after_idle` で `_follow`（App の最小化中は待ち、App の `<Map>` で行う・`stop_following` 後は何もしない）→ `_replace`（再入防止・作り始めと今の持ち主が違えば予約し直す）→ `_build` / `_prepare_window`（控えの復元・付け替えのときだけ `_place_window` = `wait_visibility` → `lower(持ち主)` → `modal.last_input` へ `focus_force`〔`modal.is_own_process_foreground` のときだけ〕・`mark_grab_delegate`・持ち主がモーダルなら `install_grab_handoff`）。控え = 中身（絞り込み・タブ・見出し）はその場で `_save_state`、窓とスクロールは `_schedule_save`（after_idle・Tk 9.1 で `<Map>` の中の問い合わせが落ちる原因になったため）。窓の消え方 = `_destroy_reasons`（user / replaced / failed）と理由なし（元の親が生きていれば控えを捨てる）。`_raise_window` は表示中なら `deiconify` しない・最小化 / 非表示なら aqua（`tk_platform.is_aqua`）は `_recreate_shown`（控えから作り直し）・それ以外は `deiconify`。`HelpWindow` / `HelpTabView` の `export_state` / `apply_state` / `restore_scroll`（先頭に見えている行 `@0,0`・画面に出ていないタブは前の位置）と知らせ 2 つ（`on_state_changed` = 中身 / `on_view_changed` = 窓とスクロール）。テスト = `tests_ui/test_help_follow.py`・`test_help_grab_handoff.py`・`test_modal_front.py`
- **`HelpWindowController`（`app.help`）**: `open(tab)` は持ち主（上の「付け替え」）の子のヘルプを開くか再利用して前面化・タブ切替（絞り込みは保つ）。`open_for_dialog(dialog, tab, target_id)` は `dialog` が持ち主なら持ち主の子として開くか再利用し、持ち主でなければ `dialog` の子として作り直す（新しい窓を先に作る）。絞り込みを空にして飛び先を開く。ダイアログを閉じてもヘルプは残り、持ち主の子へ移る（親と一緒に消えたら控えから作り直す）。`close()` は利用者の閉じ（控えを捨てる）・`stop_following()` は終了の確定後
- **`HelpWindow` / `HelpTabView`**: 非モーダル・非 transient。入力欄の FocusIn だけ既存の `app.hook.suspend_hook_for_dialog()` を呼び、FocusOut / Destroy の先着で `resume_hook_after_dialog()` を 1 回だけ呼ぶ。本文の開閉・一致箇所の表示・見えている文字のコピーはタブ側で扱う。
- **`LicenseWindowController`（`app.license` = `AppLicenseWindow` / `app.third_party_license` = `ThirdPartyLicenseWindow`・phase 110）**: 窓のクラスを受け取り、非モーダルの単一の窓を管理する（表示中は `deiconify` しない・`on_font_changed` は窓が持つときだけ渡す = サードパーティだけ）。`AppLicenseWindow` = 本体の表記と `LICENSE`。`ThirdPartyLicenseWindow` = `tk.PanedWindow` の左に `Treeview`（名前・版・スタイル `License.Treeview`）・右に選んだ行の全文。基底 `_LicenseWindow` が題名・大きさ・`window_menubar.attach`・Escape・`apply_topmost` を持つ。`version_dialog.open_version_dialog` はフックを止めるモーダルで、版は `keyseq.__version__` を参照する。
- **App の配線**: 生成時に管理役を作り、`_apply_font_delta` から `help.on_font_changed()`、終了時に両管理役の `close()`。メインの最前面の切替で両窓の `apply_topmost()` 後に `LayoutController.resync_keyboard_topmost()` を呼び、キーボードUIの重なり順を再同期する（見張りの判定条件は不変）。
- **データ**: `content/help_<言語コード>.json`（ja・en・de）は config の対象外（読む順 = 今の言語 → `en` → `ja`・`help_content.py`・phase 72）。`help_content.py` が全体を検査し、失敗は理由を窓内に表示する。`third_party/third_party.json` の名前・版・ライセンス名・全文ファイル名が同梱物の正（29 行・表示の義務がある C ライブラリの行を含む・行の決め方は features.md「バージョン情報・ライセンス」・phase 79）。`bundled_paths.bundled_root()` に基準位置を集約し、リポジトリ直下の `LICENSE` は複製しない。
- **導線**: `views/menu_bar.py` の「ヘルプ」に「使い方」「よくある質問」・区切り・「バージョン情報」「ライセンス」（サブメニュー「このアプリ」「サードパーティ」）。各対象ダイアログは `add_help_button` と `help_targets.py` の対応を使う（「?」は下端の左寄せ。キーの記録を持つダイアログは `before_open` に Esc と同じ停止の関数を渡し、開く前に記録を止める。`before_open` はダイアログの `_keyseq_help_before_open` にも記録し、`run_before_open(dialog)` でメニューの「ガイド」「FAQ」〔`menu_item_state.open_help_during_modal`〕からも呼ぶ・phase 87）。

---

## Welcome とサンプル（phase 73）

仕様は `spec_detail/features.md` §4.6「Welcome」/ `data_schema.md` §5.14。

- `main.py` → `App(first_launch_welcome=True)`。`app.py` の `_prepare_first_launch`（テーマの後・Welcome の結果の適用とサンプルの書き出し）/ `_finish_first_launch`（読込の後・空で始める・起動設定の書き出し・`deiconify`）
- `presentation/welcome/`: `welcome_window.py`（`WelcomeWindow`。`reopen` で初回 / 再表示を切り替え・文言は `tr_in`）/ `first_launch.py`（`is_first_launch` / `run_first_launch_welcome` / `open_welcome_again`〔フックの停止・再開〕）/ `welcome_result.py`（`WelcomeResult`・配列の表 `WELCOME_LAYOUTS`〔id・表示名・見本のパス・使える OS `platforms`〕・`welcome_layouts(platform_key)`〔その OS で使えるもの〕・言語との対応 `LANGUAGE_LAYOUT_IDS`・`estimate_layout_id(language, platform_key)`・`external_layout_entries`〔起動設定に登録する配列〕・phase 102）
- `application/config_service/sample_install.py`: `install_sample`（`SampleInstallResult.status` = written / existing / incomplete / failed）/ `check_sample_complete` / `sample_keymap_set_path`。書き出し先は `config/user/`（`SAMPLE_DIR = "user"`・phase 77）。構成セットが無いときは `_find_conflicting_children` が `save_plan_execution.preview_child_payloads`（書き込みなしで子の `(path, payload)` を書く順に返す）と既存ファイルを照合し、中身の違う子があれば書かずに incomplete。保存は `save_runtime_data(..., write_startup_entry=False)`。`orphan_scan.py` は旧サンプルの `config/sample/keymap_sets` を参照元に含める（残す）
- `domain/config.py`: `build_base_config(profile)` / `build_sample_config(profile)` / `normalize_identifier`（profile の既定は `WINDOWS_DEFAULT_PROFILE`・`domain/default_profile.py`）。`keymap_set_io.py`: `start_empty`・`restore_default(parent=None)`（配列を保つ）

## カーソルグリッド（phase 56・57）

仕様は `spec_detail/features.md` §4.7（挙動・窓・ダイアログ・編集の窓）/ `data_schema.md` §5.6.1（`grid`）/ `key_input.md` §7.3・§7.4（振り分け・予約キー・取り込みの名前）/ `nonfunctional.md`「カーソルグリッドの座標系」。判断は `decisions_archive/56_screen_grid_cursor.md`・`decisions_archive/57_grid_crosshair_nudge.md`。

- **domain `domain/screen_grid/`**（純関数・tkinter / Win32 非依存）: `models.py`（不変の形 `TopLayout` / `SubLayout`・既定・`new_enabled_grid`・`is_positive_ratio`・`grid_key_name`〔config との循環を避ける・phase 57 で normalize.py から移動〕）/
  `normalize.py`（`normalize_grid`〔`ops` も正規化・既定と同じなら書かない〕・`monitor_identifier`・`top_layout_for` / `sub_layout_of`・`label_position_of`・`has_enabled_grid`。読込時の固定の予約キー = `MODIFIER_KEY_NAMES`）/
  `ops.py`（phase 57: `GRID_OPS`〔重なりの優先順〕・`DEFAULT_OPS`・`OP_LABELS`〔遅延評価する `Mapping`。表示時に `shared.i18n.tr` で引く〕・`FIXED_BACK_KEY` / `FIXED_CLICK_KEY` / `FIXED_OP_KEYS`・`normalize_ops`・`ops_of`〔守りの読み出し〕・`ops_to_json`・`operation_keys` / `default_operation_keys`・`validate_ops`〔編集の窓の OK・固定キーとマスのキーの重なりを含む〕）/
  `geometry.py`（`top_cell_rects` / `sub_cell_rects`・`rect_center`・`can_subdivide`〔4px〕・phase 57: `nudge_step`〔min(16, 1/8)・Shift で 1〕/ `clamp_point`〔0px は 1 点〕）/
  `assignment.py`（`next_free_key`・`reassign_top_keys`・`auto_fill_sub_keys`・`validate_top` / `validate_sub`。phase 57 でキーワード引数 `op_keys`〔None = 既定の操作キー〕を足し、操作キーを飛ばす / 「操作キーと重なっています」で拒否）/
  `editing.py`（段・列の分割と削除・境界の移動〔8px〕・キーの設定。`split_row` / `split_cell` も `op_keys` を受ける）
- **JSON の 4 経路**: `domain/config.py` `_normalize_keymap_compat_fields`（`grid` を正規化して保持）/ `config_service/__init__.py` `_normalize_loaded_keymap` / `split_loading.py` `load_keymap_entry` / `split_payloads.py` `build_keymap_file_payload`（`grid` があれば書く）。後ろの 3 つは `domain/config.py` の `copy_keymap_optional_keys`（任意キーの一覧 `KEYMAP_OPTIONAL_KEYS`）で写す（提案書 22）
- **application `application/screen_grid_session.py`**: `ScreenGridSession`（UI スレッドの状態機械。`sync(keymap_id, grid, active)`・`handle(GridKeyAction)`〔マスのキー > 操作キー・`ops_of` で引き当て〕・`abort()`・世代・クリック点と矢印の移動〔phase 57〕・モニタは `MonitorInfo`〔識別子 + 矩形〕で持つ。
  suppress する集合は `_rebuild_suppression`（常時の集合）+ `_publish_snapshot`（深さ・選択・今の深さのマスのキーで足す実効の集合）で 1 本にする〔phase 57 で `esc_active` を廃止〕。
  移動・クリック・列挙・カーソル位置は注入）。フックのスレッドへは不変の `GridRouteSnapshot`（`visible` / `generation` / `suppress_keys`）を差し替えて公開、窓へは `GridView`（phase 57 で `click_point`）
- **振り分け**: `application/input_router.py` `GridKeyAction` と `get_grid_snapshot`（キーマップ切替の後・トリガーの前の `_route_grid_key`。全キーを `key in suppress_keys` だけで判定）/ 開始・再開の条件 = `hook_coordinator.py` の `has_grid_keymaps`（`hook_controller.py` が `has_enabled_grid` で渡す）
- **infrastructure**: `get_backend().window` の `list_monitor_rects`・`make_click_through_overlay` / `get_backend().tk_keys` の `vk_to_scan_code`・`vk_to_char` → `os_backend/windows/win32_window.py`（user32 は `use_last_error=True`・透過設定には Tk 窓と透明色を渡す〔`make_click_through_overlay(window, color)`・`-transparentcolor` の設定は backend が持つ・phase 75 task_11b〕。Mac は `macos/window_backend.py` と `macos/tk_key_translator.py`）/ `input_gateway.py` `cursor_position`・`move_cursor`・`click_at`（pyautogui・`_pause=False`）
- **presentation**: `app.py` が `ScreenGridController` を作り `InputRouter` へ `snapshot` を渡す・終了で `shutdown` / `layout_controller.refresh_keyboard_window` の先頭で `screen_grid.sync()`（表示の同期の 1 か所）/
  `hook_controller._execute_reserved_action` が `GridKeyAction` を `screen_grid.handle` へ / フォントの変更で `screen_grid.on_font_changed()` /
  ダイアログ: `KeymapEditDialog`（「カーソルグリッドを使う」・「カーソルグリッドを編集…」・下書き・`key_name_from_event`）・`KeymapSwitchBatchDialog`（`grid_option_rows` / phase 108: `grid_editor_context`・`key_name_from_event`・行ごとの下書き `_grid_drafts`・`_edit_grid`〔予約キーに全行の切替キー欄の今の値を足す〕）/
  `screen_grid/`: `grid_overlay_window.py`（選んだマスのクリック点に十字・中央表示は文字を置き換え）・`crosshair.py`（phase 57: `draw_crosshair`〔12px・線幅 2・マスへ切り詰め〕・カーソルグリッドの窓と編集の窓で共有）・`cell_label.py`・
  `grid_editor_panel.py`（phase 57: 操作キーの欄〔`op_selected` / `select_op_key` / `clear_op_selection` / `update_op_buttons`〕・「操作キーを既定に戻す」・操作のボタンと操作キーの欄の 2 列化・OK / キャンセルより上のスクロール領域〔`set_max_height`・`_measure_scroll_area` は値が変わったときだけ configure・中身の Frame 1 つの `<Configure>` だけで測り直し・再入防止・`_scrollbar_shown`〕 / phase 108: キーのボタンは `_make_key_button` で作り、aqua だけ Label の `_AquaKeyButton`〔背景色と凹みが効く・`invoke`〕）/
  `dialogs/grid_editor_window.py`（phase 86: `hands_grab_to_active_child_window()` が真〔macOS〕のときだけ `grab_modal(..., global_grab=True)`・`install_pointer_focus`・窓とパネル自身の `<Map>` で `after_idle(_reapply_stacking)`〔最小化から戻した後の重なり順〕。Windows は触らない / phase 57: `switch_monitor` は `geometry` の直後に `update_idletasks()`〔位置の反映の保留中に `-topmost` を再設定すると Windows で `0,0` に戻るため〕・`set_max_height`〔画面の高さ − 80〕・`ops`・`reset_ops`・選択の排他と Esc の順・`op_keys` を自動割当 / 検査へ・OK で `validate_ops`〔今つながる画面 + 既定 + 細分化のマスのキー〕・結果の `ops`・ドラッグ中の十字 `_drag_related_cells`）/
  `keymap_panel_controller.py`（`apply_keymap_edit` の `new_grid_enabled` / `new_grid_shapes`〔phase 57 で `ops` の写し / 消し〕・`_grid_editor_context`〔自分の切替キーを除く〕・`_grid_key_name_from_event`〔phase 105 で `tk_keys.resolve_input_key_name` の呼び出しだけ〕）/ `keymap_add_flow.py`（新規の行だけ。phase 108: 新規の追加でだけグリッド編集を渡し、下書きの形は `_grid_from_shapes` で `grid` にする）
- テスト: `tests/test_screen_grid*.py`（phase 57: `test_screen_grid_ops.py`・`test_screen_grid_geometry_nudge.py`）・`tests/test_input_router.py`・`tests/test_hook_coordinator.py`・`tests/test_*_screen_grid.py`（infrastructure）/ `tests_ui/test_screen_grid_overlay.py`・`tests_ui/test_grid_editor_window.py`・`tests_ui/test_task06_keymap_management_ui.py`・`tests_ui/test_keymap_switch_batch_dialog.py`
- 構造テストの区分: `GridEditorWindow` は `tests_ui/test_dialog_teardown_flows.py` の `NESTED_CHILD_DIALOGS`（親のダイアログがフックを止める子）

---

## キーボード配列などの 5 つの設定（phase 98）

- 仕様 = `data_schema.md` §5.1・§5.4・§5.8.8（A1）/ `features.md` §4.6「キーボード配列などの設定の保存」。
  5 キー = `keyboard_layout`・`external_keyboard_layouts`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events`・`select_before_run`（全体）。
- **正は `App._startup_settings`（config.json の写し）**。runtime にも同名で載せる（読む側は runtime を読む）。
- application `config_service/environment_settings.py`: `ENVIRONMENT_SETTING_KEYS`・`normalize_environment_settings`（値ごと・bool は厳密）・`apply_environment_settings`（runtime の 5 キーを上書き）。
  split 読込・`build_keymap_set_payload`・`_sanitize_runtime_for_storage`（Export）・`load_import_candidate` は 5 キーを読まない / 書かない。
- presentation: **`App.data` への代入は `App.replace_runtime_data(data)` を通す**（適用してから代入・本番の代入はすべてここ。`data` は property にしていない）。
  書き込みは `StartupIo.write_environment_settings`（上記）→ `LayoutController.on_keyboard_layout_selected`・`add_external_keyboard_layout`・`delete_keyboard_layout`・
  `persist_keyboard_show_physical_key_labels(value)`（`menu_bar._toggle_physical_labels` が切り替えた時点の値を `menu_commands.defer` で渡す）・`App.toggle_select_before_run`。構成セットを未保存にしない。
  キーボードUIの物理キー名は `refresh_keyboard_window` が runtime の値を読む（Var ではない）。Welcome は選んだ配列を `_startup_settings` に入れ `_finish_first_launch` の `write_startup` で書く。
- テスト: `tests/test_environment_settings.py`・`test_startup_environment_settings_write.py`・`test_layout_controller_physical_labels.py` / `tests_ui/test_environment_settings_apply.py`・`test_environment_settings_write.py`。

## Import の OS への読み替え（phase 97）

- 仕様 = `key_input.md` §7.10・`features.md` §4.4・`data_schema.md` §5.2。
- **domain `domain/os_adaptation/`**: `names.py`（OS の値・両 backend の拒否の集合 `MAC_ONLY_MODIFIER_NAMES` / `WINDOWS_ONLY_MODIFIER_NAMES`〔両 backend の `accepts_key_name` が参照〕・別名の表・押す側 / 出力側の表・例外表・相手の無いキー）/ `paths.py`（絶対パスの文字の形の判定・相対パスの区切り）/ `adapt.py`（`decide_adaptation` → `AdaptationDecision` / `adapt_runtime` → 写しと `AdaptationReport`〔件数・`SkippedItem`（`ItemLocation`・値・reason 定数）〕。入力を書き換えない純関数）。
- application `config_service/import_adaptation.py`・presentation `config_io/import_os_adaptation.py`（上の表と構成図）。

## キーマップとトリガーセット（phase 34）

仕様は `spec_detail/data_schema.md` §5.13（データ・読込移行・保存）/ `key_input.md` §7.3（優先順位・重複）/ `features.md` §4.1・§4.3・§4.5（UI）。

- **口 `domain/keymap_triggers.py`**: アクティブなキーマップのトリガー一覧の取得・確保・代入（`get_active_triggers` / `ensure_active_triggers` /
  `set_active_triggers`）と、共有実体の列挙（`iter_trigger_sets` = 同一 list を共有するキーマップ群を一覧順の代表でまとめる / `trigger_set_members` /
  `trigger_set_owner`）、キーマップ1 つ以上の保証（`ensure_at_least_one_keymap`）、単一 JSON の移行（`migrate_single_json_triggers`）、
  読み取り専用の `keymap_trigger_list`（保存の対象の固定用）と、キーマップの写し `duplicate_keymap`（内部の値を除く深い写し・トリガー一覧を共有しない。phase 43）。
  **presentation は runtime の `"triggers"` を直接書かない**（`tests/test_keymap_triggers.py` の静的テストで固定）。
- **runtime の形**: 各 `keymaps[]` 要素が `triggers` とトリガーセットの内部キー（`_trigger_set_source_path` / `_parent_refs` / `_dirty`）を持つ。
  トップレベル `triggers` は `[]`。移行状態はトップレベル `_legacy_trigger_set`（状態・旧値・移行先キーマップ ID・`auto_created`）。
  既定データ `build_sample_config()` は新形式（`keymaps[].triggers`）。`KeymapService.ensure_active_keymap` は `keymap_1` / label 空へ統一。
- **読込** `config_service/split_loading.py`: キーマップファイルの `trigger_set_path` を `attach_trigger_set`（同じ解決先は同一 list を共有）で読む。
  旧形式の移行（項目の無いキーマップのみ・同ファイル参照なら same・移行できなければ「旧トリガーセット（<stem>）」を自動作成。既存ラベルは変更しない）もここ。
 キーマップの個別読込（`config_service.load_keymap_file` / `keymap_file_io`）も同じ `attach_trigger_set` を使う。
- **保存** `config_service/split_payloads.py` / `save_plan_execution.py` / `save_plan.py`: トリガーセットの実体ごとの payload と行（識別子 = 代表キーマップ id）、
 出力シーケンスの合成キー（`save_plan.compose_sequence_key` / `split_sequence_key`・区切り `\x1f`）、計画全体の衝突回避、依存 3 段
  （`find_dependency_blocked_parents`）、§5.13.4 の決定表、移行したトリガーセットの `_parent_refs` の後処理。
 キーマップの個別保存計画は `config_service/keymap_save_plan.py`（phase 36 で `__init__.py` から切り出し）。
  個別キーマップ保存は runtime の list 同一性を保つため意図的に `ensure_config_compatibility` を通さない（入口で正規化済み）。
- **重なり判定 `application/key_overlap.py`**: `analyze_key_overlaps` が停止 / トグル / 切替 / 置換 / トリガーの重なりを判定し、
  読み取り専用の索引（`MappingProxyType`）を持つ `KeyOverlapAnalysis` を返す。**App が表を保持し差し替える**（`_key_overlap_report` /
  `_refresh_key_overlap_report`）。作り直しの契機はトリガー一覧・キーマップ一覧の再描画・停止 / トグルキーの変更（trace）・読込
  （`KeymapSetIo.apply_loaded_data_to_ui`）。グレー表示・§7.3 の案内・編集時拒否・開始検証が同じ表を使い、`InputRouter` は表を引くだけ。
- **入力判定** `application/input_router.py`: 停止 > トグル > キーマップ切替 > トリガー > 置換（カーソルグリッドの表示中はキーマップ切替の後にカーソルグリッドの判定・「カーソルグリッド（phase 56・57）」節）。案内用の `InputRoute.shadowed` を付け、
  `ActionExecutor.on_shadowed_action` → `HookController` がステータスバーの一時メッセージ（`App._set_flash_message`）に出す（停止時は併記）。
- **切替と実行位置** `application/app_state.py`: 実行位置・選択行はトリガー一覧の実体（代表キーマップ id）ごと（`indices_for` / `keymap_indices` /
  `selected_trigger_indices`・代表削除で `rekey_trigger_set`）。連続実行中の切替可否は `AppState.can_switch_keymap` の 1 箇所で、
  一覧の選択・切替キー（`ActionExecutor`）・アクティブの削除が共有する。
- **キーマップ管理** `controllers/keymap_panel/`（`keymap_panel_controller.py` + 追加フロー `keymap_add_flow.py` + 一覧の操作 `keymap_list_edit.py`）: 一覧の選択 = アクティブ化（未保存にしない）・
  追加 / 個別読込 / 貼り付けは `KeymapAddFlow` の 1 経路（切替キー未設定の既存と増やすキーマップを `KeymapSwitchBatchDialog` でまとめて設定。検査は
  `application/keymap_switch_batch.py` の `validate_switch_batch` = 反映後の完成予定の状態に `analyze_key_overlaps` を当てる純関数。OK で一括確定・キャンセルで無変更・アクティブ不変。phase 43）・
  編集（ダブルクリック・`KeymapEditDialog`・2 つ以上で切替キー空不可）・削除（1 つなら不可・移行先なら移行記録を消す）・グレー表示。
  並べ替えの禁止条件は `SequenceRunner.has_any_active_execution`（全トリガー一覧の連続実行・呼び出しの文脈・保留中のステップ・待ち・file_line の読込に加え、単発実行中の再入防止〔`reentry_guard`〕も見る＝正本の条件より少し厳しい）。個別読込の二重読込拒否は `keymap_file_io`。
- **保存計画の出力シーケンス識別子**（phase 43）: `application/save_plan.py` の `compose_sequence_key` / `split_sequence_key`（同じキーの 2 番目以降だけ何番目かを加える・1 番目は従来と同一）/
  `sequence_rows`。対象の固定と照合は `controllers/config_io/save_target_snapshot.py`。

---

## 画面の文言の多言語対応（phase 72）

仕様は `spec_detail/features.md` §4.6「言語」/ `ui_terms.md` §1「多言語の扱い」・§3「英語の表記の規則」/ `data_schema.md` §5.4（`ui_language`）。

- **`keyseq/shared/i18n/`（`catalog.py`）**: `tr(key, /, **params)`（今の言語）/ `tr_in(lang, key, /, **params)`（指定言語で 1 回だけ・切り替え後の知らせ用）。最初の引数は位置専用（文言に `{key}` を差し込む箇所があるため）。
  `available_languages()`（`locales/` の読めたファイル・`ja`・`en`・コード順）/ `resolve_language(value)`（一覧に無ければ `en`）/ `set_language` / `current_language`。
  カタログはモジュール内に 1 つ・遅延読込・ロックで保護。言語を決める前の `tr` は `ja`。探す順 = 選んだ言語 → `en` → `ja` → キー（キーごとに 1 回 warning）。
  テスト用 = `fix_language(code)`（以後 `set_language` を無視）/ `reset_for_tests(locales_dir)`（locales の場所を差し替える口は今これだけ）。
- **`locales/ja.json` / `en.json`**: `_meta.name` + 文言キー（`<領域>.<画面や部品>.<用途>`）。`ja.json` がキーの正で、ほかの全言語も全キー・同じ差し込み名を持つ（`tests/test_i18n.py` が `locales/` の全ファイルを検査）。言語を足す手順 = `rules_detail/add_language.md`（phase 102）。
- **App**: `__init__` で起動設定を読んだ直後・画面を作る前に `set_language(resolve_language(ui_language))`。読込失敗の警告はその後に出す。
  `set_ui_language(code)`（メニューから）= 保存済みと同じなら何もしない / `startup_io.write_startup({"ui_language": code})`・失敗したら `ui_vars.ui_language_var` を戻す /
  `choice_dialog.ask_choice` で選んだ言語の知らせ（「今すぐ再起動」/「あとで」）。`restart()` = `restart_requested` を立てて `on_close()`、窓が残った（キャンセル）なら下ろす。
- **メニュー**: `views/menu_bar.py` の設定メニューに「Language」のサブメニュー（`available_languages()` のラジオ・`ui_vars.ui_language_var` = 保存済みの言語）。
- **文言の表**: `child_kind_labels.KIND_LABELS`・`hook_button_texts`・`status_text.HOOK_STATE_LABELS`・`*_text.py`・`screen_grid/ops.OP_LABELS` 等は**文言キーを持ち、表示する時点で `tr`**（import 時に評価しない）。
- **内部コード**: 表示文字列を値にしていた箇所（`action_key_hold_fields.py`・`action_dialog.py` のボタン・`keymap_add_flow.py` の行の種類）は内部コードを持ち、表示だけ `tr` で写す。
- **出力シーケンスの一覧の行頭の印**: `domain/config.ACTION_LIST_TAGS`（`mouse_click` → `click`。他は内部名）・`domain/key_hold.py`（`press` / `release`）・`domain/mouse_scroll.py`（`scroll`）。言語ファイルに置かない。省略表示の要約（`controllers/action_list_rendering.py`）も同じ表を使う。
- **テストの言語固定**: `App(` を作る / 画面の文言を assert するテストモジュールは import 直後に `fix_language("ja")`。`test_*.py` で `App(` を含むものが `fix_language(` を含むことを `tests/test_i18n_test_language_fixed.py` が見張る。
  **`tests/smoke_app.py` は固定しない**（実際の起動経路で言語の決定を通す意図的な例外）。
- **日本語リテラルの静的検査**: `tests/test_no_japanese_ui_literals.py`（`keyseq/` の AST の文字列定数・f-string。docstring とログの呼び出し〔`logging` / `logger` / `log` / `_logger` 等・`LOG_NAMES`〕のメッセージを除く）。
  例外は `ALLOWLIST` に（ファイル, 関数, 内容, 理由）の組で書き、未使用の許可も失敗にする。
- **見え方**: ボタン幅は `font.measure` の実測で英語に追従する。文字数基準の最小幅（`pane_width_rules.py`）は言語に依らず同じ値。

---

## 注意

- UI更新は必ず UIスレッドで行う（after使用）
- フック処理はUIと分離される
