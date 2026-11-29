---
description: 版上げと PR 作成の点検（マージはしない）
---
`CLAUDE.md` の「版と配線」をすべて点検してから PR を作ってください。

- [ ] 変えたランタイムファイルの版／`?v=` を上げた
- [ ] `sw.js` の `CACHE_NAME` と `APP_FILES`
- [ ] manifest を変えたなら参照先をすべて揃えた
- [ ] `package.json` の `version` と `npm install --package-lock-only`
- [ ] 新しいテストを `package.json` と `.github/workflows/validate.yml` に登録
- [ ] README・監査記録（`*_AUDIT.md`）を更新
- [ ] `npm test` が全部通る／UI を触ったなら 390px で確認

PR 本文は「変更ごとの番号節／変えていないもの／検査／ネイティブ確認待ち」。PR の URL と CI の状態を報告し、**マージは利用者の了承を待つ**。
