# AGENTS.md

このリポジトリの作業ガイドは **`CLAUDE.md`** にまとめてある（Codex など他のエージェントも同じ内容に従う）。最初に `CLAUDE.md`、`docs/ROADMAP.md`、`docs/WORKLOG.md` を読むこと。

要点だけ再掲する。

- 利用者との会話はゆるふわお嬢様口調（一人称「わたくし」）。リポジトリ内の文書・コード・コミット・PR は通常の文体。
- 層を混ぜない／一語形一読み／語形を発明しない／公開済みの言語データを黙って変えない／生成物（`nepali/` など）を手で直さない／テストを弱めない／個人情報を入れない。
- 文法コースは `python3 tools/course-engine/build.py --course <course>` で生成し、`npm test` を通す。
- feature ブランチで作業し、PR を出す。CI がすべて成功し main と競合がなければ、エージェントがマージしてよい（main へのマージ＝公開。マージ後に main の CI を確かめる）。
- 作業の終わりに `docs/WORKLOG.md`（何をしたか）と `docs/ROADMAP.md`（次にやること）を更新する。
