# Song study UI — 2026-10-17

## Purpose and scope

The ten-song course now starts with a one-line listening workspace. Learners can keep their own music playing, reveal the translation, inspect the original explanation for the selected line, and return to listening. Existing lyric text, romanisation, kana, translation, grammar tables, review questions and uncertainty annotations in all 60 fragments are preserved.

The library, ten lesson shells, learning map and basic bridge share controls, focus styles, display settings, typography and responsive rules. The separate twenty-lesson textbook remains linked and its curriculum data is unchanged.

## Shared behaviour

- `songs/reader.js` replaces the old `song.js` entry path, ensuring an already installed worker cannot serve the previous core from its query-insensitive asset cache. It prepares accessible vocabulary tables and Tamil TTS targets, preserves Tamil/roman spacing, atomically inserts lesson fragments and offers retry after failure. Navigation links containing Tamil no longer trigger TTS.
- `songs/study.js` uses the loaded original `.line` nodes as the listening source. The original nodes get stable `lyric-N` anchors. The selected line resets translation reveal, supports previous/next and direct selection, and links to its original detailed explanation. Switching modes preserves the Spotify iframe. Deep links open the appropriate mode and resolve after the shared workspace is inserted.
- The library supports NFKC-normalised text search, film filters, empty results and resuming the latest song. A saved first line is a valid resume position.
- Each song has a specific listening focus and three explanatory contrasts. Shared plain-language guidance covers cases, finite/infinitive/conjunctive forms, noun modification, literal/natural translation and register distinctions.
- Self-checks and a 3,000-character note support deliberate review. They are self-reports, not automatic claims of mastery.
- `tamil-song-study-v1` stores per-song line, selected Spotify track, self-checks and note. `tamil-song-display-v1` stores display and speech preferences. All storage access is guarded; unavailable storage does not prevent study. Textbook/supplement progress keys remain independent.
- Spotify only accepts HTTPS `open.spotify.com` track links with a 22-character ID, including locale and embed variants. No credentials or API tokens are collected. No Spotify iframe loads on initial visit; previously saved tracks also require an explicit click. Search links include the song and film so the user can choose the recording.
- TTS exposes slow/normal rate and stop, reports missing Tamil voices and playback failures, and retains the local speaking highlight without stale completion clearing a newer utterance. It is explicitly distinguished from the original song recording.
- Font enlargement, independently hiding lyric kana/romanisation, labelled form controls, keyboard focus, live statuses and 44px minimum controls apply throughout the shared interface. Print displays the detailed reader rather than the interaction panel.

## Cache and validation consistency

The service worker now caches navigations by requested URL, returns a clear 503 page for uncached offline navigation, respects `no-store`, preserves asset query versions, and avoids caching failed responses. Cache cleanup only removes this application's `tamil2-` caches. The worker refresh is requested when a previous registration exists; the song UI does not install a worker or require installation.

Curriculum validators now read `textbook.html`, the actual textbook entry. CI no longer overwrites the song entry with the textbook to run these checks. `npm test` includes the song checks and works directly from the checkout.

## Validation

- `npm test`: song shell checks (377 assertions), ten-lesson reader regressions, study flows, service-worker cache tests, and all existing textbook, transcription, supplement, practice and DOM checks.
- New interaction checks cover source lyric reuse, translation reveal reset, mode/line navigation, per-song persistence, grammar deep links, player preservation, invalid Spotify origins/types, explicit saved-player loading, blocked storage, failed fragment loads, library search and a saved first-line resume.
- Chromium: 94 layout cases: all ten lessons in both modes at 320, 390, 768 and 1280 CSS pixels; the library, learning map and bridge at those four widths; enlarged text at 320px with translation, grammar help and review details open. Checked root width and visible content bounds.
- Browser flow checks: immediate navigation to the selected explanation with a 100px header clearance, returning to that line, reload persistence, and no uncaught JavaScript errors.
- Google Fonts requests were blocked during browser QA; screenshots use installed font fallbacks. No new runtime dependencies were added.

## Limits

Lyrics are learning excerpts, with repeated passages sometimes omitted. There are no verified timestamps, automatic lyric synchronisation or A/B audio looping. Spotify full playback and regional/account restrictions are controlled by Spotify; authenticated playback was not verified with the user's account. Device TTS voice quality, iPhone gestures and native audio behaviour require a physical device. These checks do not constitute native linguistic or pronunciation approval.

## 2026-12-05 追記：読む画面の使いやすさ（v5.10.0-preview）

歌詞の引用と解説の本文（60の断片ファイル）は変えていない。変えたのは操作部（`study.js`・`study.css`）と、各曲のページの「この曲で掴む形」の見出し記号だけ。

