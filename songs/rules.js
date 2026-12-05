/* 形から聴く: rule cards built from rules-data.js and a listen-and-decide drill.
   All Tamil comes from the song lessons (see tools/songs/build_rules.py). */
(() => {
  'use strict';
  const D = window.SONG_RULES;
  const body = document.getElementById('rulesBody');
  if (!D || !body) return;
  const KEY = 'tamil-song-rules-v1', DISPLAY = 'tamil-song-display-v1';
  const read = key => { try { const v = JSON.parse(localStorage.getItem(key) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch (_) { return {}; } };
  const store = read(KEY);
  store.stats = store.stats && typeof store.stats === 'object' ? store.stats : {};
  store.prefs = store.prefs && typeof store.prefs === 'object' ? store.prefs : {};
  if (typeof store.prefs.slow !== 'boolean') store.prefs.slow = !!read(DISPLAY).slow;
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); return true; } catch (_) { return false; } };

  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const songOf = Object.fromEntries(D.songs.map(([n, stem, title]) => [n, { stem, title }]));
  const ruleOfKind = {};
  D.rules.forEach(([id, , , , , , kinds]) => kinds.forEach(k => { ruleOfKind[k] = id; }));
  const label = k => D.kinds[k][0];
  const cue = k => D.kinds[k][1];
  const items = D.items.map(([kind, song, line, ta, roman, info, right, at]) => ({ kind, song, line, ta, roman, info, right, at, key: song + ':' + line }));
  const byKind = {};
  items.forEach(it => { (byKind[it.kind] = byKind[it.kind] || []).push(it); });

  // ---- speech (device TTS; same voice choice and speeds as the song pages) ----
  const status = el('div', 'speech-status'); status.id = 'speech-status'; status.setAttribute('role', 'status'); document.body.append(status);
  let speaking = null;
  function stop() { if ('speechSynthesis' in window) speechSynthesis.cancel(); if (speaking) speaking.classList.remove('is-speaking'); speaking = null; }
  function speak(text, node) {
    if (!('speechSynthesis' in window)) { status.textContent = '端末の読み上げは利用できません。曲の音源で確かめてください。'; return; }
    stop();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'ta-IN'; u.rate = store.prefs.slow ? .65 : .86;
    const voice = speechSynthesis.getVoices().find(v => /^ta(-|_)/i.test(v.lang)) || null;
    if (voice) u.voice = voice;
    status.textContent = voice ? '端末TTSで読み上げています。' : 'タミル語の音声が見つからないため、端末の既定の音声で試します。';
    speaking = node || null; if (speaking) speaking.classList.add('is-speaking');
    const done = () => { if (speaking) speaking.classList.remove('is-speaking'); speaking = null; };
    u.onend = done; u.onerror = () => { done(); status.textContent = '読み上げできませんでした。端末の音声設定を確かめてください。'; };
    speechSynthesis.speak(u);
  }
  if ('speechSynthesis' in window) { speechSynthesis.getVoices(); speechSynthesis.onvoiceschanged = () => speechSynthesis.getVoices(); }
  window.addEventListener('pagehide', stop);
  const textOf = node => node.textContent.replace(/\s+/g, ' ').replace(/\s*\/\s*/g, ' ').trim();
  function tamil(text) { const t = el('t', null, text); t.lang = 'ta'; t.setAttribute('role', 'button'); t.tabIndex = 0; return t; }
  document.addEventListener('click', e => { const t = e.target.closest('t'); if (!t || t.closest('a')) return; e.preventDefault(); speak(textOf(t), t); });
  document.addEventListener('keydown', e => { const t = e.target.closest && e.target.closest('t'); if (!t || (e.key !== 'Enter' && e.key !== ' ')) return; e.preventDefault(); speak(textOf(t), t); });
  // Static Tamil in the page (the sorting table) gets the same treatment.
  document.querySelectorAll('t').forEach(t => { t.lang = 'ta'; t.setAttribute('role', 'button'); t.tabIndex = 0; });

  // A lyric line with the example word marked.
  function markedLine(it, cls) {
    const [ta] = D.lines[it.key];
    const t = tamil(''); t.className = cls || 'ex-ta';
    const [a, b] = it.at;
    t.append(document.createTextNode(ta.slice(0, a)), el('mark', 'hit', ta.slice(a, b)), document.createTextNode(ta.slice(b)));
    t.setAttribute('aria-label', 'タミル語を読み上げ: ' + ta);
    return t;
  }
  const songLink = it => { const s = songOf[it.song]; const a = el('a', 'ex-song', '曲で読む：' + s.title + ' ' + (it.line + 1) + '行目'); a.href = s.stem + '.html#lyric-' + (it.line + 1); a.lang = 'ja'; return a; };
  const infoText = it => it.info.filter(([, v]) => v).map(([k, v]) => (k ? k + '：' : '') + v).join('／');

  function example(it) {
    const box = el('div', 'ex');
    const [, roman, ja] = D.lines[it.key];
    box.append(markedLine(it), el('div', 'ex-roman', roman));
    if (ja) box.append(el('div', 'ex-ja', ja));
    const form = el('div', 'ex-form');
    form.append(tamil(it.ta), document.createTextNode(' '), el('r', null, it.roman), document.createTextNode(' — ' + infoText(it)));
    box.append(form, songLink(it));
    return box;
  }

  // ---- rule cards ----
  const familiesOfKind = k => D.families.filter(f => f[2].includes(k)).map(f => f[0]);
  const toc = document.getElementById('rulesToc');
  const sortLink = el('a', 'study-button', '聞き分けの表'); sortLink.href = '#sort'; toc.append(sortLink);
  body.replaceChildren();
  let no = 0;
  D.parts.forEach(([pid, ptitle, lead]) => {
    const part = el('section', 'rules-part'); part.id = 'part-' + pid;
    part.append(el('h2', 'part-title', ptitle), el('p', 'part-lead', lead));
    const a = el('a', 'study-button', ptitle.split('：').pop()); a.href = '#part-' + pid; toc.append(a);
    D.rules.filter(r => r[1] === pid).forEach(([id, , title, core, steps, ch, kinds]) => {
      no += 1;
      const card = el('article', 'card rule-card'); card.id = 'r-' + id;
      const head = el('div', 'rule-head');
      head.append(el('span', 'rule-no', String(no).padStart(2, '0')), el('h3', null, title));
      const coreP = el('p', 'rule-core'); coreP.append(el('b', null, '芯　'), el('mark', 'rule', core));
      const ol = el('ol', 'rule-steps'); steps.forEach(s => ol.append(el('li', null, s)));
      card.append(head, coreP, el('div', 'rule-label', '判定手順'), ol);
      const tools = el('div', 'rule-tools');
      ch.forEach(n => { const link = el('a', 'study-button', '教科書 第' + n + '課で詳しく'); link.href = '../textbook.html#ch=' + n + '&view=read'; tools.append(link); });
      const fam = kinds.map(familiesOfKind).flat()[0];
      if (fam) { const b = el('button', 'study-button', 'この形を聞き分ける'); b.type = 'button'; b.onclick = () => { setFamily(fam); document.getElementById('drill').scrollIntoView({ block: 'start' }); nextQuestion(); }; tools.append(b); }
      card.append(tools);
      kinds.forEach(k => {
        const list = byKind[k] || [];
        const sec = el('div', 'kind-block'); sec.id = 'k-' + k;
        sec.append(el('div', 'rule-label', (kinds.length > 1 ? label(k) + '　' : '') + '歌詞で確かめる（' + list.length + '例）'));
        const shown = el('div', 'ex-list'); const rest = el('div', 'ex-list'); rest.hidden = true;
        list.forEach((it, i) => (i < 3 ? shown : rest).append(example(it)));
        sec.append(shown);
        if (list.length > 3) {
          const more = el('button', 'study-button ex-more', 'ほかの' + (list.length - 3) + '例も見る'); more.type = 'button'; more.setAttribute('aria-expanded', 'false');
          more.onclick = () => { rest.hidden = !rest.hidden; more.setAttribute('aria-expanded', String(!rest.hidden)); more.textContent = rest.hidden ? 'ほかの' + (list.length - 3) + '例も見る' : '例を閉じる'; };
          sec.append(rest, more);
        }
        card.append(sec);
      });
      part.append(card);
    });
    body.append(part);
  });
  const drillLink = el('a', 'study-button primary', '聞き分けドリル'); drillLink.href = '#drill'; toc.append(drillLink);

  // ---- drill ----
  const familySel = document.getElementById('drillFamily');
  const ear = document.getElementById('drillEar'), slow = document.getElementById('drillSlow');
  const stage = document.getElementById('drillStage');
  const statsBox = document.querySelector('#drillStats > div');
  const families = [['mix', 'おまかせ（全部の聞き分けから）', [], null], ...D.families];
  families.forEach(([id, text]) => { const o = el('option', null, text); o.value = id; familySel.append(o); });
  const poolOf = f => items.filter(it => f[2].includes(it.kind) && (!f[3] || new RegExp(f[3]).test(it.roman)));
  function setFamily(id) { if (!families.some(f => f[0] === id)) id = 'mix'; familySel.value = id; store.prefs.family = id; save(); }
  setFamily(store.prefs.family || 'mix');
  ear.checked = !!store.prefs.ear; slow.checked = !!store.prefs.slow;
  ear.onchange = () => { store.prefs.ear = ear.checked; save(); if (current && !current.answered) render(); };
  slow.onchange = () => { store.prefs.slow = slow.checked; save(); };
  familySel.onchange = () => { store.prefs.family = familySel.value; save(); nextQuestion(); };

  let current = null, last = null, asked = 0, correct = 0;
  // Forms answered wrongly come back more often (at most five times as often as a mastered one).
  const weight = k => { const [r, w] = store.stats[k] || [0, 0]; return 1 + Math.min(4, (2 * w) / (1 + r)); };
  function pickWeighted(list, w) { const total = list.reduce((s, x) => s + w(x), 0); let n = Math.random() * total; for (const x of list) { n -= w(x); if (n <= 0) return x; } return list[list.length - 1]; }
  function nextQuestion(sayIt) {
    let fam = families.find(f => f[0] === familySel.value);
    if (fam[0] === 'mix') fam = pickWeighted(D.families, f => poolOf(f).length);
    const pool = poolOf(fam);
    const kinds = [...new Set(pool.map(it => it.kind))];
    const kind = pickWeighted(kinds, weight);
    const same = pool.filter(it => it.kind === kind);
    const fresh = same.filter(it => it !== last);
    const from = fresh.length ? fresh : same;
    const it = from[Math.floor(Math.random() * from.length)];
    last = it;
    current = { it, fam, options: fam[2].filter(k => kinds.includes(k)), answered: false, picked: null };
    render();
    if (sayIt) speak(D.lines[it.key][0], stage.querySelector('.drill-line t'));
  }
  function render() {
    const { it, options, answered, picked } = current;
    stage.replaceChildren();
    const top = el('div', 'drill-top');
    top.append(el('span', null, '第' + (asked + (answered ? 0 : 1)) + '問'), el('span', null, '正解 ' + correct + '／' + asked));
    const play = el('button', 'study-button primary drill-play', '▶ 一行を聴く'); play.type = 'button';
    play.onclick = () => speak(D.lines[it.key][0], stage.querySelector('.drill-line t'));
    const lineBox = el('div', 'drill-line');
    const hide = ear.checked && !answered;
    if (hide) {
      const w = el('div', 'drill-word'); w.append(el('span', null, '印の語：'), tamil(it.ta), document.createTextNode(' '), el('r', null, it.roman));
      lineBox.append(w, el('p', 'study-muted', '歌詞は答えたあとに出ます。右隣の音まで聴いて決めましょう。'));
    } else {
      lineBox.append(markedLine(it), el('div', 'ex-roman', D.lines[it.key][1]));
    }
    const q = el('p', 'drill-q'); q.append(document.createTextNode('印の付いた語 '), el('b', null, it.roman), document.createTextNode(' の働きは？'));
    const opts = el('div', 'drill-options'); opts.setAttribute('role', 'group'); opts.setAttribute('aria-label', '答えを選ぶ');
    options.forEach(k => {
      const b = el('button', 'drill-option', label(k)); b.type = 'button'; b.dataset.kind = k;
      if (answered) { b.disabled = true; if (k === it.kind) b.classList.add('correct'); else if (k === picked) b.classList.add('wrong'); }
      b.onclick = () => answer(k);
      opts.append(b);
    });
    stage.append(top, play, lineBox, q, opts);
    if (answered) stage.append(feedback());
  }
  function feedback() {
    const { it, picked } = current;
    const ok = picked === it.kind;
    const box = el('div', 'drill-feedback ' + (ok ? 'is-right' : 'is-wrong'));
    box.append(el('p', 'verdict', ok ? '◯ 正解：' + label(it.kind) : '× 正解は「' + label(it.kind) + '」'));
    const dl = el('dl');
    const add = (term, ...nodes) => { const dd = el('dd'); dd.append(...nodes); dl.append(el('dt', null, term), dd); };
    add('決め手', document.createTextNode(cue(it.kind)));
    add('この語', tamil(it.ta), document.createTextNode(' '), el('r', null, it.roman), document.createTextNode(' — ' + infoText(it)));
    add('右隣', ...(it.right ? [tamil(it.right)] : [document.createTextNode('なし（行の終わり）')]));
    const ja = D.lines[it.key][2]; if (ja) add('この行', document.createTextNode(ja));
    box.append(dl);
    const links = el('div', 'drill-links');
    const rule = el('a', 'study-button', '規則を読む'); rule.href = '#r-' + ruleOfKind[it.kind];
    const next = el('button', 'study-button primary', '次の問題 →'); next.type = 'button'; next.onclick = () => nextQuestion(true);
    links.append(next, rule, songLink(it));
    box.append(links);
    return box;
  }
  function answer(k) {
    if (current.answered) return;
    current.answered = true; current.picked = k; asked += 1;
    const s = store.stats[current.it.kind] || [0, 0];
    if (k === current.it.kind) { correct += 1; s[0] += 1; } else s[1] += 1;
    store.stats[current.it.kind] = s;
    if (!save()) status.textContent = 'このブラウザでは記録を保存できません。ドリルはそのまま続けられます。';
    render(); renderStats();
    stage.querySelector('.drill-feedback .primary').focus({ preventScroll: true });
  }
  function renderStats() {
    const rows = Object.entries(store.stats).filter(([k]) => D.kinds[k]).map(([k, [r, w]]) => [k, r, w, r / Math.max(1, r + w)]).sort((a, b) => a[3] - b[3]);
    statsBox.replaceChildren();
    if (!rows.length) { statsBox.append(el('p', 'study-muted', 'まだ記録はありません。間違えた形ほど、次に出やすくなります。')); return; }
    const ul = el('ul', 'stats-list');
    rows.forEach(([k, r, w]) => { const li = el('li'); li.append(el('span', null, label(k)), el('b', null, r + '／' + (r + w))); ul.append(li); });
    const reset = el('button', 'study-button', '記録を消す'); reset.type = 'button';
    reset.onclick = () => { store.stats = {}; save(); renderStats(); };
    statsBox.append(el('p', 'study-muted', '正答率の低い順。間違えた形ほど、次に出やすくなります。'), ul, reset);
  }
  renderStats();
  nextQuestion();

  if (location.hash) { let id = location.hash.slice(1); try { id = decodeURIComponent(id); } catch (_) {} const t = document.getElementById(id); if (t) t.scrollIntoView({ block: 'start' }); }
})();
