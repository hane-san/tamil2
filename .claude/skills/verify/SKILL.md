---
name: verify
description: 教材の変更を、スマートフォン幅の本物のブラウザで動かして確かめる手順。文法コース・歌・選択画面・共通エンジンを変えたあと、コミットの前、「動作確認して」「スマホで見て」「スクショ見せて」と言われたときに使う。
---

# 動かして確かめる

`npm test` は jsdom で動くので、見た目・はみ出し・実際のタップは見ていない。変えた所を、幅390pxの本物のブラウザで利用者と同じように触るところまで行う。

## 1. 検査を通す

| 変えたもの | 検査 |
|---|---|
| 例文・解説・コースの設定 | 該当の `npm run build:<course>` → `npm run test:courses` → `npm run check:layers`（ERROR 0） |
| 共通エンジン `tools/course-engine/` | 全コースを作り直す → `npm test`（約1分） |
| 歌 `songs/` | `npm run test:songs` |
| 選択画面・転送・`sw.js` | `npm run test:launcher` |

## 2. 開いて見る

```bash
node .claude/skills/verify/look.cjs 'tamil/#l3' /tmp/shot.png
```

エラー・読み込めないファイル・横のはみ出しを報告し、どれかあれば失敗で終わる。撮った画像は必ず目で見る。場所の例：`''`（選択画面）、`nepali/#l3`、`tamil/#review`、`tamil/#find`、`songs/rules.html`。共通エンジンを変えたら、全コースを一つずつ開く。

## 3. 触る

使い捨てのスクリプトを `/tmp` に置く。声はヘッドレスでは鳴らないので、代役が「どの言語の声で・何を読んだか」を記録する。

```js
const { open } = require('<リポジトリ>/.claude/skills/verify/look.cjs');
(async () => {
  const app = await open('tamil/#l3', { width: 390 });       // height・dark・voices も渡せる
  await app.page.locator('#l3 .cd2').first().tap();          // 例文カード
  await app.page.waitForTimeout(400);
  console.log(await app.spoken());                           // [{ lang: 'ta-IN', text: '…' }] 現地文字だけのはず
  await app.page.locator('#l3 .done').tap();                 // 終えた印
  await app.page.reload(); await app.page.waitForTimeout(600);
  console.log(await app.page.locator('#l3 .done').innerText(), app.errors, await app.overflow());
  await app.close();
})();
```

## 4. 壊しにいく

変えた所について、うまくいく使い方のほかに、困る使い方を二つ三つ試す。

- 幅320、横向き（`width: 844, height: 390`）、暗い画面
- その言語の声がない端末（`voices: ['ja-JP']`、`voices: []`）：違う言語の声で読んでいないか
- 続けて何枚もタップする、読んでいる途中で課を移る
- 前の版の学習記録（localStorage）を入れてから開く：完了の印と復習の記録が残るか

## 5. 報告

実行したことと見えた結果を書く。落ちたら、直す前にエラーをそのまま示し、検査を緩めない。本物の声の自然さ、iPhone 実機、ネイティブの判断、オフラインでの更新（この道具は Service Worker を切っている）は確かめられないので、確かめていないと書く。
