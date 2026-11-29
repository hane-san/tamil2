---
description: 版上げ・PR 作成・CI 確認・マージの点検
---
`CLAUDE.md` の「版と配線」をすべて点検してから PR を作ってください。

- [ ] 変えたランタイムファイルの版／`?v=` を上げた
- [ ] `sw.js` の `CACHE_NAME` と `APP_FILES`
- [ ] manifest を変えたなら参照先をすべて揃えた
- [ ] `package.json` の `version` と `npm install --package-lock-only`
- [ ] 新しいテストを `package.json` と `.github/workflows/validate.yml` に登録
- [ ] README・監査記録（`*_AUDIT.md`）を更新
- [ ] `npm test` が全部通る／UI を触ったなら 390px で確認

PR 本文は「変更ごとの番号節／変えていないもの／検査／ネイティブ確認待ち」。CI（`test`）がすべて成功し main と競合がなければ merge commit でマージし、main の CI も確かめる。PR の URL・マージ結果・CI の状態を報告する。
