# task_01_disk_reference_chain

## 目的

保存後の参照の鎖を辿り、書き込みで中身が変わらないファイルに記録されている参照（D）を求める関数を作る。
根拠は [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.1・§3.6・§3.7 前半。
**application 限定・新規モジュールと新規テストのみ**。照合への組み込み（task_03）・離れたパスの記録 V（task_02）はしない。presentation・domain・JSON スキーマ・文言キーは変えない。

## 対象範囲（application 限定・新規のみ）

### 新規 `keyseq/application/config_service/disk_reference_chain.py`

- 置き場の決定（暫定 72 §3.7）: `reference_scan.py` とは共有しない。`reference_scan` は未使用ファイルの整理用で、プリセット・外部レイアウトの参照も含めたパスの集合だけを返すため、種類・記録元・payload の置き換えを足すと整理の挙動に触れる。
  なお解決規則は同じ（`service.resolve_config_path` は `_resolve_config_relative_path` を呼ぶだけ・`__init__.py:828-830`）。
- データ型（`@dataclass(frozen=True)`）:
  - `DiskReference`: `path: str`（参照先 X を `service.resolve_config_path` で解決したパス）/ `kind: str`（`keyseq/application/save_plan.py` の `CHILD_KEYMAP`・`CHILD_TRIGGER_SET`・`CHILD_SEQUENCE`）/ `parent_path: str`（その参照を記録しているファイル F の解決済みパス）
  - `WrittenFile`: `path: str`（実際に書く先 Q の解決済みパス）/ `kind: str`（上の 3 種、または構成セット本体を表す定数 `KIND_KEYMAP_SET = "keymap_set"`）/ `payload: dict[str, Any]`
  - `DiskReferenceChain`: `references: tuple[DiskReference, ...]`（D）/ `read_files: frozenset[str]`（鎖で中身を読めたファイル〔ディスクまたは payload〕の `service.canonical_path` の集合。task_02 の掃除が使う）/ `root_read: bool`（根の中身を得られたか）
- 関数 `reads_written_payload(path: str, written_path: str) -> bool`（暫定 72 §3.1 の判定）:
  - Q の項目 = `os.path.join(os.path.realpath(os.path.dirname(written_path)), os.path.basename(written_path))`。
  - P をフォルダ側から解決する: `cur = join(realpath(dirname(path)), basename(path))`。`cur` が Q の項目と一致すれば True。一致せず `cur` がシンボリックリンクなら、リンクの中身（`os.readlink`。相対なら `cur` のフォルダから）を同じ形で解決して繰り返す。リンクでなければ False。
  - 比較は `os.path.normcase(os.path.normpath(...))`。リンクの循環に備え、繰り返しは 40 回で打ち切って False。
- 関数 `collect_disk_references(service, *, root_path: str, root_payload: dict[str, Any] | None, written: Sequence[WrittenFile], config_root: str) -> DiskReferenceChain`:
  - 根: `root_payload` が渡されたら根の中身はそれ（構成セットの保存）。渡されなければ `root_path` をディスクから読む（個別保存）。`root_path` が空・ファイルが無い・辞書でないなら、D は空・`root_read=False` で返す。
  - 各ファイル P（根を含む）の中身: `written` の中に `reads_written_payload(P, Q.path)` が真のものがあればその payload（**記録されている参照は D に入れない**が、その先は辿る）。無ければディスクの内容（`service._load_optional_json`）で、記録されている参照を D に入れる。
    根は `root_payload` があれば書くファイル扱い（参照を D に入れない）。
  - 辿る参照（`split_loading` と同じ・暫定 72 §3.1）:
    - 構成セット → キーマップ: `keymaps[]` の各要素の `path`（要素が文字列ならその文字列）・`active_keymap_path`。種類 `CHILD_KEYMAP`。
    - 構成セット → 旧形式の `trigger_set_path`: 種類 `CHILD_TRIGGER_SET`（移行の状態は見ない）。
    - キーマップ → `trigger_set_path`: 種類 `CHILD_TRIGGER_SET`。
    - トリガーセット → `triggers[]` の各要素の `sequence_path`: 種類 `CHILD_SEQUENCE`。
    - 値は `keyseq.domain.config.coerce_label` で文字列にし、空なら飛ばす。解決は `service.resolve_config_path(value, config_root)`。
  - 辿るときの扱い（暫定 72 §3.6）:
    - ファイルが無い・読めない・辞書でない: その参照は D に残し（記録元が書かないファイルの場合）、その先は辿らない。例外にしない。
    - 既読は `(service.canonical_path(P), 種類)` で持ち、同じ組は 1 回だけ読む。深さは構成セット → キーマップ → トリガーセット → 出力シーケンスで止まる（出力シーケンスのファイルは読まない）。
    - 書くファイルを、書く種類と違う種類として辿った場合（`WrittenFile.kind` と辿る種類が違う）は、その先を辿らない。
    - 構成セットの子ではない参照（`hotkey_presets_path`・`external_keyboard_layouts`）は辿らない。
  - `references` の順は辿った順（根 → 深さ優先でも幅優先でもよいが、同じ入力で同じ順）。同じ `(path, kind, parent_path)` は 1 つにまとめる。
- 関数は 30 行程度に分ける（`implementation.md` の目安）。モジュールは 300 行以内。

### 新規テスト `tests/test_disk_reference_chain.py`

一時フォルダに JSON を置き、`ConfigService`（既存テストの作り方に合わせる）で `collect_disk_references` を呼んで確かめる。

1. 基本: 構成セット → キーマップ 2 つ → トリガーセット → 出力シーケンスの鎖で、書くファイルが無いとき、D に 3 種の参照が `(X, 種類, F)` で入る。`keymaps[]` の文字列の要素・`active_keymap_path`・旧形式の `trigger_set_path` も入る。
2. 書くファイルの置き換え: キーマップ A のファイルを `written` に入れると、A のファイルが記録する参照は D に入らず、A の payload が指すトリガーセットのファイル（書かない）の参照は D に入る。
3. 根の payload（受け入れ条件 8）: `root_payload` を渡し、`root_path` のファイルがまだ無くても payload から辿る。payload が指す、書かないキーマップのファイルの参照は D に入る。前に開いていた別の構成セットのファイルは辿らない。
4. 根なし（条件 16 の前提）: `root_path` が空・ファイルが無い → D は空・`root_read=False`。
5. 途中のファイルが無い・壊れている（条件 19）: キーマップのファイルが無い / JSON が壊れている / 辞書でない → 例外にならず、そのキーマップへの参照は D に残り、その先のトリガーセットは D に入らない。`read_files` に入らない。
6. 同じファイルを種類をまたいで辿る: 同じファイルがキーマップとしてもトリガーセットとしても参照されると、両方の種類で読まれる。同じ `(ファイル, 種類)` は 1 回だけ読む（読込の回数を数えるか、循環する参照で止まることで確かめる）。
7. 書く種類と違う種類で辿る: キーマップとして書くファイルをトリガーセットとして辿ると、その先を辿らない。
8. `reads_written_payload`（条件 24 の判定部分）: Q そのもの / Q の項目へのリンク P（P → Q）/ Q がリンク（Q → T）で P = T のとき False / P がフォルダのリンク越しで Q の項目に着く / リンクの循環で False。シンボリックリンクを作れない環境では `skipTest`。
9. `hotkey_presets_path`・`external_keyboard_layouts` は D に入らない。

### 設計メモ / 制約

- 照合・保存の既存関数（`save_plan_execution.py`・`child_file_io.py`・`reference_scan.py`）は変えない。
- D の `path`・`parent_path` は解決済みのパス（比較用表記ではない）。比較は呼ぶ側（task_03）が行う。
- ファイルの読込は `service._load_optional_json` だけを使う（新しい依存・新しい読込関数を足さない）。
- 既存テストの途中に新しいテストを差し込まない（新規ファイルにまとめる）。編集は apply_patch で行い、Python で既存ファイルを書き換えない。

## 読むファイル

- [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.1・§3.6・§3.7
- `keyseq/application/config_service/split_loading.py:171-200`・`:300-330`・`:422-445`・`:489-537`（読込が辿る参照と値の取り方）
- `keyseq/application/config_service/reference_scan.py:84-200`（ディスクから鎖を辿る手本。共有はしない）
- `keyseq/application/config_service/__init__.py:828-870`・`:928-940`（`resolve_config_path`・`canonical_path`・`_load_optional_json`）
- `keyseq/application/save_plan.py`（`CHILD_*` の定数のみ）
- `keyseq/infrastructure/json_repository.py:13-20`（`os.replace`）
- 手本のテスト: `tests/test_reference_scan.py`（一時フォルダで構成セットを作る部分）

## 含まない

- 離れたパスの記録 V・足す / 消す処理・呼び出し箇所（task_02）
- 照合への組み込み・4 つの保存への適用・1 段の補いの削除・理由キー（task_03）
- 統合テスト・統合レビュー（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）
- presentation の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_disk_reference_chain -v` が全 pass（シンボリックリンクの skip は件数を報告）
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass（新規以外の件数は変わらない）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（application の新規関数のみ。task_04 でまとめて行う）。
