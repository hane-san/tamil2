# tamil2 — 作業ガイド（Claude Code／Codex 向け）

スマートフォン向けの静的な語学教材（GitHub Pages）。入口 `index.html` は言語の選択画面で、タミル語（`songs/`・`textbook.html`）とネパール語（`nepali/`）に分かれる。

## まず読むもの

- `README.md`：現在の版・範囲・監査状態
- `APPROVED_RULES.md`・`REGISTER_AND_KANA_RULES.md`：タミル語の承認済み規則（言語判断はここが正）
- `*_AUDIT.md`：変更ごとの判断の記録。最新は `NEPALI_LAUNCHER_AUDIT.md`

## 変えてはいけないこと

1. **層を混ぜない**：現地文字／TTS（現地文字だけを渡す）／ローマ字／カナ／訳を別の層として扱う。
2. **一語形一読み**：同じ綴りには、どの課でも同じローマ字・同じカナ。検査で固定している。
3. **語形を発明しない**：新しい例文は検証済みの語形と、課が教える規則の組み合わせだけ。根拠は監査記録に書く。
4. **公開済みの言語データを黙って変えない**：現地文字・訳・問題・正答・進捗キー（localStorage のキー）は、明示の指示と監査記録なしに変えない。
5. **生成物を手で直さない**：`nepali/` は `tools/nepali/` から生成する（下記）。
6. **テストを弱めない**：落ちたら原因を直す。仕様が変わったときだけ、変更理由を監査記録に書いてテストを更新する。
7. **公開リポジトリに個人情報を入れない**（呼び名、メール、Notion のIDなど）。

## 版と配線（どれか漏れるとオフラインで古い版が出る）

- ランタイムファイルを変えたら、版付きの新しい名前にするか、`?v=日付-連番` を上げる。
- `sw.js` の `CACHE_NAME` を必ず変え、`APP_FILES` を更新する。
- manifest を変えたら新しい版のファイルを作り、`index.html`・`songs/index.html`・`textbook.html`・`nepali`（`tools/nepali/assemble.py`）の参照を揃える。
- `package.json` の `version` を上げ、`npm install --package-lock-only` で lock を同期する。
- 新しいテストは `package.json` の `test` と `.github/workflows/validate.yml` の両方に登録する。

## ネパール語コース（`nepali/`）

- 原稿：`tools/nepali/items.json`（600文。`set`・`setTitle`・`target`・`roman`・`katakana`・`ja`・`gloss`）、`tools/nepali/build.py`（全15課の解説本文と、ローマ字の補助表 `MAN`）、`assemble.py`（課の割り当て `ORDER` とページの組み立て）、`app.js`、`style.css`＋`style3.css`。
- 生成：`python3 tools/nepali/build.py` → `nepali/index.html` と `nepali/cards.json`。テストが「生成物＝原稿の出力」を確かめる。
- データを変えたら `app.js` の `DATA_VERSION` と `sw.js` の `cards.json?v=` を同じ値に上げる。
- 解説中のデーヴァナーガリーには自動でローマ字が付く。未登録の語があると `MISSING` が出るので、`MAN` に足す。
- カナはカトマンズ口語基準のカナ転写規格どおり（ー はアーだけ、श ष स はサ行、च छ はチャ行）。
- 画面の約束（利用者の希望で確定）：例文カードが上・解説が下（並べる表示）、解説の文字は最小が既定、例文側に連続再生や速さのボタンは置かない、課のタブは画面に固定しない。
- 読み上げ：ネパール語の声を優先。ない端末では、目次の設定（既定オン）でヒンディー語の声を「代用」と明示して使う。設定オフなら他言語の声で読まない。

## 検査

```bash
npm ci
npm test            # 全スイート
npm run test:launcher   # 入口とネパール語だけ
```

UI を触ったら 390px 幅の Chromium で、対象画面・カードのタップ再生・リロード後の保存を確かめる（コンソールエラー0・横スクロール0）。

## ブランチと公開

- 作業は feature ブランチで。main に直接 push しない。
- **main へのマージ＝公開**。マージは利用者の明示の了承を得てから。
- PR 本文は「変更ごとの番号節／変えていないもの／検査／ネイティブ確認待ち」の型（例：PR #35）。
