# 歌と文法で学ぶタミル語（＋ネパール語・ロシア語・インドネシア語）

公開入口は**言語の選択画面**（`index.html`）です。「タミル語」「ネパール語」「ロシア語」「インドネシア語」をワンタップで選んで始めます。前回選んだ入口には印が付き、「続きから」で再開できます。

- **タミル語**：入口は一つで、そこから二つに分かれます。
  - **歌から学ぶ**（`songs/`）：全10曲。一行ずつ意味と形を確かめ、「形から聴く」（`songs/rules.html`）で語の右端の形の規則を歌詞と聞き分けドリルで確かめます（[SONG_RULES_AUDIT.md](SONG_RULES_AUDIT.md)）。Spotify の埋め込み、YouTube と行を合わせた頭出し・一行くり返し、訳の自己テスト、続きと学習メモの保存に対応。使い方は [songs/README.md](songs/README.md)。
  - **文法から学ぶ**（`tamil/`）：全19課・例文427。他の言語と同じ「解説＋例文カード」。旧文法教科書（本課20課・補講A〜H・実践パック）の監査済み例文を課の順に並べ直し、解説を書き直しました。状態は**機械検査済み・ネイティブ確認待ち**。詳細は [TAMIL_COURSE_AUDIT.md](TAMIL_COURSE_AUDIT.md)。
- **ネパール語**：文法と例文600（`nepali/`）。全15課。各課で解説と例文カードを同じ画面に並べ、例文はタップでネパール語だけを読み上げます（端末にネパール語の音声がない場合は読み上げず、その旨を表示します）。状態は**機械検査済み・ネイティブ音声／文体監査待ち**です。詳細は [NEPALI_LAUNCHER_AUDIT.md](NEPALI_LAUNCHER_AUDIT.md)。
- **ロシア語**：文法と例文740（`russian/`）。全18課、ロシア語能力検定4級〜3級の文法。詳細は [RUSSIAN_COURSE_AUDIT.md](RUSSIAN_COURSE_AUDIT.md)。
- **インドネシア語**：文法と例文740（`indonesian/`）。全16課、インドネシア語技能検定D級〜C級の文法。全文にマレー語の対応文を並べ、マレー語の行をタップするとマレー語の声で読みます。状態は**機械検査済み・ネイティブ確認待ち**です。詳細は [INDONESIAN_COURSE_AUDIT.md](INDONESIAN_COURSE_AUDIT.md)。

## 現在の状態

- `v5.16.1-preview`：インドネシア語コースのマレー語の行は、マレー語の声だけで読む（インドネシア語の声で代わりに読む設定を既定オフに。声がない端末には声の足し方を表示）。
- `v5.16.0-preview`：タミル語の入口を「歌から学ぶ」「文法から学ぶ」に分け、文法教科書を共通エンジンの全19課に作り直した（`TAMIL_COURSE_AUDIT.md`）。旧 `textbook.html` は新しい課への転送ページ。歌の「この形の詳しい説明」は文法の課へリンクする。
- それ以前：v5.15 YouTube と行を合わせて聴く（`SONG_STUDY_UI_AUDIT.md`）、v5.14「形から聴く」（`SONG_RULES_AUDIT.md`）、ロシア語・インドネシア語コース。
- 文法コースはすべて共通エンジン `tools/course-engine/` と言語ごとの原稿 `tools/<course>/` から生成する（`npm run build:tamil` など）。作業の決まりは `CLAUDE.md`、次にやることは `docs/ROADMAP.md`。

## タミル語「文法から学ぶ」

| 課 | 内容 | 旧教科書の単元 |
|---|---|---|
| 0 | 全体像（右端を読む） | PART 0 |
| 1〜6 | 名詞の形／代名詞／所有・共同・道具／場所・方向・起点／後置詞／です・ある・持つ・好き | 第1〜6課 |
| 7 | 動詞の設計図 | 第7・8課 |
| 8 | 否定 | 第9課 |
| 9 | 不定詞と副動詞 | 第10・11課 |
| 10 | 補助動詞と気持ち | 第12・13課 |
| 11 | 全人称 | 第14課＋補講A |
| 12 | 命令・依頼・誘い・疑問 | 第15課＋補講B |
| 13 | 名詞句・数・比較 | 第16課＋補講C・D |
| 14 | 連体修飾と名詞化 | 第17・18課 |
| 15 | も・だけ・こそ、経験と変化 | 補講E・F |
| 16 | 引用 | 第19課 |
| 17 | 条件・理由・目的・時 | 第20課 |
| 18 | 使役・自他・自分のため | 補講G・H |

