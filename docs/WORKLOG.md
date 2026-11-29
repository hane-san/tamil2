# WORKLOG

新しい記録を上に足す（`/wrap-up`）。1回の作業につき3〜6行。

## 記録

### 2026-11-29 エンジンの汎用化（PR #38、マージ待ち）
- 共通エンジンからネパール語前提の箇所を外した：句読点の表（`defaults.json`＋`course.json` の `punct`）、`scriptRegex` による語の判定（強勢記号などの結合記号を語に含める）、課の数をデータから、原稿固有の置き換えを原稿へ、任意の `dir`（rtl）。
- 廃止済みの連続再生・速さの JS/CSS を削除。その `.pl` の CSS が第14課の解説の枠に当たり、白文字で読みにくかったのが直った（390px で前後を撮影して確認）。
- `tools/nepali/lex.json` が古かった（411→587語。生成物は不変）。`make_lex.py --check` を検査に追加。検査用の架空コース `tests/fixtures/course-cyrl/` を追加し、旧エンジンでは落ちることを確認。
- 検査：`npm test` 全通過、`check:layers` ERROR 0。`nepali/cards.json` はバイト単位で同一。
- ロシア語の決めごとを採用（ROADMAP に記載）。ロシア語のデータはまだ作っていない。
- 未確認：iPhone の実機、1280px での目視。

### 2026-11-29 共通エンジン化と Claude Code の作業環境
- ネパール語の生成スクリプトを、言語に依存しないエンジン `tools/course-engine/` と原稿 `tools/nepali/`（`course.json`・`content.py`・`items.json`・`lex.json`・`theme.css`）に分けた。出力のカードデータは前版と同一。
- 全コースを自動で検査する `tests/courses-v51.cjs` を追加（生成物＝原稿の出力、層、一語形一読み、配線、起動と読み上げ）。
- `.claude/`（スキル language-course、コマンド /check /build-course /add-sentences /new-language /release /wrap-up、生成物の直接編集を止めるフック、セッション開始時のメモ、権限）と `AGENTS.md`、`docs/languages/`（言語一覧・層と検査・ネパール語プロファイル）、`tools/lang-check/` を追加。
- 未確認：ネパール語の例文のネイティブ確認。iPhone ではネパール語の声がなく、ヒンディー語の声の代用で読み上げる。

### 2026-11-29 ネパール語を例文先頭に（PR #36）
- 並べる表示を例文カード上・解説下に、解説の文字は最小が既定。ヒンディー語の声の代用（設定で切替）、国旗の配色、生成スクリプトの同梱。

### 2026-11-29 言語の選択画面とネパール語コース（PR #35）
- 入口を言語の選択画面にし、ネパール語「文法と例文600」（15課）を追加。manifest v50 で起動先を選択画面に。
