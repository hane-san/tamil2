// The learner's tools shared by every grammar course (tools/course-engine):
// 1. explanations read aloud: an example box reads its sentence, a word reads itself, endings stay silent,
//    each language uses its own voice and no other language stands in for it;
// 2. headings lead to their block of cards ("→練習N");
// 3. #review: sentences of finished lessons only, translation first, spaced over days, records keyed by the sentence;
// 4. the romanisation is drawn with a font that has the macron vowels as single glyphs.
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM, VirtualConsole } = require("jsdom");

const root = path.resolve(__dirname, "..");
const failures = [];
let assertions = 0;
function assert(condition, message) { assertions += 1; if (!condition) failures.push(message); }
const read = rel => fs.readFileSync(path.join(root, rel), "utf8");
const wait = ms => new Promise(r => setTimeout(r, ms));
const DAY = 86400000;
// Waits for a state instead of a fixed time, so a busy machine cannot fail the test.
async function until(fn, what) {
  for (let i = 0; i < 1000; i++) { if (fn()) return true; await wait(10); }
  throw new Error(`timed out: ${what}`);
}

const courses = fs.readdirSync(path.join(root, "tools"))
  .filter(d => fs.existsSync(path.join(root, "tools", d, "course.json")))
  .map(d => ({ name: d, cfg: JSON.parse(read(`tools/${d}/course.json`)) }));

async function boot(cfg, hash, storage, langs) {
  const errors = [], vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const cards = JSON.parse(read(`${cfg.outDir}/cards.json`));
  const dom = new JSDOM(read(`${cfg.outDir}/index.html`), { url: `https://tamil2.local/course/${hash}`, runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(cfg.storagePrefix + k, JSON.stringify(v));
    w.HTMLElement.prototype.scrollIntoView = function () {};
    w.scrollTo = () => {};
    w.matchMedia = () => ({ matches: false });
    w.fetch = async () => ({ ok: true, json: async () => cards });
    w.__spoken = []; w.__shift = 0;
    const D = w.Date;
    w.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + w.__shift); } };
    w.speechSynthesis = { getVoices: () => langs.map(lang => ({ lang, name: lang })), cancel() {}, speaking: false, pending: false, addEventListener() {},
      speak(u) { w.__spoken.push([u.voice ? u.voice.lang : u.lang, u.text]); setTimeout(() => { if (u.onstart) u.onstart({}); if (u.onend) u.onend({}); }, 1); } };
    w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  } });
  const w = dom.window, d = w.document;
  await until(() => d.getElementById("rvc").textContent !== "" && (hash !== "#review" || d.querySelector("#rvbox > *")), `${cfg.outDir} loads its cards`);
  return { dom, w, d, cards, errors };
}
// What a tap makes the voice say. Speech ends by itself; "quiet" is 60 ms without a new utterance.
const spokenBy = async (w, act) => { w.__spoken.length = 0; act(); for (let n = -1; n !== w.__spoken.length;) { n = w.__spoken.length; await wait(60); } return w.__spoken.map(([l, t]) => [l.slice(0, 2), t]); };
const click = el => el.dispatchEvent(new el.ownerDocument.defaultView.MouseEvent("click", { bubbles: true, cancelable: true }));
const clean = s => s.replace(/\u0301/g, "");   // stress marks are not sent to the voice

