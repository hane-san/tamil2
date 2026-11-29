# WORKLOG

新しい記録を上に足す（`/wrap-up`）。1回の作業につき3〜6行。

## 記録

### 2026-11-29 共通エンジン化と Claude Code の作業環境
- ネパール語の生成スクリプトを、言語に依存しないエンジン `tools/course-engine/` と原稿 `tools/nepali/`（`course.json`・`content.py`・`items.json`・`lex.json`・`theme.css`）に分けた。出力のカードデータは前版と同一。
- 全コースを自動で検査する `tests/courses-v51.cjs` を追加（生成物＝原稿の出力、層、一語形一読み、配線、起動と読み上げ）。
- `.claude/`（スキル language-course、コマンド /check /build-course /add-sentences /new-language /release /wrap-up、生成物の直接編集を止めるフック、セッション開始時のメモ、権限）と `AGENTS.md`、`docs/languages/`（言語一覧・層と検査・ネパール語プロファイル）、`tools/lang-check/` を追加。
- 未確認：ネパール語の例文のネイティブ確認。iPhone ではネパール語の声がなく、ヒンディー語の声の代用で読み上げる。

### 2026-11-29 ネパール語を例文先頭に（PR #36）
- 並べる表示を例文カード上・解説下に、解説の文字は最小が既定。ヒンディー語の声の代用（設定で切替）、国旗の配色、生成スクリプトの同梱。

### 2026-11-29 言語の選択画面とネパール語コース（PR #35）
- 入口を言語の選択画面にし、ネパール語「文法と例文600」（15課）を追加。manifest v50 で起動先を選択画面に。
