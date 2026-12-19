// Nepali grammar course, 16-lesson order (2026-12-19, NEPALI_COURSE_AUDIT.md).
// - the 600 published sentences stay unchanged (source.json), each at or after the lesson that teaches all of its
//   grammar (grammar.py), and so does every sentence an explanation quotes;
// - lesson 0 holds word cards whose reading comes from the sentences;
// - the person tables show only the columns and rows opened so far;
// - no notes about checking in the explanations; the check status is stated once in the contents;
// - the learning record moves once from the 15-lesson prefix (ne600:) to ne2: without touching the old keys.
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { JSDOM, VirtualConsole } = require("jsdom");

const root = path.resolve(__dirname, "..");
const failures = [];
let assertions = 0;
function assert(condition, message) { assertions += 1; if (!condition) failures.push(message); }
const read = rel => fs.readFileSync(path.join(root, rel), "utf8");
const py = code => {
  const run = spawnSync("python3", ["-c", code], { cwd: root, encoding: "utf8" });
  assert(run.status === 0, `python must run: ${run.stderr}`);
  return run.status === 0 ? JSON.parse(run.stdout) : null;
};
const strip = s => s.replace(/[।?!,.？！、。]/gu, "").split(/\s+/u).filter(Boolean);

const cfg = JSON.parse(read("tools/nepali/course.json"));
const cards = JSON.parse(read("nepali/cards.json"));
const items = JSON.parse(read("tools/nepali/items.json"));
const source = JSON.parse(read("tools/nepali/source.json"));
const MG = JSON.parse(read("tools/nepali/migrate.json"));
const html = read("nepali/index.html");

// 0. items.json and migrate.json are the output of make_items.py (never edited by hand).
{
  const run = spawnSync("python3", ["tools/nepali/make_items.py", "--check"], { cwd: root, encoding: "utf8" });
  assert(run.status === 0, `tools/nepali/items.json and migrate.json must equal the output of make_items.py: ${run.stdout}${run.stderr}`);
}

// 1. Sixteen lessons: lesson 0 holds the word cards, lessons 1–15 at least twenty sentences each.
const byL = new Map();
for (const c of cards) byL.set(c.L, (byL.get(c.L) || []).concat(c));
assert([...byL.keys()].sort((a, b) => a - b).join() === [...Array(16).keys()].join(), "the Nepali course must have lessons 0–15");
for (let L = 1; L <= 15; L++) assert((byL.get(L) || []).length >= 20, `lesson ${L} must hold at least 20 sentences; got ${(byL.get(L) || []).length}`);
const words = items.filter(it => it.word);
const sentences = items.filter(it => !it.word);
assert(source.length === 600 && sentences.length === 600, "all 600 published sentences must stay");
// The published layers are unchanged: script, romanisation, kana, translation and gloss, sentence by sentence.
const srcByNo = new Map(source.map(e => [e.no, e]));
assert(new Set(sentences.map(it => it.no)).size === 600, "each published sentence must appear once");
for (const it of sentences) {
  const e = srcByNo.get(it.no);
  assert(e && ["target", "roman", "katakana", "ja", "gloss"].every(k => e[k] === it[k]), `sentence ${it.no} must keep its published layers`);
}
assert(words.length === 13 && words.length === (byL.get(0) || []).length && words.every(it => it.set === 11), "lesson 0 must hold exactly the 13 word cards");
for (const w of words) {
  const it = sentences.find(s => strip(s.target).includes(w.target));
  assert(it && !/\s/.test(w.target), `word card ${w.target} must be a single word that the sentences use`);
  if (it) {
    const i = strip(it.target).indexOf(w.target);
    assert(strip(it.roman)[i] === w.roman && strip(it.katakana)[i] === w.katakana, `word card ${w.target} must keep the reading it has in the sentences`);
    assert(sentences.some(s => s.gloss.split("｜").some(p => p.startsWith(w.roman + " " + w.ja))), `word card ${w.target}: its meaning must start a gloss meaning of that word`);
  }
}
assert(cfg.storagePrefix === "ne2:" && cfg.migrate === "migrate.json", "the rebuilt course must use its own storage prefix and migrate from the former one");

