{
const M = window.META;
const DATA_VERSION = '__DATA_VERSION__';
const C = M.cfg, V = C.voice, FB = V.fallback || null;
const $ = id => document.getElementById(id);
const store = {
  get(k, d){ try{ const v = localStorage.getItem(C.storagePrefix + k); return v === null ? d : JSON.parse(v); }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem(C.storagePrefix + k, JSON.stringify(v)); }catch(e){} }
};
// A course whose lessons were rebuilt (course.json "migrate") copies the learning record once from its former
// storage prefix: a new lesson counts as done when at least two thirds of its sentences come from lessons done
// before, the last lesson maps to the new lesson that took most of its sentences, and preferences carry over.
// The former keys are never changed or deleted.
if(C.migrate){
  try{
    if(localStorage.getItem(C.storagePrefix + 'migrated') === null){
      const MG = C.migrate;
      const oldGet = k => { const v = localStorage.getItem(MG.from + k); return v === null ? null : JSON.parse(v); };
      ['mode', 'fs2', 'hiFallback', 'altFb', 'optJa', 'optGl', 'optKa', 'optRo', 'optMc', 'optAlt', 'optPb', 'optRv'].forEach(k => {
        const v = localStorage.getItem(MG.from + k);
        if(v !== null && localStorage.getItem(C.storagePrefix + k) === null) localStorage.setItem(C.storagePrefix + k, v);
      });
      const od = oldGet('done') || {}, nd = store.get('done', {});
      MG.lessons.forEach((src, L) => {
        let all = 0, got = 0;
        Object.keys(src).forEach(o => { all += src[o]; if(od[o]) got += src[o]; });
        if(all && got * 3 >= all * 2) nd[L] = 1;
      });
      if(Object.keys(nd).length) store.set('done', nd);
      const ol = oldGet('last');
      if(ol !== null && store.get('last', null) === null && Object.prototype.hasOwnProperty.call(MG.last, String(ol))) store.set('last', MG.last[String(ol)]);
      localStorage.setItem(C.storagePrefix + 'migrated', '1');
    }
  }catch(e){}
}
let DATA = [], cur = null, token = 0, voice = null, pendingFocus = null, INDEX = null;
let mode = store.get('mode', 'split');
let fs = store.get('fs2', 's');
let hiFallback = store.get('hiFallback', !!(FB && FB.defaultOn));
let done = store.get('done', {});
let pos = store.get('pos', {});
// A neighbouring language shown beside each sentence (course.json "alt"), read with its own voice.
// A pair course (course.json "pair") shows a second language just as fully (script, romanisation, kana) and reads it with its own voice.
const PAIR = !!C.pair;
const A = C.alt || C.pair || null, AV = A ? A.voice : null;
// The alt line is read only in its own voice unless the learner turns the fallback on (off by default, 2026-12-05).
let voice2 = null, altFb = store.get('altFb', false);
// A language shown only in the explanation's bonus boxes (course.json "extra"), read only in its own voice, never a stand-in.
const XL = C.extra || null;
let voice3 = null;
try{ localStorage.setItem('tamil2-launcher-last-v1', C.launch || C.code); }catch(e){}

// A voice belongs to a language by its language code (ms-MY, id-ID ...). The name is used only for a voice that
// reports no code, so a Malayalam voice ("ml-IN", "...Malayalam...") is never taken for Malay.
const langOf = v => (v && v.lang || '').toLowerCase().replace(/_/g, '-');
function speaks(v, cfg){
  if(!v || !cfg) return false;
  const l = langOf(v);
  if(l) return cfg.codes.includes(l) || l === cfg.prefix || l.startsWith(cfg.prefix + '-');
  return !!cfg.nameRe && new RegExp(cfg.nameRe, 'i').test(v.name || '');
}
function findVoice(cfg){
  const vs = speechSynthesis.getVoices() || [];
  return vs.find(v => cfg.codes.includes(langOf(v))) || vs.find(v => speaks(v, cfg)) || null;
}
function pickVoice(){
  if(!('speechSynthesis' in window)) return null;
  return findVoice(V) || (FB && hiFallback ? findVoice(FB) : null);
}
function pickAlt(){
  if(!AV || !('speechSynthesis' in window)) return null;
  // The alt line falls back to the course voice only when the learner turned that on.
  return findVoice(AV) || (altFb && isOwnVoice(voice) ? voice : null);
}
function isAltVoice(v){ return !!AV && speaks(v, AV); }
function isOwnVoice(v){ return speaks(v, V); }
function status(){
  const s = $('status');
  s.textContent = !voice ? 'この端末では' + C.label + 'の音声が見つかりませんでしたの。カードは読めますけれど、読み上げはできませんわ。' + (V.hint || '')
    : isOwnVoice(voice) ? '音声：' + voice.name
    : C.label + 'の声がないので、' + (FB ? FB.label : '') + 'の声（' + voice.name + '）で代わりに読んでいますの。文字は同じですけれど、発音は近似ですわ。';
  if(A) s.textContent += '　' + A.label + '：' + (!voice2 ? '声が見つかりませんでしたの（' + A.label + (PAIR ? 'の段' : 'の行') + 'は読み上げません）。' + (AV.hint || '') : isAltVoice(voice2) ? voice2.name : C.label + 'の声で代わりに読んでいますの（発音は近似）。');
  s.classList.toggle('warn', !voice || !isOwnVoice(voice) || (!!A && (!voice2 || !isAltVoice(voice2))));
}
function updVoice(){ voice = pickVoice(); voice2 = pickAlt(); voice3 = XL && 'speechSynthesis' in window ? findVoice(XL.voice) : null; status(); }
if('speechSynthesis' in window){
  updVoice();
  try{ speechSynthesis.addEventListener('voiceschanged', updVoice); }catch(e){ speechSynthesis.onvoiceschanged = updVoice; }
}else{ status(); }

