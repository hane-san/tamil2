---
description: 文法コースの課に例文を足す（例：「nepali 第3課に10文」）
argument-hint: "<course> 第N課 <文数> [狙い]"
---
依頼：$ARGUMENTS

`.claude/skills/language-course/SKILL.md` と `docs/languages/` の該当プロファイルを読んでから進めてください。

1. その課の文法事項（`tools/<course>/content.py` の該当 `sec`）と、割り当てセット（`ORDER`）を確認する。
2. 既存の例文と語彙・読みを確認し、**既に使われている語形を優先**して新しい文を作る。前の課までに出ていない形は使わない。確信の低い形は【要確認】として一覧にする。
3. 原稿に追記する。どのコースも `items.json` は `tools/<course>/make_items.py` が作る生成物なので、手で直さない。足す場所と書き方は、その `make_items.py` の先頭の説明に従う（タミル語は `additions.tsv` と、新しい語形なら根拠を付けて `add_words.tsv`。ロシア語・インドネシア語は `sentences.txt`。タミル語×テルグ語は `pairs.txt`）。**ネパール語には、足す場所がまだない**（公開版の600文を `source.json` に固めてある）。最初に足すときに、タミル語の `additions.tsv`・`add_words.tsv` と同じ仕組みを `tools/nepali/make_items.py` に作り、「600文」で数えている所（`make_items.py`、`tests/nepali-rebuild.cjs`、`tests/launcher-v50.cjs`）を「公開済みの600文は変わらない＋追加分」に直す。テストを緩めるのではなく、元の600文の全層の固定は残し、理由を `NEPALI_COURSE_AUDIT.md` に書く。20文で1セットが基本。新しいセットにする場合は `ORDER` にも足す。
4. `python3 tools/<course>/make_items.py` のあと、`/build-course <course>` の手順で作り直し、検査する。
5. `/course-review` の「中身の確認」を、足した文に通す。
6. 足した文の一覧（番号・訳）と、確信度が一段低い形を報告する。PR を作り、CI がすべて成功したらマージする。
