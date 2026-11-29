---
description: 文法コースの課に例文を足す（例：「nepali 第3課に10文」）
argument-hint: "<course> 第N課 <文数> [狙い]"
---
依頼：$ARGUMENTS

`.claude/skills/language-course/SKILL.md` と `docs/languages/` の該当プロファイルを読んでから進めてください。

1. その課の文法事項（`tools/<course>/content.py` の該当 `sec`）と、割り当てセット（`ORDER`）を確認する。
2. 既存の例文と語彙・読みを確認し、**既に使われている語形を優先**して新しい文を作る。前の課までに出ていない形は使わない。確信の低い形は【要確認】として一覧にする。
3. `items.json` に追記（`set`・`setTitle`・`target`・`roman`・`katakana`・`ja`・`gloss`）。20文で1セットが基本。新しいセットにする場合は `ORDER` にも足す。
4. `/build-course <course>` の手順で作り直し、検査する。
5. 足した文の一覧（番号・訳）と、確信度が一段低い形を報告する。PR を作り、CI がすべて成功したらマージする。
