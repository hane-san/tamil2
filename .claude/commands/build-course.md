---
description: 文法コースを原稿から作り直して検査する（引数：コース名。省略時 nepali）
argument-hint: "[course]"
---
コース `${ARGUMENTS:-nepali}` を作り直してください。

1. 例文を触った場合は `python3 tools/course-engine/make_lex.py --course <course>` で lex.json を更新（一語形一読みの違反が出たら止めて報告）。
2. `python3 tools/course-engine/build.py --course <course>`。`MISSING` が出たら `tools/<course>/content.py` の `MAN` に足して作り直す。
3. 例文データが変わったなら、`course.json` の `dataVersion`、`sw.js` の `cards.json?v=` と `CACHE_NAME` を同じ日付-連番に上げる。
4. `npm run test:courses` と `python3 tools/lang-check/layers_check.py tools/<course>/items.json --lang <code>`。
5. 変わったファイルと検査結果を報告。
