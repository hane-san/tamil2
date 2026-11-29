{
const M = window.META;
const DATA_VERSION = '__DATA_VERSION__';
const C = M.cfg, V = C.voice, FB = V.fallback || null;
const $ = id => document.getElementById(id);
const store = {
  get(k, d){ try{ const v = localStorage.getItem(C.storagePrefix + k); return v === null ? d : JSON.parse(v); }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem(C.storagePrefix + k, JSON.stringify(v)); }catch(e){} }
};
let DATA = [], cur = null, token = 0, voice = null;
let mode = store.get('mode', 'split');
let fs = store.get('fs2', 's');
let hiFallback = store.get('hiFallback', !!(FB && FB.defaultOn));
let done = store.get('done', {});
let pos = store.get('pos', {});
try{ localStorage.setItem('tamil2-launcher-last-v1', C.code); }catch(e){}

function pickVoice(){
  if(!('speechSynthesis' in window)) return null;
  const vs = speechSynthesis.getVoices();
  const norm = v => (v.lang || '').toLowerCase().replace('_', '-');
  const own = vs.find(v => V.codes.includes(norm(v))) || vs.find(v => norm(v).startsWith(V.prefix)) || vs.find(v => new RegExp(V.nameRe, 'i').test(v.name));
  if(own) return own;
  if(!FB || !hiFallback) return null;
  return vs.find(v => FB.codes.includes(norm(v))) || vs.find(v => norm(v).startsWith(FB.prefix)) || null;
}
function isOwnVoice(v){ return !!v && ((v.lang || '').toLowerCase().replace('_', '-').startsWith(V.prefix) || new RegExp(V.nameRe, 'i').test(v.name)); }
function status(){
  const s = $('status');
  s.textContent = !voice ? 'この端末では' + C.label + 'の音声が見つかりませんでしたの。カードは読めますけれど、読み上げはできませんわ。'
    : isOwnVoice(voice) ? '音声：' + voice.name
    : C.label + 'の声がないので、' + (FB ? FB.label : '') + 'の声（' + voice.name + '）で代わりに読んでいますの。文字は同じですけれど、発音は近似ですわ。';
  s.classList.toggle('warn', !voice || !isOwnVoice(voice));
}
function updVoice(){ voice = pickVoice(); status(); }
if('speechSynthesis' in window){
  updVoice();
  try{ speechSynthesis.addEventListener('voiceschanged', updVoice); }catch(e){ speechSynthesis.onvoiceschanged = updVoice; }
}else{ status(); }

function speak(text){
  return new Promise(res => {
    if(!voice) updVoice();
    if(!voice){ flashWarn(); res(false); return; }
    try{
      if(speechSynthesis.speaking || speechSynthesis.pending) speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text.replace(/\u0301/g, ''));
      u.voice = voice; u.lang = voice.lang;
      u.onend = () => res(true); u.onerror = () => res(false);
      speechSynthesis.speak(u);
    }catch(e){ res(false); }
  });
}
function flashWarn(){
  const sec = cur === null ? null : $('l' + cur);
  if(!sec) return;
  const t = sec.querySelector('.ptitle');
  t.textContent = 'この端末では' + C.label + 'の音声が見つかりませんでしたの（目次ページに詳細）。';
  t.hidden = false; t.classList.add('warn');
}
function unmark(){ document.querySelectorAll('.cd2.on').forEach(e => e.classList.remove('on')); }
function stop(){
  token++;
  try{ if('speechSynthesis' in window) speechSynthesis.cancel(); }catch(e){}
  unmark();
}
async function one(el){
  // Recall mode: the first tap reveals the sentence (and reads it), like turning a flashcard.
  if(document.body.classList.contains('recall')) el.classList.add('open');
  stop(); const t = token;
  el.classList.add('on');
  await speak(el.dataset.t);
  if(t === token) el.classList.remove('on');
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
    s.className = 'chip' + (c.new ? ' new' : '') + (c.alt ? ' alt' : '');
    const lemma = document.createElement('span'); lemma.className = 'lm'; lemma.lang = C.code; lemma.textContent = c.lemma;
    const form = document.createElement('span'); form.className = 'fm'; form.lang = C.code;
    if(C.dir) form.dir = C.dir;
    form.append(c.stem);
    const end = document.createElement('b'); end.className = 'end'; end.textContent = c.end;
    form.appendChild(end);
    const tag = document.createElement('span'); tag.className = 'tg'; tag.textContent = c.tag + (c.alt ? '・語幹変化' : '');
    s.append(lemma, ' → ', form, tag);
    box.appendChild(s);
  }
  return box;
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
      const h = document.createElement('div'); h.className = 'phd';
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
    const el = document.createElement('article');
    el.className = 'cd2'; el.tabIndex = 0; el.setAttribute('role', 'button');
    el.dataset.t = d.t; el.setAttribute('aria-label', d.id + 'を読み上げる');
    add(el, 'no', d.id);
    add(el, 'tx', d.t, C.code, C.dir); add(el, 'ro', d.r, C.code + '-Latn'); add(el, 'ka', d.k); add(el, 'ja', d.j);
    if(d.m) el.appendChild(chips(d.m));
    add(el, 'gl', d.g);
    el.addEventListener('click', () => one(el));
    el.addEventListener('keydown', e => { if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); one(el); } });
    list.appendChild(el);
  }
}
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
    n.textContent = '例文' + next.count + '文　→';
    a.appendChild(n);
  }else{
    a.href = '#l' + M.lessons[M.lessons.length - 1].L; a.textContent = '全' + M.lessons.length + '課を終えましたわ。おめでとうございます！ 好きな課から復習いたしましょう。';
  }
  box.appendChild(a);
}
function route(){
  writePos();
  const h = location.hash.slice(1);
  stop();
  let target = 'toc';
  const m = /^l(\d+)$/.exec(h);
  if(m && $('l' + m[1])) target = Number(m[1]);
  cur = target === 'toc' ? null : target;
  $('toc').hidden = target !== 'toc';
  document.querySelectorAll('.lesson').forEach(s => s.hidden = String(s.dataset.l) !== String(target));
  document.querySelectorAll('nav.lessons a').forEach(a => a.classList.toggle('cur', a.dataset.l === String(target)));
  const pill = document.querySelector('nav.lessons a.cur');
  const nav = document.querySelector('nav.lessons');
  if(pill && nav) nav.scrollLeft = pill.offsetLeft - nav.clientWidth / 2 + pill.offsetWidth / 2;
  document.body.classList.toggle('inlesson', target !== 'toc');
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
[['optJa', 'hja'], ['optGl', 'hgl'], ['optKa', 'hka'], ['optRo', 'hro'], ['optMc', 'hmc']].forEach(([id, cls]) => {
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
  const hb = $('optHi');
  if(hb){ hb.checked = hiFallback; hb.addEventListener('change', () => { hiFallback = hb.checked; store.set('hiFallback', hiFallback); updVoice(); }); }
}
window.addEventListener('hashchange', route);
{
  // Opening the course without a lesson in the address resumes the last lesson.
  const last = store.get('last', null);
  if(!location.hash && last !== null && $('l' + last)) history.replaceState(null, '', '#l' + last);
}
applyMode(); refreshToc(); route();
fetch('cards.json?v=' + DATA_VERSION).then(r => { if(!r.ok) throw new Error(r.status); return r.json(); })
  .then(d => { DATA = d; if(cur !== null){ renderCards(cur); restorePos(); } })
  .catch(() => { document.querySelectorAll('.list').forEach(l => { l.textContent = '例文を読み込めませんでしたの。ページを開き直してくださいませ。'; }); });
}
