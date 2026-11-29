# task_01_measure_menubar_on_mac

## 目的

暫定 66 §4 の M1〜M7 を Mac 実機（Tk 9.1 Aqua）で確かめ、§3.2・§3.3 の設計の前提が成り立つかを判定する。
**成果物のコードは残さない**（一時の probe は終わりに消す・コミットしない）。`keyseq/` は変更しない。
**M1・M2・M5・M7 のどれかが成り立たなければ止めてユーザーに相談する**（phase.md「確定」）。

## 対象範囲（一時の probe と記録のみ）

### 一時の probe（`instructions/phase/87_mac_dialog_menubar/tmp_probe/menubar_probe.py`・コミットしない）

- App を使わない単独の Tk の script。App と同じ形（ルートに `menu=`・下位のメニュー・チェック / ラジオ・作り直し）を小さく再現する。
- `--auto`: 人の操作なしで確かめられる点を JSON で出して終わる。
  - Toplevel（ローカル grab・グローバル grab・`overrideredirect`）に同じ Menu を付けたときの `cget("menu")`・複製の有無と名前（M1 の前提）
  - 元の Menu の `entryconfigure(state=disabled)` が複製の `entrycget("state")` に伝わるか・戻せるか（M7 の前提）
  - Menu を作り直して `after(0)` で付け直したとき、古い複製が消え新しい複製に状態が当たるか（M5 の前提）
- 引数なし（目視用）: ダイアログ（ローカル grab）・グローバル grab の窓・非モーダルの窓を開き、ユーザーがメニューバーの項目を押すと stderr に `[idea77]` の行を出す（M1〜M4・M6・M7 の目視）。

### 記録（`.claude_data/state/decisions.md` に phase 87 の節を作る）

- M1〜M7 の結果（自動 / 目視の別）と、§3.2・§3.3 をそのまま進めてよいか（または止める理由）を 3〜8 行で残す。

### 設計メモ / 制約

- probe はメインセッションが書いて消す（調査用で成果物ではないため。実装の委任の対象外）。完了時に `git diff -- keyseq/` が空・`tmp_probe/` が無いこと。
- 起動は `../../../.venv/bin/python instructions/phase/87_mac_dialog_menubar/tmp_probe/menubar_probe.py [--auto]`。
- 目視（M1・M2・M4・M6 と M7 の見た目）はユーザー。M2 のグリッド編集の条件（パネルから上端へ動かす）は App 本体で行う（`main.py` → キーマップの編集 → グリッドの編集）。

## 読むファイル

- `instructions/history/66_mac_dialog_menubar.md` §3.2・§3.3・§4
- `keyseq/presentation/views/menu_bar.py:7-95`（App のメニューの形）
- `keyseq/presentation/modal/modal.py:220-235`（グローバル grab の取り方 `_regrab`）

## 含まない

- 付ける仕組みの実装・テスト（task_02）/ 項目の状態の実装・テスト（task_03）
- 統合確認・Windows の目視（task_04）/ 記録の decisions_archive への集約（task_05）

## 確認

- `--auto` の JSON で次に答えられる: ①複製が窓ごとに作られるか ②無効化が複製に伝わり戻せるか ③作り直し + 付け直しで新しい複製に状態が当たるか ④`overrideredirect` の窓に付けても例外が出ないか。
- ユーザーの目視で: M1（ダイアログ・グローバル grab の窓・非モーダルの窓が前のときメニューバーが App のもの）/ M2（grab の間に「終了」「ガイド」が呼ばれる・グリッド編集のパネルから上端へ動かして「終了」）/ M4（Cmd+N 等・入力欄の Cmd+C/V）/ M7（無効の表示と押せないこと）。
- 終わりに `tmp_probe/` を消し、`git diff -- keyseq/` が空。

## 完了条件

- 上記確認を満たし、decisions.md の記録を **reviewer 採用**（記録が実測と合い、止める条件の判定が正しいか）。
- 実機目視は本タスクで実施（ユーザー・macOS）。