async function check({ name, cfg }) {
  const tag = `[${name}]`, pre = cfg.storagePrefix;
  const main = cfg.code, alt = cfg.pair ? cfg.pair.code : cfg.alt ? cfg.alt.code : null;
  const all = [main, alt].filter(Boolean).map(l => `${l}-XX`);

  // ---- 1. Explanations read aloud
  {
    const { dom, w, d, errors } = await boot(cfg, "#l1", {}, all);
    const boxes = [...d.querySelectorAll(".exp .ex")];
    assert(boxes.length >= 10 && boxes.every(e => e.tabIndex === 0 && e.getAttribute("role") === "button"), `${tag} every example in the explanations can be tapped and focused`);
    assert(!d.querySelector(".prc .jp, .cd2 button"), `${tag} the card side gets no buttons`);
    const ex = boxes[0], own = clean(ex.querySelector(`.ed[lang="${main}"]`).textContent);
    let got = await spokenBy(w, () => click(ex.querySelector(".ej") || ex));
    assert(got.length && got[0][0] === main && got[0][1] === own, `${tag} tapping an example box reads its sentence: ${JSON.stringify(got)}`);
    if (cfg.pair) {
      const other = ex.querySelector(".ep2 .ed");
      assert(got.length === 2 && got[1][0] === alt && got[1][1] === other.textContent, `${tag} tapping the shared part of a pair reads both languages: ${JSON.stringify(got)}`);
      got = await spokenBy(w, () => click(other));
      assert(got.length === 1 && got[0][0] === alt, `${tag} tapping one language of a pair reads that language only: ${JSON.stringify(got)}`);
    }
    got = await spokenBy(w, () => ex.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true })));
    assert(got.length && got[0][1] === own, `${tag} Enter on an example box reads it`);
    await until(() => !d.querySelector(".ex.on, .say1"), `${tag} the reading mark goes away at the end`);

    const words = [...d.querySelectorAll(".exp p .dv, .exp td .dv")].filter(e => !e.closest(".ex, .xb, a"));
    const isEnd = e => /^-/.test(e.textContent), lone = e => /^\p{M}+$/u.test(e.querySelector(".db0").textContent);
    const word = words.find(e => !isEnd(e) && !e.closest(".ph") && e.querySelector(".db0").lang === main && !(e.nextSibling && /^[-‐]/.test(e.nextSibling.textContent)));
    got = await spokenBy(w, () => click(word));
    assert(got.length === 1 && got[0][0] === main && got[0][1] === clean(word.querySelector(".db0").textContent), `${tag} tapping a word in the text reads the word: ${JSON.stringify(got)}`);
    const phrase = [...d.querySelectorAll(".exp td .ph, .exp p .ph")].find(e => !e.closest(".ex, .xb, a") && ![...e.querySelectorAll(".db0")].some(b => /^-/.test(b.textContent)));
    if (phrase) {
      got = await spokenBy(w, () => click(phrase.querySelector(".dv")));
      assert(got.length === 1 && got[0][1] === clean([...phrase.querySelectorAll(".db0")].map(b => b.textContent).join(" ")), `${tag} tapping a phrase reads the whole phrase: ${JSON.stringify(got)}`);
    }
    for (const silent of [words.find(isEnd), words.find(lone)].filter(Boolean)) {
      got = await spokenBy(w, () => click(silent));
      assert(got.length === 0, `${tag} an ending or a lone vowel sign is not read: ${silent.textContent} ${JSON.stringify(got)}`);
    }
    if (cfg.alt) {
      const it = d.querySelector(`.exp i[lang="${alt}"]`);
      if (it) { got = await spokenBy(w, () => click(it)); assert(got.length === 1 && got[0][0] === alt, `${tag} a ${cfg.alt.label} word is read by its own voice: ${JSON.stringify(got)}`); }
    }

    // ---- 2. Headings lead to a block of cards in the same lesson
    for (const b of d.querySelectorAll(".exp .jp")) {
      const L = Number(b.closest(".lesson").dataset.l);
      assert(b.closest("h3") && w.META.lessons.find(l => l.L === L).parts.some(p => p.p === Number(b.dataset.p)), `${tag} lesson ${L}: ${b.textContent} must lead to one of its blocks`);
    }
    assert(errors.length === 0, `${tag} no script errors: ${errors.join(" / ")}`);
    dom.window.close();
  }

  // No voice at all: nothing is read and the learner is told why, also outside the card pane.
  {
    const { dom, w, d } = await boot(cfg, "#l1", { sub: 0 }, ["xx-XX"]);
    const got = await spokenBy(w, () => click(d.querySelector(".exp .ex")));
    assert(got.length === 0 && !d.getElementById("say").hidden && /音声が見つかりません/.test(d.getElementById("say").textContent), `${tag} without a voice the tap explains instead of speaking: ${JSON.stringify(got)}`);
    dom.window.close();
  }

  // ---- 3. Review
  {
    const { dom, w, d } = await boot(cfg, "#review", {}, all);
    assert(!d.getElementById("review").hidden && d.getElementById("toc").hidden, `${tag} #review opens the review page`);
    assert(!d.querySelector("#rvbox .cd2") && /まだ終えた課がありません/.test(d.getElementById("rvbox").textContent), `${tag} nothing is reviewed before a lesson is finished`);
    dom.window.close();
  }
  {
    const { dom, w, d, cards, errors } = await boot(cfg, "#review", { done: { 2: 1 } }, all);
    const pool = cards.filter(c => c.L === 2).map(c => c.t);
    const store = k => JSON.parse(w.localStorage.getItem(pre + k) || "null");
    const card = () => d.querySelector("#rvbox .cd2"), ask = () => d.querySelector("#rvbox .rvb");
    const answer = async ok => { const t = card().dataset.t; click(card()); assert(!ask().hidden, `${tag} the answer opens the two buttons`); click(ask().querySelector(ok ? ".yes" : ".no")); return t; };
    assert(d.getElementById("rvsum").textContent === "残り 10枚", `${tag} a first day offers ten new sentences: ${d.getElementById("rvsum").textContent}`);
    assert(!card().classList.contains("open") && ask().hidden, `${tag} the review shows the translation first and asks only after the answer`);
    const heard = await spokenBy(w, () => click(card()));
    assert(heard.length >= 1 && heard[0][1] === clean(card().dataset.t) && card().classList.contains("open") && !ask().hidden, `${tag} the first tap reveals, reads and then asks: ${JSON.stringify(heard)}`);
    const missed = await answer(false);
    const seen = [missed];
    for (let i = 0; i < 9; i++) seen.push(await answer(true));
    assert(new Set(seen).size === 10 && seen.every(t => pool.includes(t)), `${tag} only sentences of finished lessons are reviewed`);
    assert(card() && card().dataset.t === missed, `${tag} a missed sentence comes back at the end of the round`);
    await answer(true);
    assert(!card() && /きょうの復習はおしまい/.test(d.getElementById("rvbox").textContent), `${tag} the round ends`);
    const rec = store("rv");
    assert(Object.keys(rec).length === 10 && Object.keys(rec).every(k => /^[0-9a-z]+$/.test(k)), `${tag} ten records, keyed by the sentence and not by the card number`);
    assert(new Set(Object.values(rec).map(r => r[1])).size === 1, `${tag} new sentences are all due the next day`);

    // The next days: due sentences come first, a success widens the gap and a miss starts again.
    const reopen = async days => { w.__shift = days * DAY; w.location.hash = "#toc"; await until(() => !d.getElementById("toc").hidden, "the contents page"); w.location.hash = "#review"; await until(() => !d.getElementById("review").hidden, "the review page"); };
    await reopen(1);
    const n = Math.min(20, 10 + Math.min(10, pool.length - 10));
    assert(d.getElementById("rvsum").textContent === `残り ${n}枚`, `${tag} the next day brings the ten due and up to ten new ones: ${d.getElementById("rvsum").textContent}`);
    assert(seen.includes(card().dataset.t), `${tag} due sentences come before new ones`);
    const before = store("rv"), first = await answer(true), second = await answer(false);
    const after = store("rv"), changed = Object.keys(after).filter(k => String(after[k]) !== String(before[k]));
    const [won, lost] = changed.map(k => after[k]).sort((a, b) => b[0] - a[0]);
    assert(first !== second && won[0] === 1 && lost[0] === 0 && won[1] - lost[1] === 2, `${tag} "言えた" waits 3 days, "まだ" one day: ${JSON.stringify([won, lost])}`);
    await reopen(2);
    assert(d.getElementById("rvsum").textContent !== "" && card().dataset.t !== first, `${tag} a sentence waiting for its day is not shown early`);
    assert(errors.length === 0, `${tag} no script errors in the review: ${errors.join(" / ")}`);
    dom.window.close();
  }

  // ---- 4. The romanisation font
  {
    const html = read(`${cfg.outDir}/index.html`);
    assert(/family=Noto\+Sans:wght/.test(html), `${tag} the page loads Noto Sans for the romanisation`);
    assert(!/(?<!"Noto Sans",)"Noto Sans JP"/.test(html), `${tag} Noto Sans comes before Noto Sans JP (which has no single glyph for ā, ī, ō)`);
  }
}

(async () => {
  await Promise.all(courses.map(check));
  // Every heading link that is meant to exist does: these courses mark every block that has its own heading.
  for (const name of ["tamil", "nepali"]) {
    const html = read(`${name}/index.html`);
    assert((html.match(/class="jp"/g) || []).length >= 30, `[${name}] the headings must lead to their cards`);
  }
  if (failures.length) { console.error(failures.slice(0, 40).join("\n")); console.error(`${failures.length} failure(s) / ${assertions} assertions`); process.exit(1); }
  console.log(`learner tools passed: ${courses.length} courses, ${assertions} assertions — spoken explanations, heading links, spaced review, romanisation font`);
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