- 例文は `tools/tamil/source.json`（v5.15 の教科書データを凍結したもの）から `tools/tamil/make_items.py` が作ります。語形・読み・訳を新しく作らず、課への割り当て・分解訳・層の検査・重複の除去だけを行います。
- カードは ①タミル文字 ②発音ローマ字 ③カナ ④訳 ⑤分解訳。どこをタップしてもタミル文字だけを読み上げます（`ta-IN` の声を優先）。
- 旧教科書の住所（`textbook.html#ch=N`・`#supp=X`）は、その単元を含む新しい課へ転送します。旧教科書の進捗は引き継ぎません（理由は監査記録 §6）。

## 言語基準

- 主表示：`primaryRegister:SST`
- 地域プロファイル：`regionalProfile:TN-GENERAL`
- 既定スタイル：`styleTags:[neutral]`
- 内部複合ラベル：`TN-SST`
- 現代チェンナイ：自然さと旅行実用性の照合地点
- 現代文語：`LT-WR` として別の読解層

`TN-SST` は公的規格名ではありません。タミル・ナードゥ州で地域横断的に通じる比較的中立なSSTを、このプロジェクト内で指定する操作的ラベルです。狭義のチェンナイ口語、Madras Bashai、スラング、英語混交を無標の標準にはしません。

## 教材データ

主要例文は次の層を分離します。

1. `targetTamil` — 対象レジスターのタミル文字
2. `orthographicRoman` — 固定表による厳密文字転写
3. `structuredRoman` — 表面形を保つ形態境界付き転写
4. `pronunciationRoman` — 広い学習用発音
5. `katakana` — 発音層から作る音読補助
6. `meaningJa / literalJapanese` — 自然訳／必要時の直訳

表面形にない基底材料は `structuredRoman` へ足さず、必要時だけ `underlyingAnalysis` に置きます。TTSへ渡すのは自然なタミル文字 `ttsText` だけです。

同じ語形が課によって違う読みで出ないように、タミル語1語形につき発音ローマ字＋カナの組は1通りだけと決め、検査で固定しています。文字の対立を担うのは厳密層と構造層なので、発音層には `ṅ` `ṉ` `ṟ` を書きません。語末 `-ai` は「そのまま。ただし対格の `-ai` だけ `-e`」の一本で通します。判断の根拠は `docs/archive/tamil-textbook/READING_CONSISTENCY_AUDIT.md` にあります。

## 起動

```bash
python3 -m http.server 8000
```

ブラウザで `http://localhost:8000/` を開きます。

## 検査

```bash
npm ci
npm test               # 歌・選択画面・全文法コース・例文の層
npm run test:courses   # 文法コースだけ
npm run check:layers   # 例文の層と一語形一読み（Python）
```

CI（`.github/workflows/validate.yml`）は、歌（形から聴く・YouTube との行合わせを含む）、選択画面と旧教科書の転送、全文法コース（生成物＝原稿の出力、層、一語形一読み、分解訳の網羅、配線、起動と読み上げ）、例文の層の機械検査を別ステップで回します。

## 公開前に人間が確認する項目

機械検査で確定できないため、次は未承認のままです。

- 発音・韻律・自然な文間休止
- タミル・ナードゥ州内での地域横断的自然さ、SSTとより局地的・くだけた形の境界
- 旧補講A〜H・実践フレーズの文の自然さ（`docs/archive/tamil-textbook/SUPPLEMENT_NATIVE_REVIEW_QUEUE.md`・`PRACTICE_PACK_AUDIT.md`）
- 語末 `-ai` を発音層で `-e` へ弱める範囲（現在は「対格の -ai だけ -e、語彙末は -ai」。例外として `எத்தனை` ettane が残る）
- 文法コースの分解訳（機械的に組み立てた語の切り方と意味）と解説の文言
- iPhone実機でのTTS音声選択とスクロール感

端末TTSはネイティブ音声監査の代替ではありません。

## 主なファイル

- `index.html` — 言語の選択画面（タミル語は二つの入口）
- `songs/` — 歌から学ぶ（`songs/README.md`）
- `tamil/`・`nepali/`・`russian/`・`indonesian/` — 文法コースの生成物（手で直さない）
- `tools/course-engine/` — 文法コースの生成エンジン
- `tools/tamil/` — タミル語コースの原稿（`source.json`・`make_items.py`・`content.py`・`course.json`・`theme.css`）
- `tools/lang-check/layers_check.py` — 例文の層の機械検査
- `textbook.html` — 旧文法教科書の住所（新しい課への転送）
- `APPROVED_RULES.md`・`REGISTER_AND_KANA_RULES.md` — タミル語の言語判断
- `TAMIL_COURSE_AUDIT.md` — タミル語コースの監査記録
- `docs/archive/tamil-textbook/` — 旧教科書の監査記録（履歴）
- `sw.js` — 選択画面・文法コースのオフラインキャッシュ（歌は `songs/sw.js`）
