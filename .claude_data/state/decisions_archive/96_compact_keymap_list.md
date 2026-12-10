# decisions_archive: phase 96 簡易表示のキーマップ一覧の欄

直接改訂モード（正本 `features.md` §4.6「簡易表示の上部の開閉」「簡易表示のキーマップ一覧」「簡易表示のウィンドウ」・`data_schema.md` §5.4 の `compact_header_view.keymap` と `compact_keymap_view`）・presentation 限定・起票元 = [idea_89](../../../instructions/backlog/idea_89_compact_view_keymap_pane.md)。

要点: 簡易表示の「表示」の下・トリガー一覧の上にキーマップの一覧の欄（`CompactKeymapFrame`）を置き、他の欄と同じく開閉（既定は閉・`compact_header_view.keymap`・無い / 不正なら閉）。一覧は詳細表示と同じ行で、選ぶ = 有効化（範囲選択・ドラッグ・コピー / 貼り付け・ダブルクリック・Delete は止める）。高さは欄の下端のつまみのドラッグで変え、伸び縮みするのはトリガー一覧の欄（既定 4 行・最小 2 行・`CompactKeymapLayout`）。離したときに高さが変わっていれば `compact_keymap_view` に保存。最小の窓の高さは開いた欄を見出し + 2 行で数える。

## 判断の経緯

- 確定事項は phase.md「確定」が正（中身 = 一覧 / 置き場 = 表示の下 / 既定は閉 / `compact_header_view.keymap` / 選ぶ = 有効化 / 高さはドラッグで `compact_keymap_view` / 既定 4 行）。メインが決めた細部 = 一覧の最小 2 行・収まらないときはトリガー一覧の欄の最小を先に確保。
- 範囲が広がった（高さのドラッグ）ため 3 タスクに分けた（task_02 = 境界と高さ）。
- task_01: `codex-delegating-implementer`・サブエージェント（Luna high）でテストを分担と自己申告。reviewer 採用（参考 1 点 = テスト名の改名を反映）。
  `tests_ui/test_compact_sequence_view.py:488` の窓の高さを 860 → 900（閉じたキーマップの見出し 1 行分。単独では通り、モジュール内で落ちていた）。
  全体の `tests` 39 件・`tests_ui` 2 件（`test_save_nearby_relocation_rows`）の失敗は変更前の HEAD でも同じ = 既存（パス区切り）・本フェーズの範囲外。
- task_02: `codex-delegating-implementer`・サブエージェント（Luna high）で新規テスト 2 ファイルを分担と自己申告。reviewer 採用。メインが `tests_ui/test_compact_keymap_height.py` に `fix_language("ja")` を追加（言語固定の規約テスト）。
  受容した参考指摘: `toggle`・フォント変更での `apply()` の 2 回呼び（害なし）/ ドラッグ中に詳細表示へ切り替えると `_press_y` が残りうる（release で戻るため通常操作では起きない）。
- 統合レビュー（deep-reviewer = 修正要・codex-reviewer = P2×4）→ ユーザー判断「A〜D を直してよい」で task_02b を追加。A = 最小の高さを一覧の高さに依らず 2 行で測る（`extra_height` を負も含めた reqheight − 2 行・測る前の当て直しを削除）/ B = どの欄の開閉でも一覧を当て直す / C = 一覧の `<B1-Leave>` を止める / D = 離した後に有効な行を activate。
  保留: 開閉コントローラが欄の名前を知る点・`_press_y` が残りうる点・`activate_keymap_by_id` の早期 return で帯が戻らない点・境界のつまみが枠の内側の見た目（実機目視で確認）。正本の書き込み条件の言い方の揃えは task_03。
- task_02b: `codex-implementer`（本体）→ テストは同じスレッドの再開で追加。メインがテスト 2 点を修正（フォント +8 のテストの後片付け漏れが後続へ漏れていた / B のテストが閉じる操作になっていた）。reviewer 採用（参考: C のテストが弱い・受容）。
- task_03 の実機目視（2026-12-10）: 示した 5 点に問題なし。ユーザー要望「つまみの見た目をトリガー一覧の動かせる箇所のように」→ つまみを `tk.Frame`（4px・`#E8E8E8`・平ら）にしてトリガー一覧の PanedWindow のつまみと揃えた（メイン直接・数行）。reviewer 採用（参考: `#E8E8E8` が 2 箇所にリテラル・定数化は今は不要）。

### 【refactor_check】
- **不要**（測定 = verifier・判定 = メイン。対象 11 ファイル〔keyseq〕。M1 app.py 1072 行〔+9〕・keymap_panel_controller.py 747 行〔+50〕で +100 行に当たらない / M2 80 行超の関数なし〔最長は `CompactKeymapFrame.__init__` 約 40 行〕/ M3 欄の生成・`register_section` の 3 箇所は欄ごとの宣言で同型のコピーではない・操作を止める bind は 2 箇所目 / M4 列挙の箇所は増えていない〔`parse_compact_header_view` のキーが 2 → 3〕/ M5 なし / M6 `#E8E8E8` は共通の定数が無く非該当・直値 3 箇所を [deferred_tasks](../../../instructions/backlog/deferred_tasks.md)「定数・直値の重複」へ 1 行）。

## 残件

- 実機目視: **Windows で OK**（ユーザー 2026-12-10・開閉・選んで有効化・境界のドラッグ・再起動後の開閉と高さ・つまみの見た目〔トリガー一覧の境界と同じ見た目へ直した後〕）。macOS は未確認。
- 保留した 4 点（上記）。Windows の tests 全体の既存の失敗（tests 39 件・tests_ui 2 件・パス区切り）は phase 96 と無関係。