// 2. No sentence comes before its grammar: recompute every sentence's grammar items with grammar.py.
const placed = py(`
import json, sys
sys.path.insert(0, "tools/nepali")
import grammar as G
out = []
for it in json.load(open("tools/nepali/items.json", encoding="utf-8")):
    if it.get("word"): continue
    tags = G.tag_sentence(it["roman"])
    L, unit = G.lesson_of(tags)
    out.append([it["no"], it["set"] // 10 - 1, L, G.UNIT_LESSON[it["unit"]], sorted(tags) == sorted(it["tags"]), unit == it["unit"]])
print(json.dumps(out))`) || [];
assert(placed.length === 600, `grammar.py must classify all sentences; got ${placed.length}`);
for (const [no, L, need, unitL, sameTags, sameUnit] of placed) {
  assert(need <= L, `sentence ${no}: placed in lesson ${L} before its grammar (lesson ${need})`);
  assert(unitL === L && sameUnit, `sentence ${no}: its unit must belong to lesson ${L}`);
  assert(sameTags, `sentence ${no}: items.json tags must equal grammar.py`);
}
// Every verb-like word is known to the tagger (a new form cannot slip in untagged).
const leaks = py(`
import json, sys
sys.path.insert(0, "tools/nepali")
import grammar as G
known = set().union(*[g for g, _ in G.TABLE]) | G.INF | G.PLAIN
out = sorted({w for it in json.load(open("tools/nepali/source.json", encoding="utf-8")) for w in G.words(it["roman"])
              if G.VERBISH.search(w) and w not in known and not w.endswith(("dai", "eko")) and w != "huncha"})
print(json.dumps(out))`) || ["?"];
assert(leaks.length === 0, `grammar.py must know every verb-like word: ${leaks.join(", ")}`);

// 3. The explanations quote only sentences of the same or an earlier lesson; each lesson opens with its core.
const doc = new JSDOM(html).window.document;
const lessonOf = new Map(cards.map(c => [c.t, c.L]));
let quoted = 0;
for (const sec of doc.querySelectorAll("section.lesson")) {
  const L = Number(sec.dataset.l);
  for (const ed of sec.querySelectorAll(".ex .ed")) {
    const t = ed.textContent.trim();
    quoted += 1;
    assert(lessonOf.has(t), `lesson ${L} quotes a sentence that is not a card: ${t}`);
    assert(lessonOf.get(t) <= L, `lesson ${L} quotes a sentence from lesson ${lessonOf.get(t)}: ${t}`);
  }
  assert(sec.querySelector(".core") && sec.querySelectorAll(".keep li").length === 3, `lesson ${L} must open with its core and three take-away points`);
}
assert(quoted >= 200, `the explanations must quote the sentences; got ${quoted}`);

// 4. Person tables open column by column and row by row (हुँ/छु … and खानु 'eat').
const tablesOf = (L, re) => [...doc.querySelectorAll(`#l${L} .pdg`)].filter(t => re.test(t.querySelector("thead").textContent));
const expectCop = { 1: [["＝です"], 2], 2: [["＝です", "いる・ある"], 2], 3: [["＝です", "いる・ある"], 4], 6: [["＝です", "いる・ある", "だった・いた"], 4], 9: [["＝です", "いる・ある", "だった・いた"], 5], 10: [["＝です", "いる・ある", "だった・いた"], 6] };
for (const [L, [cols, rows]] of Object.entries(expectCop)) {
  const t = tablesOf(L, /＝です/);
  assert(t.length === 1, `lesson ${L} must have one table of です・いる; got ${t.length}`);
  if (!t.length) continue;
  const head = [...t[0].querySelectorAll("thead th")].slice(1).map(th => th.textContent.trim());
  assert(head.join("|") === cols.join("|"), `lesson ${L} table columns: ${head.join("|")}`);
  assert(t[0].querySelectorAll("tbody tr").length === rows, `lesson ${L} table must have ${rows} rows`);
}
const expectVerb = { 5: [["食べる", "食べない"], 2], 6: [["食べる", "食べない", "食べた"], 2], 9: [["食べる", "食べない", "食べた"], 3], 10: [["食べる", "食べない", "食べた", "食べて"], 4], 11: [["食べる", "食べない", "食べた", "食べて"], 4] };
for (const [L, [cols, rows]] of Object.entries(expectVerb)) {
  const t = tablesOf(L, /食べる/);
  assert(t.length === 1, `lesson ${L} must have one table of 食べる; got ${t.length}`);
  if (!t.length) continue;
  const head = [...t[0].querySelectorAll("thead th")].slice(1).map(th => th.textContent.trim());
  assert(head.join("|") === cols.join("|"), `lesson ${L} verb table columns: ${head.join("|")}`);
  assert(t[0].querySelectorAll("tbody tr").length === rows, `lesson ${L} verb table must have ${rows} rows`);
}
for (const L of [1, 2, 3, 4]) assert(tablesOf(L, /食べる/).length === 0, `lesson ${L} must not show verb endings yet`);
// A form is shown only from the lesson that teaches it: the honorific past (खानुभयो) waits for lesson 11.
assert(!/खानुभयो/.test(doc.querySelector("#l10 .pane.exp").textContent) && /खानुभयो/.test(doc.querySelector("#l11 .pane.exp").textContent), "the honorific past must appear from lesson 11");

// 5. Notes about checking appear once, in the table of contents, never in the lesson explanations.
const META = /確認待ち|要確認|確認済み|機械検査|監査|確かめていない|確かめが済|ネイティブ|600文/;
{
  const about = doc.querySelector("#toc .note.about");
  assert(about && about.textContent.includes("ネイティブ") && about.textContent.includes(cfg.about), "the table of contents states the check status once");
  assert(!/ネイティブ確認済み/.test(doc.body.textContent), "nothing may claim a native check");
  for (const sec of doc.querySelectorAll("section.lesson")) {
    const m = sec.querySelector(".pane.exp").textContent.match(META);
    assert(!m, `lesson ${sec.dataset.l}: the explanation must not carry notes about checking ("${m && m[0]}")`);
  }
}