let utter = null;  // the utterance being read; kept so the browser does not drop it before it ends
let lastCut = 0;   // when a playing voice was last interrupted
function busy(){ try{ return speechSynthesis.speaking || speechSynthesis.pending; }catch(e){ return false; } }
// Read `text` in the voice for `which` ('main' = the course language, 'alt' = the neighbouring or paired language).
// A new tap always wins: whatever is playing stops first. On PC (Chrome, Edge) speaking right after cancel()
// can lose the new utterance or let the old voice go on, so the next one starts 150 ms after the last interruption
// (however quickly the taps come; only the last tap is read).
function speak(text, which){
  const synth = 'speechSynthesis' in window ? speechSynthesis : null;
  stop(); const t = token;
  return new Promise(res => {
    if(!synth){ res(false); return; }
    updVoice();  // fresh voice objects: voices can arrive or change after the page opens
    const use = which === 'alt' ? voice2 : which === 'extra' ? voice3 : voice;
    if(!use){ flashWarn(which); res(false); return; }
    const go = () => {
      if(t !== token){ res(false); return; }  // another tap came in meanwhile
      try{
        const u = new SpeechSynthesisUtterance(text.replace(/\u0301/g, ''));
        u.voice = use; u.lang = use.lang;
        u.onend = () => { if(utter === u) utter = null; res(true); };
        u.onerror = () => { if(utter === u) utter = null; res(false); };
        utter = u;
        if(synth.paused && synth.resume) synth.resume();
        synth.speak(u);
      }catch(e){ res(false); }
    };
    const wait = lastCut ? lastCut + 150 - Date.now() : 0;
    if(wait > 0) setTimeout(go, wait); else go();
  });
}
let sayTimer = 0;
function flashWarn(which){
  const label = which === 'alt' && A ? A.label : which === 'extra' && XL ? XL.label : C.label;
  const msg = 'この端末では' + label + 'の音声が見つかりませんでしたの（目次ページに詳細）。';
  // A short message at the bottom of the screen: the tap may have come from the explanation, the review or the word list.
  const say = $('say'); say.textContent = msg; say.hidden = false;
  clearTimeout(sayTimer); sayTimer = setTimeout(() => { say.hidden = true; }, 5000);
  const sec = cur === null ? null : $('l' + cur);
  if(!sec) return;
  const t = sec.querySelector('.ptitle');
  t.textContent = msg; t.hidden = false; t.classList.add('warn');
}
function unmark(){ document.querySelectorAll('.cd2.on, .xte.on, .ex.on, .say1').forEach(e => e.classList.remove('on', 'alt-on', 'say1')); }
function stop(){
  token++;
  // Interrupt only when something plays: a needless cancel() right before speak() can make PC browsers drop the next utterance.
  try{ if('speechSynthesis' in window && busy()){ lastCut = Date.now(); utter = null; speechSynthesis.cancel(); } }catch(e){}
  unmark();
}
// which: 'main', 'alt', or 'both' (a pair course: the course sentence, then the paired one when the first has ended).
async function one(el, which){
  // Recall mode: the first tap reveals the sentence (and reads it), like turning a flashcard.
  if((document.body.classList.contains('recall') || el.closest('.review')) && !el.classList.contains('open')){ el.classList.add('open'); which = PAIR ? 'both' : 'main'; }
  if(which !== 'main' && !el.dataset.a) which = 'main';
  if(which === 'both' && document.body.classList.contains('hpb')) which = 'main';  // the paired language is hidden
  const first = which === 'alt' ? 'alt' : 'main';
  const p = speak(first === 'alt' ? el.dataset.a : el.dataset.t, first);  // stops what is playing first
  let t = token;
  el.classList.add('on'); el.classList.toggle('alt-on', first === 'alt');  // shows which line is being read
  const ok = await p;
  if(which === 'both' && ok && t === token){
    const p2 = speak(el.dataset.a, 'alt');
    t = token;
    el.classList.add('on', 'alt-on');
    await p2;
  }
  if(t === token) el.classList.remove('on', 'alt-on');
}
// Which part of a card was tapped or clicked: the neighbouring-language line, or anything else (the course sentence).
// In a pair course: the block of either language, or anything else (both, one after the other).
function partOf(node){
  const at = s => node && node.closest && node.closest(s);
  if(at('.alt') || at('.pb')) return 'alt';
  if(PAIR) return at('.pa') ? 'main' : 'both';
  return 'main';
}
function add(el, cls, text, lang, dir){
  const div = document.createElement('div');
  div.className = cls; div.textContent = text;
  if(lang) div.lang = lang;
  if(dir) div.dir = dir;
  el.appendChild(div);
}
// Inflection chips: "lemma → stem+ending (tag)". Endings learnt in this lesson are red, known ones grey.
function chips(m){
  const box = document.createElement('div'); box.className = 'mc';
  for(const c of m){
    const s = document.createElement('span');
    s.className = 'chip' + (c.new ? ' new' : '') + (c.alt ? ' vary' : '');  // not 'alt': that class is the neighbouring language's line
    const lemma = document.createElement('span'); lemma.className = 'lm'; lemma.lang = C.code; lemma.textContent = c.lemma;
    const form = document.createElement('span'); form.className = 'fm'; form.lang = C.code;
    if(C.dir) form.dir = C.dir;
    if(c.pre){ const p = document.createElement('b'); p.className = 'end pre'; p.textContent = c.pre; form.appendChild(p); }
    form.append(c.stem);
    const end = document.createElement('b'); end.className = 'end'; end.textContent = c.end;
    form.appendChild(end);
    const tag = document.createElement('span'); tag.className = 'tg'; tag.textContent = c.tag + (c.alt ? '・語幹変化' : '');
    s.append(lemma, ' → ', form, tag);
    box.appendChild(s);
  }
  return box;
}
// The neighbouring language's line: words that differ from the main sentence are marked. Tapping it reads it in its own voice.
function altLine(t, a){
  const P = /^[()（）"“”']+|[()（）"“”'।?,.!？、。！]+$/gu;
  const seen = new Set(t.split(/\s+/u).map(w => w.replace(P, '').toLowerCase()));
  const div = document.createElement('div'); div.className = 'alt'; div.setAttribute('role', 'button'); div.tabIndex = 0;
  div.setAttribute('aria-label', A.label + 'で読み上げる');
  const bd = document.createElement('span'); bd.className = 'bd'; bd.textContent = A.short; div.appendChild(bd);
  const tx = document.createElement('span'); tx.className = 'at'; tx.lang = A.code;
  a.split(/(\s+)/u).forEach(part => {
    if(!part.trim()){ tx.append(part); return; }
    if(seen.has(part.replace(P, '').toLowerCase())) tx.append(part);
    else { const m = document.createElement('mark'); m.className = 'df'; m.textContent = part; tx.appendChild(m); }
  });
  div.appendChild(tx);
  return div;
}
// One language of a pair card: badge, script, romanisation and kana, tappable on its own.
function block(cls, short, label, t, r, k, lang){
  const div = document.createElement('div'); div.className = 'lb ' + cls;
  div.setAttribute('role', 'button'); div.tabIndex = 0; div.setAttribute('aria-label', label + 'で読み上げる');
  const bd = document.createElement('span'); bd.className = 'bd'; bd.textContent = short; div.appendChild(bd);
  const body = document.createElement('div'); body.className = 'lbb';
  add(body, 'tx', t, lang);
  if(r) add(body, 'ro', r, lang + '-Latn');
  add(body, 'ka', k);
  div.appendChild(body);
  return div;
}
function glossLine(short, g){
  const div = document.createElement('div'); div.className = 'gl';
  const bd = document.createElement('span'); bd.className = 'gb'; bd.textContent = short;
  div.append(bd, g);
  return div;
}
// One example card, used in the lessons and on the review page.
function cardEl(d){
  const el = document.createElement('article');
  el.className = PAIR && d.pt ? 'cd2 cp' : 'cd2'; el.tabIndex = 0; el.setAttribute('role', 'button');
  el.dataset.t = d.t; el.dataset.id = d.id; el.setAttribute('aria-label', d.id + 'を読み上げる');
  add(el, 'no', d.id);
  if(PAIR && d.pt){
    el.dataset.a = d.pt;
    el.appendChild(block('pa', C.short, C.label, d.t, d.r, d.k, C.code));
    el.appendChild(block('pb', A.short, A.label, d.pt, d.pr, d.pk, A.code));
  }else{
    add(el, 'tx', d.t, C.code, C.dir);
    if(d.r) add(el, 'ro', d.r, C.code + '-Latn');
    add(el, 'ka', d.k);
    if(d.a && A){ el.dataset.a = d.a; el.appendChild(altLine(d.t, d.a)); }
  }
  add(el, 'ja', d.j);
  if(d.m) el.appendChild(chips(d.m));
  if(PAIR && d.pt){ el.appendChild(glossLine(C.short, d.g)); const g2 = glossLine(A.short, d.pg); g2.classList.add('gl2'); el.appendChild(g2); }
  else add(el, 'gl', d.g);
  el.addEventListener('click', e => {
    // Selecting text with the mouse (PC) is not a request to read aloud.
    const sel = window.getSelection ? window.getSelection() : null;
    if(sel && !sel.isCollapsed && String(sel).trim() && el.contains(sel.anchorNode)) return;
    one(el, partOf(e.target));
  });
  // Keyboard: Enter / Space on the card reads the course sentence (a pair course: both); on the alt line or a language block (Tab to it) reads that one.
  el.addEventListener('keydown', e => { if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); one(el, partOf(e.target)); } });
  return el;
}
function renderCards(L){
  const sec = $('l' + L); if(!sec || !DATA.length) return;
  const les = M.lessons[L];
  const t = sec.querySelector('.ptitle'); t.hidden = true; t.classList.remove('warn');
  const list = sec.querySelector('.list'); list.replaceChildren();
  let lastP = 0, lastS = '';
  for(const d of DATA.filter(x => x.L === L)){
    if(d.p !== lastP){
      lastP = d.p;
      const h = document.createElement('div'); h.className = 'phd'; h.dataset.p = d.p;
      h.textContent = '練習' + d.p + '｜' + les.parts[d.p - 1].title;
      list.appendChild(h);
      lastS = '';
    }
    if(d.s && d.s !== lastS){
      const h = document.createElement('div'); h.className = 'swh';
      h.textContent = '入れ替え｜' + d.s;
      list.appendChild(h);
    }
    lastS = d.s || '';
    const el = cardEl(d);
    list.appendChild(el);
  }
  // The end of the cards: go on to the next lesson without scrolling back to the top.
  const nav = sec.querySelector('.exp .lnav');
  if(nav) list.appendChild(nav.cloneNode(true));
  if(pendingFocus){
    const el = list.querySelector('[data-id="' + pendingFocus + '"]');
    pendingFocus = null;
    if(el){
      if(mode === 'read'){ mode = 'split'; applyMode(); }
      el.scrollIntoView({ block: 'center' });
      el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1600);
    }
  }
}
// ---- Word book and search (built from cards.json: forms, romanisation, and the gloss meanings) ----
const fold = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ё/g, 'е').toLowerCase();
const PUNCT = /^[()（）]+|[()（）।?,.!？、。！]+$/gu;
function buildIndex(){
  const words = new Map(), sents = [];
  for(const c of DATA){
    addWords(words, c, c.t, c.r, c.g, 'main');
    if(PAIR && c.pt) addWords(words, c, c.pt, c.pr, c.pg, 'alt');
    sents.push({ c, f: fold(c.t + ' ' + c.r + ' ' + (c.a || '') + ' ' + (c.pr || '')) + ' ' + c.j });
  }
  INDEX = { words: [...words.values()], sents };
}
// The words of one sentence (script, romanisation, gloss) into the word book. `which` is the voice that reads them.
function addWords(words, c, text, roman, gl, which){
  const latin = /[A-Za-zÀ-ɏḀ-ỿʹʺ]/u, japanese = /[ぁ-んァ-ヶ一-龯〈〉]/u;
  {
    const meaning = {};
    for(let seg of gl.split(/[｜〕→]/u)){
      seg = seg.split('※')[0].replace(/〔/gu, ' ').trim();
      const toks = seg.split(/\s+/u).filter(Boolean); let i = 0; const lat = [];
      while(i < toks.length && latin.test(toks[i]) && !japanese.test(toks[i])) lat.push(toks[i++]);
      const rest = toks.slice(i).join(' ').trim();
      if(!lat.length || !rest) continue;
      const keys = [lat.join('')].concat(lat.length > 1 ? lat : []);
      for(const k of keys){ const key = k.replace(/[＋+]/gu, '').replace(PUNCT, '').normalize('NFC').toLowerCase(); if(!(key in meaning)) meaning[key] = rest; }
    }
    const t = text.split(/\s+/u).map(w => w.replace(PUNCT, '')), r = roman.split(/\s+/u).map(w => w.replace(PUNCT, ''));
    t.forEach((w, i) => {
      if(!w) return;
      const key = w.toLowerCase();
      const rr = r[i] || '';
      const m = meaning[(rr || w).normalize('NFC').toLowerCase()] || '';
      const e = words.get(key);
      if(e){ e.n++; if(!e.m && m) e.m = m; }
      else words.set(key, { t: w, r: rr, m, L: c.L, id: c.id, n: 1, which, f: fold(w + ' ' + rr) + ' ' + m });
    });
  }
}
function renderFind(){
  if(!INDEX){ if(DATA.length) buildIndex(); else { $('fsum').textContent = '読み込み中ですの…'; return; } }
  const q = fold($('fq').value.trim()), L = $('fl').value;
  let ws = INDEX.words.filter(w => (L === '' || String(w.L) === L) && (!q || w.f.includes(q)));
  const ss = q ? INDEX.sents.filter(s => (L === '' || String(s.c.L) === L) && s.f.includes(q)) : [];
  $('fsum').textContent = (L === '' ? '全課' : '第' + L + '課の新出語') + '：単語 ' + ws.length + '語' + (q ? '・例文 ' + ss.length + '文' : '（例文は言葉を入れると探しますの）');
  const wl = $('fwords'); wl.replaceChildren();
  for(const w of ws.slice(0, q || L !== '' ? 300 : 120)){
    const b = document.createElement('button'); b.type = 'button'; b.className = 'fw';
    const lg = w.which === 'alt' ? A.code : C.code;
    const s1 = document.createElement('span'); s1.className = 'fwt'; s1.lang = lg; if(C.dir && w.which !== 'alt') s1.dir = C.dir; s1.textContent = w.t;
    const s2 = document.createElement('span'); s2.className = 'fwr'; s2.lang = lg + '-Latn'; s2.textContent = w.r;
    const s3 = document.createElement('span'); s3.className = 'fwm'; s3.textContent = w.m;
    const s4 = document.createElement('span'); s4.className = 'fwl'; s4.textContent = '第' + w.L + '課' + (w.n > 1 ? '・' + w.n + '回' : '');
    if(PAIR) s4.dataset.k = w.which === 'alt' ? A.short : C.short; // shown by CSS before the lesson: タ・第1課
    b.append(s1, s2, s4, s3);
    b.setAttribute('aria-label', w.t + 'を読み上げる');
    b.addEventListener('click', () => { speak(w.t, w.which || 'main'); });
    wl.appendChild(b);
  }
  if(!q && L === '' && ws.length > 120){ const p = document.createElement('p'); p.className = 'fmore'; p.textContent = '先頭の120語を表示中。言葉を入れるか課を選ぶと、全部から探しますわ。'; wl.appendChild(p); }
  const sl = $('fsents'); sl.replaceChildren();
  for(const s of ss.slice(0, 60)){
    const a = document.createElement('a'); a.className = 'fs2'; a.href = '#l' + s.c.L;
    const n = document.createElement('span'); n.className = 'fsn'; n.textContent = s.c.id;
    const t = document.createElement('span'); t.className = 'fst'; t.lang = C.code; if(C.dir) t.dir = C.dir; t.textContent = s.c.t;
    const j = document.createElement('span'); j.className = 'fsj'; j.textContent = s.c.j;
    a.append(n, t);
    if(PAIR && s.c.pt){ const t2 = document.createElement('span'); t2.className = 'fst'; t2.lang = A.code; t2.textContent = s.c.pt; a.append(t2); }
    a.append(j);
    a.addEventListener('click', () => { pendingFocus = s.c.id; });
    sl.appendChild(a);
  }
}
// ---- Review (#review): sentences of the finished lessons, translation first, spaced over days ----
// Storage: 'rv' = { key of the sentence: [box, day it is due] }, 'rvn' = [day, new sentences allowed so far that day].
// The key is a hash of the sentence itself, so renumbering or reordering the cards never loses a record.
const GAPS = [1, 3, 7, 16, 35, 80];   // days until the next time, by box
const NEW_A_DAY = 10, ROUND = 20;
const today = () => { const n = new Date(); return Math.floor((n.getTime() - n.getTimezoneOffset() * 60000) / 86400000); };
function sentKey(t){
  let h = 2166136261;
  for(const ch of t){ h ^= ch.codePointAt(0); h = Math.imul(h, 16777619) >>> 0; }
  return h.toString(36);
}
let RV = null;  // the round being done: { queue, said, seen }
function reviewPlan(){
  const rec = store.get('rv', {}), day = today();
  const pool = DATA.filter(d => done[d.L]);
  const due = pool.filter(d => { const r = rec[sentKey(d.t)]; return r && r[1] <= day; })
    .sort((x, y) => rec[sentKey(x.t)][1] - rec[sentKey(y.t)][1]);
  const fresh = pool.filter(d => !rec[sentKey(d.t)]);
  const q = store.get('rvn', [day, NEW_A_DAY]);
  const left = q[0] === day ? q[1] : NEW_A_DAY;
  return { pool, due, fresh, left, queue: due.concat(fresh.slice(0, left)) };
}
function reviewCount(){
  const el = $('rvc'); if(!el || !DATA.length) return;
  const p = reviewPlan();
  el.textContent = !p.pool.length ? '課を終えると、その課の文がここに出ますわ。訳を見て、口で言ってから答え合わせですの。'
    : p.queue.length ? 'きょうは ' + p.queue.length + '枚。訳を見て、口で言ってから答え合わせですの。'
    : 'きょうの分は済みましたわ。';
}
function grade(d, ok){
  const rec = store.get('rv', {}), k = sentKey(d.t), day = today(), old = rec[k];
  if(!old){ const q = store.get('rvn', [day, NEW_A_DAY]); store.set('rvn', [day, Math.max(0, (q[0] === day ? q[1] : NEW_A_DAY) - 1)]); }
  // A sentence missed in this round comes back in the round, and tomorrow, whatever its box was.
  const missed = RV.miss.has(k);
  const box = !ok || missed ? 0 : old ? Math.min(old[0] + 1, GAPS.length - 1) : 0;
  rec[k] = [box, day + GAPS[box]];
  store.set('rv', rec);
  if(ok){ RV.said += 1; } else { RV.miss.add(k); RV.queue.push(d); }
  RV.queue.shift();
  renderReview(true);
}
function renderReview(focus){
  const box = $('rvbox'), sum = $('rvsum');
  box.replaceChildren();
  if(!DATA.length){ sum.textContent = '読み込み中ですの…'; return; }
  if(!RV){ const p = reviewPlan(); RV = { queue: p.queue.slice(0, ROUND), said: 0, miss: new Set() }; }
  if(!RV.queue.length){ endReview(box, sum); return; }
  const d = RV.queue[0];
  sum.textContent = '残り ' + RV.queue.length + '枚';
  const card = cardEl(d);
  const ask = document.createElement('div'); ask.className = 'rvb'; ask.hidden = true;
  [['まだ', 'no', false], ['言えた', 'yes', true]].forEach(([label, cls, ok]) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = cls; b.textContent = label;
    b.addEventListener('click', () => { stop(); grade(d, ok); });
    ask.appendChild(b);
  });
  const shown = () => { if(card.classList.contains('open')) ask.hidden = false; };
  card.addEventListener('click', shown);
  card.addEventListener('keydown', shown);
  const from = document.createElement('a'); from.className = 'rvf'; from.href = '#l' + d.L;
  from.textContent = '第' + d.L + '課で読む';
  from.addEventListener('click', () => { pendingFocus = d.id; });
  box.append(card, ask, from);
  if(focus) card.focus({ preventScroll: true });
}
function endReview(box, sum){
  const p = reviewPlan(), said = RV.said;
  sum.textContent = '';
  const m = document.createElement('p'); m.className = 'rvm';
  const next = M.lessons.find(l => !done[l.L]);
  m.textContent = !p.pool.length ? 'まだ終えた課がありませんの。課の最後の「この課を終えましたわ」を押すと、その課の文がここに出ますわ。'
    : (said ? said + '枚、おつかれさまでしたの。' : '') + (p.queue.length ? 'まだ続きがありますわ。' : 'きょうの復習はおしまいですの。');
  box.appendChild(m);
  const go = (label, fn) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'rvmore'; b.textContent = label; b.addEventListener('click', fn); box.appendChild(b); };
  if(p.queue.length) go('次の' + Math.min(ROUND, p.queue.length) + '枚へ', () => { RV = null; renderReview(true); });
  else if(p.fresh.length) go('新しい文をあと' + Math.min(NEW_A_DAY, p.fresh.length) + '枚足す', () => { store.set('rvn', [today(), NEW_A_DAY]); RV = null; renderReview(true); });
  if(next){ const a = document.createElement('a'); a.className = 'rvf'; a.href = '#l' + next.L; a.textContent = '第' + next.L + '課へ進む'; box.appendChild(a); }
}
// ---- Explanations read aloud: an example box reads its sentence, a word or phrase in the text reads itself ----
// No buttons are added. A bare ending ("-க்கு"), a stem shown with a hyphen and a lone vowel sign are not words: they stay silent.
const voiceFor = lang => lang === C.code ? 'main' : A && lang === A.code ? 'alt' : XL && lang === XL.code ? 'extra' : null;
async function say(el, parts){
  for(let i = 0; i < parts.length; i++){
    const p = speak(parts[i][0], parts[i][1]);
    const t = token;
    el.classList.add(el.classList.contains('ex') ? 'on' : 'say1');
    const ok = await p;
    if(t !== token) return;
    if(!ok) break;
  }
  el.classList.remove('on', 'say1');
}
function sayExample(ex, node){
  const at = s => node && node.closest && node.closest(s);
  const main = ex.querySelector('.ed[lang="' + C.code + '"]'), other = ex.querySelector('.ep2 .ed'), line = ex.querySelector('.ea [lang]');
  if(at('.ea') && line) return say(ex, [[line.textContent, 'alt']]);
  if(at('.ep2') && other) return say(ex, [[other.textContent, 'alt']]);
  if(!main) return;
  say(ex, !other || at('.ep') || document.body.classList.contains('hpb') ? [[main.textContent, 'main']] : [[main.textContent, 'main'], [other.textContent, 'alt']]);
}
// The word or phrase under a tap, as { el, text, which }, or null when there is nothing to read.
function wordAt(node){
  const dv = node.closest('.dv'), it = node.closest('i[lang]');
  if(!dv) return it && voiceFor(it.lang) ? { el: it, text: it.textContent, which: voiceFor(it.lang) } : null;
  const el = dv.closest('.ph') || dv;
  const bits = [...(el === dv ? [dv] : el.querySelectorAll('.dv'))].map(x => x.querySelector('.db0'));
  const next = el.nextSibling;
  if(bits.some(b => /^(-|\p{M}+$)/u.test(b.textContent)) || (next && next.nodeType === 3 && /^[-‐]/.test(next.data))) return null;
  const which = voiceFor(bits[0].lang);
  return which ? { el, text: bits.map(b => b.textContent).join(' '), which } : null;
}
const selecting = () => { const sel = window.getSelection ? window.getSelection() : null; return !!(sel && !sel.isCollapsed && String(sel).trim()); };
document.querySelectorAll('.exp, .hero').forEach(root => {
  root.querySelectorAll('.ex').forEach(ex => { ex.tabIndex = 0; ex.setAttribute('role', 'button'); });
  root.addEventListener('click', e => {
    const n = e.target;
    if(!n.closest || n.closest('a, button, summary, .xte') || selecting()) return;
    const ex = n.closest('.ex');
    // In an example box only the note below the sentence holds separate words; everything else reads the sentence.
    const w = ex && !n.closest('.en') ? null : wordAt(n);
    if(w) say(w.el, [[w.text, w.which]]);
    else if(ex) sayExample(ex, n);
  });
  root.addEventListener('keydown', e => {
    if((e.key === 'Enter' || e.key === ' ') && e.target.classList && e.target.classList.contains('ex')){ e.preventDefault(); sayExample(e.target, e.target); }
  });
});
// A heading of the explanation can lead to its block of cards (content.py go()): only the card side moves.
document.querySelectorAll('.exp .jp').forEach(b => b.addEventListener('click', () => {
  if(cur === null) return;
  if(mode === 'read'){ mode = 'split'; applyMode(); }
  const pane = $('l' + cur).querySelector('.prc'), h = pane.querySelector('.phd[data-p="' + b.dataset.p + '"]');
  if(h) pane.scrollTop += h.getBoundingClientRect().top - pane.getBoundingClientRect().top - 8;
}));
function applyMode(){
  document.body.dataset.mode = mode;
  document.body.dataset.fs = fs;
  document.querySelectorAll('.fs button').forEach(b => b.classList.toggle('on', b.dataset.fs === fs));
  document.querySelectorAll('.mode button').forEach(b => b.classList.toggle('on', b.dataset.mode === mode));
}
function refreshToc(){
  document.querySelectorAll('.ti').forEach(a => a.classList.toggle('done', !!done[a.dataset.l]));
  document.querySelectorAll('.done').forEach(b => {
    const on = !!done[b.dataset.l];
    b.classList.toggle('on', on);
    b.textContent = on ? '終えましたわ ✓（押すと取り消し）' : 'この課を終えましたわ';
  });
  document.querySelectorAll('nav.lessons a').forEach(a => a.classList.toggle('done', !!done[a.dataset.l]));
  $('prog').textContent = '（完了 ' + M.lessons.filter(l => done[l.L]).length + '／' + M.lessons.length + '）';
  const next = M.lessons.find(l => !done[l.L]);
  const box = $('nextBox'); box.replaceChildren();
  const a = document.createElement('a');
  if(next){
    a.href = '#l' + next.L;
    a.innerHTML = '<span class="nk">今日の課</span>';
    const s = document.createElement('span'); s.className = 'nt';
    s.textContent = '第' + next.L + '課　' + next.title.replace(/<[^>]+>/g, '');
    a.appendChild(s);
    const n = document.createElement('span'); n.className = 'nm';
    const nw = next.words || 0;
    n.textContent = (nw && nw === next.count ? '単語' + nw + '語' : '例文' + (next.count - nw) + '文') + '　→';
    a.appendChild(n);
  }else{
    a.href = '#l' + M.lessons[M.lessons.length - 1].L; a.textContent = '全' + M.lessons.length + '課を終えましたわ。おめでとうございます！ 好きな課から復習いたしましょう。';
  }
  box.appendChild(a);
  reviewCount();
}
function route(){
  writePos();
  const h = location.hash.slice(1);
  stop();
  let target = 'toc';
  const m = /^l(\d+)$/.exec(h);
  if(m && $('l' + m[1])) target = Number(m[1]);
  const f = /^find(?:-l(\d+))?$/.exec(h);
  if(f){ target = 'find'; if(f[1] !== undefined){ $('fl').value = f[1]; $('fq').value = ''; } }
  if(h === 'review') target = 'review';
  cur = typeof target === 'number' ? target : null;
  $('toc').hidden = target !== 'toc';
  $('find').hidden = target !== 'find';
  $('review').hidden = target !== 'review';
  if(target === 'find') renderFind();
  if(target === 'review'){ RV = null; renderReview(); }
  if(target === 'toc') reviewCount();
  document.querySelectorAll('.lesson').forEach(s => s.hidden = String(s.dataset.l) !== String(target));
  document.querySelectorAll('nav.lessons a').forEach(a => a.classList.toggle('cur', a.dataset.l === String(target)));
  const pill = document.querySelector('nav.lessons a.cur');
  const nav = document.querySelector('nav.lessons');
  if(pill && nav) nav.scrollLeft = pill.offsetLeft - nav.clientWidth / 2 + pill.offsetWidth / 2;
  document.body.classList.toggle('inlesson', target !== 'toc');  // the large title is shown on the contents page only
  if(cur !== null){ renderCards(cur); store.set('last', cur); }
  restorePos();
}
// Where the learner was in each lesson: both panes (split view) and the page (read/cards view).
function restorePos(){
  const sec = cur === null ? null : $('l' + cur);
  const p = (cur !== null && pos[cur]) || {};
  if(sec){
    sec.querySelector('.exp').scrollTop = p.e || 0;
    sec.querySelector('.prc').scrollTop = p.c || 0;
  }
  window.scrollTo(0, p.w || 0);
}
let saveTimer = 0;
function writePos(){
  clearTimeout(saveTimer);
  const sec = cur === null ? null : $('l' + cur);
  if(!sec || sec.hidden) return;
  pos[cur] = { e: Math.round(sec.querySelector('.exp').scrollTop), c: Math.round(sec.querySelector('.prc').scrollTop), w: Math.round(window.scrollY) };
  store.set('pos', pos);
}
function savePos(){ clearTimeout(saveTimer); saveTimer = setTimeout(writePos, 250); }
document.querySelectorAll('.pane').forEach(p => p.addEventListener('scroll', savePos, { passive: true }));
window.addEventListener('scroll', savePos, { passive: true });
window.addEventListener('pagehide', writePos);
document.querySelectorAll('.lesson').forEach(sec => {
  sec.querySelectorAll('.mode button').forEach(b => b.addEventListener('click', () => { mode = b.dataset.mode; store.set('mode', mode); applyMode(); }));
  sec.querySelectorAll('.fs button').forEach(b => b.addEventListener('click', () => { fs = b.dataset.fs; store.set('fs2', fs); applyMode(); }));
});
document.querySelectorAll('.done').forEach(b => b.addEventListener('click', () => {
  const L = b.dataset.l;
  if(done[L]) delete done[L]; else done[L] = 1;
  store.set('done', done); refreshToc();
}));
[['optJa', 'hja'], ['optGl', 'hgl'], ['optKa', 'hka'], ['optRo', 'hro'], ['optMc', 'hmc'], ['optAlt', 'halt'], ['optPb', 'hpb']].forEach(([id, cls]) => {
  const box = $(id); if(!box) return;
  box.checked = store.get(id, true);
  document.body.classList.toggle(cls, !box.checked);
  box.addEventListener('change', () => { document.body.classList.toggle(cls, !box.checked); store.set(id, box.checked); });
});
{
  const rv = $('optRv');
  rv.checked = store.get('optRv', false);
  document.body.classList.toggle('recall', rv.checked);
  rv.addEventListener('change', () => {
    document.body.classList.toggle('recall', rv.checked); store.set('optRv', rv.checked);
    document.querySelectorAll('.cd2.open').forEach(e => e.classList.remove('open'));
  });
}
{
  const ab = $('optAltFb');
  if(ab){ ab.checked = altFb; ab.addEventListener('change', () => { altFb = ab.checked; store.set('altFb', altFb); updVoice(); }); }
}
{
  const hb = $('optHi');
  if(hb){ hb.checked = hiFallback; hb.addEventListener('change', () => { hiFallback = hb.checked; store.set('hiFallback', hiFallback); updVoice(); }); }
}
// Bonus boxes: the extra language's line reads itself in that language's voice; without one, the box says so.
document.querySelectorAll('.xte').forEach(el => {
  const go = async () => {
    const box = el.closest('.xb'), msg = box && box.querySelector('.xs');
    if('speechSynthesis' in window) updVoice();
    if(!voice3){
      if(msg){ msg.textContent = 'この端末では' + XL.label + 'の声が見つかりませんでしたの。' + (XL.voice.hint || ''); msg.hidden = false; }
      return;
    }
    if(msg) msg.hidden = true;
    const ed = el.querySelector('.ed');
    const p = speak(ed ? ed.textContent : '', 'extra');
    const t = token;
    el.classList.add('on');
    await p;
    if(t === token) el.classList.remove('on');
  };
  el.addEventListener('click', go);
  el.addEventListener('keydown', e => { if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); go(); } });
});
$('fq').addEventListener('input', renderFind);
$('fl').addEventListener('change', renderFind);
// PC: ← → move between lessons (not while typing).
document.addEventListener('keydown', e => {
  if(cur === null || e.altKey || e.ctrlKey || e.metaKey || /^(INPUT|SELECT|TEXTAREA)$/.test((e.target.tagName || ''))) return;
  if(e.key === 'ArrowRight' && $('l' + (cur + 1))) location.hash = '#l' + (cur + 1);
  if(e.key === 'ArrowLeft' && cur > 0) location.hash = '#l' + (cur - 1);
});
window.addEventListener('hashchange', route);
{
  // Opening the course without a lesson in the address resumes the last lesson.
  const last = store.get('last', null);
  if(!location.hash && last !== null && $('l' + last)) history.replaceState(null, '', '#l' + last);
}
applyMode(); refreshToc(); route();
fetch('cards.json?v=' + DATA_VERSION).then(r => { if(!r.ok) throw new Error(r.status); return r.json(); })
  .then(d => { DATA = d; INDEX = null; if(cur !== null){ renderCards(cur); restorePos(); } if(!$('find').hidden) renderFind(); if(!$('review').hidden){ RV = null; renderReview(); } reviewCount(); })
  .catch(() => { document.querySelectorAll('.list').forEach(l => { l.textContent = '例文を読み込めませんでしたの。ページを開き直してくださいませ。'; }); });
}