- **スマホでの表の詰め方**：単語・形の分解などの表は、スマホ（680px 以下）で1行を1枚のカードにし、列名を値の上に積んでいたため、1語で約330px、1曲の「読む」画面が最長で約7.9万pxになっていた。列名を左の細い列に置き、値を右に流すようにした（`study.css`、表の構造は変えない）。第1曲で約7.9万px → 約6.4万px（約18％短縮）。
- **節の移動**：各節（A〜D）の最後に「次の節 → （次の節の見出し）」と「↑ この曲の目次」を置いた。最後の節は「累積復習へ」。
- **目次へ戻るボタン**：「読む」画面で 1400px 以上下にいるとき、右下に「↑ 目次」を出す（聴く画面では出さない）。
- **PC のキー操作**：聴く画面で ← → が前後の行（入力欄・行の選択中は動かない）。
- **「この曲で掴む形」の見出し記号**：曲02〜09で、目次の記号（A〜H の項目番号）と、飛んだ先の見出しの記号（A〜D）が食い違っていた（例：曲03で「B｜」「C｜」がどちらも「A｜」の節へ飛ぶ）。各項目の記号を「飛んだ先の見出しの記号」に揃えた（記号のない見出しへ飛ぶ曲名の項目は「曲名」）。一つの節に複数の項目があるときは同じ記号が並ぶ。項目の文言は変えていない。
- **版**：`study.js`・`study.css` の `?v=` を 20261205-01 に上げた（13ページ）。読み込みの検査が固定している `song-tamil-20261008.css`・`reader.js` の版は変えていない。
- **検査**：`tests/song-study.cjs` に、全10曲で ← → の行移動、各節の次の節・目次へのリンク、目次へ戻るボタン（聴く画面では隠れる）、目次の記号が飛んだ先の見出しと一致することを加えた。全10曲 × 390px・1280px でエラー・横スクロールなし。

## 2026-12-05 追記：行と合わせて聴く（YouTube）と、聴く画面の操作の固定（v5.15.0-preview）

利用者の希望（2026-12-05）：とにかく使いやすく。Spotify はアプリで流し、語学の画面と分けてもよい。

歌詞の引用と解説の本文（60の断片ファイル）、既存の保存キーは変えていない。変えたのは操作部（`study.js`・`study.css`）だけ。上の「Limits」にある「時刻の同期・A/B 反復はない」は、この版で利用者が自分で記録する方式として加えた（検証済みの時刻データを同梱したわけではない）。

- **音源の選び方の整理**：「音源を選ぶ」の冒頭に「Spotify アプリで流したまま、この画面で『次の行』を押すのがいちばん手軽」と書き、Spotify の埋め込みは折りたたみの中へ移した（機能・保存はそのまま）。
- **YouTube を聴く画面に出す**：動画の URL（`youtube.com/watch?v=`・`youtu.be/`・`music.youtube.com`・`m.youtube.com`・`/shorts/`・`/embed/`）を貼ると、聴く画面の上に動画を出す。https 以外、別のドメイン、資格情報付き、11文字でない ID は受け付けない。公式の IFrame API（`https://www.youtube.com/iframe_api`）は、利用者が URL を出したとき・保存した動画のボタンを押したときだけ読み込む。再生は `youtube-nocookie.com`、iPhone では画面内で再生（`playsinline`）。
- **歌い出しの記録**：再生中に「⏱ 歌い出しで押す」を押すと、いまの行の開始時刻（0.1秒単位）を記録して次の行へ進む。記録は `tamil-song-study-v1` の曲ごとの記録に `youtube: {id, t: {行番号: 秒}}` として足す（既存の項目は変えない）。同じ動画を出し直すと記録を保ち、別の動画では空から始める。
- **記録した行でできること**：「▶ この行から」（頭出し）、「🔁 この行をくり返す」（この行の開始から、次に記録された時刻まで。なければ10秒）、「歌に合わせて行を進める」（記録が2行以上あると最初からオン。歌が次の記録の時刻を越えたときだけ行を進め、手で選んだ行へは歌を飛ばす）。「時刻の調整」で ±0.5秒・この行の時刻を消す・すべて消す（二度押し）・動画を外す。
- **声の重なり**：再生中にタミル語をタップすると動画を一時停止する（端末の読み上げと歌がかぶらない）。
- **埋め込みを許可しない動画**（YouTube のエラー 101／150）は、歌詞動画など別の動画を試すよう表示する。
- **画面の並び**：動画 → 行の選択 → 歌詞の行 → 記録・頭出し・くり返し → 前後の行。スマホで歌詞の行が画面の下に追いやられないよう、操作は行の下に置いた。動画の高さは画面の高さの30％まで。
- **前後の行のボタンを画面の下に留める**：聴く画面では「← 前の行／次の行 →」を画面の下に固定（パネルの範囲内）し、Spotify アプリで流しながら片手で進められるようにした。
- **版**：`study.js`・`study.css` を `?v=20261205-03`（14ページ）、`sw.js` の `CACHE_NAME` を `20261205-08`、5.15.0-preview。
- **検査**：`tests/song-sync.cjs`（79件、`npm run test:songs`）。YouTube の API は検査の中の代役で置き換え、リンクの検証（受け付ける形・拒否する形）、明示の操作までスクリプトを読み込まないこと、記録の保存と行送り、歌に合わせた行送り、手で選んだ行への頭出し、←→、頭出し、くり返し、時刻のない行、±0.5秒、消去（二度押し）、タップでの一時停止、動画を外す、保存した動画の復元、同じ動画／別の動画、埋め込み拒否、保存できない環境を確かめる。変異を入れると落ちることも確認。既存の `song-study.cjs` はそのまま通る。Chromium 320／390px（動画は代役）でエラー・横スクロールなし。
- **未確認**：本物の YouTube での再生（この環境から YouTube に接続して確かめていない）、iPhone Safari での最初の再生（動画の再生ボタンを一度押す必要がある想定）、背面再生・画面ロック時の動作、選んだ動画が埋め込みを許すか。
