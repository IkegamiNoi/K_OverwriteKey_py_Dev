# シェルと git の罠

> **読むとき**: 長い heredoc・sed・改行コード・`.gitignore` を扱うとき。自動読込の対象外。
> 追記は該当節へ 1 件 1〜2 行。解消したものは消す。

## シェル

- **【罠】Bash ツールで `python3` / `python` を呼ばない**（Windows ストア版スタブが stdin 待ちでハングし、同じコマンド内の後続も実行されない）。
  スクリプトを直接走らせるときは `PYTHONPATH=.` を付ける。
- **【罠】Bash ツールは Git Bash**。長い heredoc・`sed` の複数行追記（`a\`）は壊れやすい（**壊れたら Write / Edit ツールを使う**）。
  **sed の区切り文字が置換文字列に含まれると壊れる**（`/` を含むなら `|` を使う）。複数行のコミットメッセージは `git commit -F -`。
  **heredoc で書いた行は LF になる**（CRLF のファイルへ差し込んだら `sed -i 's/\r$//; s/$/\r/'` で揃える）。
- **素の `python` を Bash で呼ばない**（必ず `..\..\..\.venv\Scripts\python.exe`）。Bash の heredoc の前に `cat > file` を単独で書かない（stdin 待ちでハングする）。

## git / worktree

- **【罠】worktree と main は別コピー**。main 側の絶対パスを編集すると commit から漏れる。
- **`.gitignore` は追跡ファイルだけを根拠にしない**。確認は `git check-ignore -v`。