// 6. Learning record: copied once from ne600: to ne2:, old keys untouched.
function boot(storage) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const d = new JSDOM(html, { url: "https://tamil2.local/nepali/", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, v);
    w.HTMLElement.prototype.scrollIntoView = function () {};
    w.scrollTo = () => {};
    w.matchMedia = () => ({ matches: false });
    w.fetch = async () => ({ ok: true, json: async () => cards });
    w.speechSynthesis = { getVoices: () => [], speak() {}, cancel() {}, speaking: false, pending: false, addEventListener() {} };
    w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  } });
  return { w: d.window, errors };
}
const wait = ms => new Promise(r => setTimeout(r, ms));
const expectDone = oldDone => {
  const nd = {};
  MG.lessons.forEach((src, L) => {
    let all = 0, got = 0;
    for (const [o, n] of Object.entries(src)) { all += n; if (oldDone[o]) got += n; }
    if (all && got * 3 >= all * 2) nd[L] = 1;
  });
  return nd;
};
(async () => {
  assert(MG.from === "ne600:" && MG.lessons.length === 16, "migrate.json must map the 15-lesson record onto 16 lessons");
  assert(MG.lessons.every((src, L) => Object.values(src).reduce((a, b) => a + b, 0) === (byL.get(L) || []).length), "migrate.json must count every card of each new lesson");
  assert(Object.keys(MG.last).length === 15 && MG.last["0"] === 0, "every former lesson must have a new place to resume");
  const oldDone = { 0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1 };
  const old = { "ne600:done": JSON.stringify(oldDone), "ne600:last": "5", "ne600:mode": '"read"', "ne600:fs2": '"m"', "ne600:hiFallback": "false", "ne600:pos": '{"3":5}' };
  let a = boot(old);
  await wait(50);
  let ls = a.w.localStorage;
  assert(a.w.document.querySelectorAll(".lesson").length === 16, "the Nepali page must have 16 lessons");
  assert(JSON.stringify(JSON.parse(ls.getItem("ne2:done"))) === JSON.stringify(expectDone(oldDone)), `a new lesson is done when two thirds of its sentences were done before; got ${ls.getItem("ne2:done")}`);
  assert(Object.keys(expectDone(oldDone)).length > 0 && !expectDone(oldDone)[15], "the fixture must mark some, not all, new lessons");
  assert(ls.getItem("ne2:last") === String(MG.last["5"]), "the last lesson must move to the lesson that took most of its sentences");
  assert(ls.getItem("ne2:mode") === '"read"' && ls.getItem("ne2:fs2") === '"m"' && ls.getItem("ne2:hiFallback") === "false", "preferences must carry over");
  assert(ls.getItem("ne2:pos") === null, "reading positions belong to the old order and must not carry over");
  assert(ls.getItem("ne2:migrated") === "1", "the move must be recorded once");
  for (const [k, v] of Object.entries(old)) assert(ls.getItem(k) === v, `the former key ${k} must stay untouched`);
  assert(a.errors.length === 0, `the Nepali page must boot without errors: ${a.errors.join(" | ")}`);
  // Once moved, later visits never copy again.
  a = boot({ ...old, "ne600:done": JSON.stringify({ 7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 13: 1, 14: 1 }), "ne2:migrated": "1", "ne2:done": '{"1":1}', "ne2:mode": '"cards"' });
  await wait(50);
  ls = a.w.localStorage;
  assert(ls.getItem("ne2:done") === '{"1":1}' && ls.getItem("ne2:mode") === '"cards"', "the record must move only once");
  // A first visit with no former record just sets the flag; an unreadable former record breaks nothing.
  a = boot({});
  await wait(50);
  assert(a.w.localStorage.getItem("ne2:migrated") === "1" && a.w.localStorage.getItem("ne2:done") === null, "a new learner starts empty");
  // The first lesson holds word cards, and the contents say so (not "例文13文").
  const next = a.w.document.querySelector("#nextBox .nm");
  assert(next && next.textContent.startsWith("単語13語"), `the next-lesson box must count lesson 0 in words; got ${next && next.textContent}`);
  a = boot({ "ne600:done": "{broken" });
  await wait(50);
  assert(a.w.localStorage.getItem("ne600:done") === "{broken" && a.errors.length === 0, "an unreadable former record must stay as it is and not break the page");

  if (failures.length) { console.error(failures.slice(0, 40).join("\n")); console.error(`Nepali rebuild validation failed: ${failures.length} of ${assertions}`); process.exit(1); }
  console.log(`Nepali 16-lesson rebuild validation passed: ${assertions} assertions`);
})();
