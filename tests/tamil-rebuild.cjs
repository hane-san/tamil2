// Tamil grammar course, 16-lesson order (2026-12-19, TAMIL_COURSE_AUDIT.md §11).
// - every sentence sits at or after the lesson that teaches all of its grammar (grammar.py), and so does every
//   sentence an explanation quotes;
// - the person-ending tables show only the columns and rows opened so far;
// - each lesson links the song rules that point at it;
// - the learning record moves once from the 19-lesson prefix (tagr:) to tagr2: without touching the old keys.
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

const cfg = JSON.parse(read("tools/tamil/course.json"));
const cards = JSON.parse(read("tamil/cards.json"));
const items = JSON.parse(read("tools/tamil/items.json"));
const MG = JSON.parse(read("tools/tamil/migrate.json"));
const html = read("tamil/index.html");

// 1. Sixteen lessons: lesson 0 holds the word cards, lessons 1–15 at least eight sentences each.
const byL = new Map();
for (const c of cards) byL.set(c.L, (byL.get(c.L) || []).concat(c));
assert([...byL.keys()].sort((a, b) => a - b).join() === [...Array(16).keys()].join(), "the Tamil course must have lessons 0–15");
for (let L = 1; L <= 15; L++) assert((byL.get(L) || []).length >= 8, `lesson ${L} must hold at least 8 sentences; got ${(byL.get(L) || []).length}`);
const words = items.filter(it => it.word);
const sentences = items.filter(it => !it.word);
assert(sentences.length === 427 && new Set(sentences.map(it => it.target)).size === 427, "all 427 audited sentences must stay, once each");
assert(words.length === (byL.get(0) || []).length && words.every(it => it.set === 11), "lesson 0 must hold exactly the word cards");
const sentenceWords = new Set(sentences.flatMap(it => it.target.replace(/[?!,.？！、。]/g, "").split(/\s+/)));
for (const w of words) {
  assert(!/\s/.test(w.target) && sentenceWords.has(w.target), `word card ${w.target} must be a single word that the sentences use`);
  const it = sentences.find(s => s.target.replace(/[?!,.]/g, "").split(/\s+/).includes(w.target));
  if (it) {
    const i = it.target.replace(/[?!,.]/g, "").split(/\s+/).indexOf(w.target);
    assert(it.roman.replace(/[?!,.]/g, "").split(/\s+/)[i] === w.roman && it.katakana.replace(/[？！、。?!,.]/g, "").split(/\s+/)[i] === w.katakana, `word card ${w.target} must keep the reading it has in the sentences`);
  }
}
assert(cfg.storagePrefix === "tagr2:" && cfg.migrate === "migrate.json", "the rebuilt course must use its own storage prefix and migrate from the former one");

// 2. No sentence comes before its grammar: recompute every sentence's grammar items with grammar.py.
const placed = py(`
import json, sys
sys.path.insert(0, "tools/tamil")
import grammar as G
out = []
for it in json.load(open("tools/tamil/items.json", encoding="utf-8")):
    if it.get("word"): continue
    tags = sorted(G.tag_sentence(it["target"], it["structuredRoman"], it["ja"]))
    out.append([it["target"], it["set"] // 10 - 1, G.unlock_lesson(set(tags)), G.UNIT_LESSON[it["unit"]], tags == it["tags"]])
print(json.dumps(out))`) || [];
assert(placed.length === 427, `grammar.py must classify all sentences; got ${placed.length}`);
for (const [t, L, unlock, unitL, same] of placed) {
  assert(unlock <= L, `${t}: placed in lesson ${L} before its grammar (lesson ${unlock})`);
  assert(unitL === L, `${t}: its unit must belong to lesson ${L}`);
  assert(same, `${t}: items.json tags must equal grammar.py`);
}

// 3. The explanations quote only sentences of the same or an earlier lesson.
const dom = new JSDOM(html);
const doc = dom.window.document;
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

// 4. Person-ending tables: only the columns and rows opened so far (pō 'go').
const expectCols = { 6: ["現在"], 7: ["現在", "過去"], 8: ["現在", "過去", "未来"], 9: ["現在", "過去", "未来"], 10: ["現在", "過去", "未来"], 11: ["現在", "過去", "未来"], 15: ["現在", "過去", "未来"] };
const expectRows = { 6: 1, 7: 1, 8: 2, 9: 4, 10: 5, 11: 9, 15: 9 };
for (const L of Object.keys(expectCols).map(Number)) {
  const tables = [...doc.querySelectorAll(`#l${L} .pdg`)].filter(t => /நான்/.test(t.querySelector("tbody tr th, tbody tr td")?.textContent || ""));
  assert(tables.length === 1, `lesson ${L} must have one person-ending table; got ${tables.length}`);
  if (!tables.length) continue;
  const head = [...tables[0].querySelectorAll("thead th")].slice(1).map(th => th.textContent.trim());
  assert(expectCols[L].every((c, i) => head[i] && head[i].startsWith(c)) && head.length === expectCols[L].length + (L >= 8 ? 1 : 0), `lesson ${L} person table columns: ${head.join("|")}`);
  assert(tables[0].querySelectorAll("tbody tr").length === expectRows[L], `lesson ${L} person table must have ${expectRows[L]} rows`);
}
for (const L of [1, 2, 3, 4, 5]) assert(![...doc.querySelectorAll(`#l${L} .pdg`)].some(t => /போறேன்/.test(t.textContent)), `lesson ${L} must not show the person endings yet`);

// 5. Song rules link from the lessons they point at.
const rules = py(`
import importlib.util, json
spec = importlib.util.spec_from_file_location("r", "tools/songs/rules_spec.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(json.dumps([[r["id"], r["ch"] if isinstance(r["ch"], list) else [r["ch"]]] for r in m.RULES]))`) || [];
assert(rules.length >= 20, "the song rules must load");
for (const [id, chs] of rules) for (const L of chs) {
  assert(Number.isInteger(L) && L >= 0 && L <= 15, `song rule ${id} must point at a lesson 0–15`);
  assert(doc.querySelector(`#l${L} a[href="../songs/rules.html#r-${id}"]`), `lesson ${L} must link the song rule ${id}`);
}

// 6. Learning record: copied once from tagr: to tagr2:, old keys untouched.
function boot(storage) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const d = new JSDOM(html, { url: "https://tamil2.local/tamil/", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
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
  assert(MG.from === "tagr:" && MG.lessons.length === 16, "migrate.json must map the 19-lesson record onto 16 lessons");
  assert(MG.lessons.every((src, L) => Object.values(src).reduce((a, b) => a + b, 0) === (byL.get(L) || []).length), "migrate.json must count every card of each new lesson");
  const oldDone = { 0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1 };
  const old = { "tagr:done": JSON.stringify(oldDone), "tagr:last": "7", "tagr:mode": '"read"', "tagr:fs2": '"m"', "tagr:pos": '{"3":5}' };
  let a = boot(old);
  await wait(50);
  let ls = a.w.localStorage;
  assert(a.w.document.querySelectorAll(".lesson").length === 16, "the Tamil page must have 16 lessons");
  assert(JSON.stringify(JSON.parse(ls.getItem("tagr2:done"))) === JSON.stringify(expectDone(oldDone)), `a new lesson is done when two thirds of its sentences were done before; got ${ls.getItem("tagr2:done")}`);
  assert(Object.keys(expectDone(oldDone)).length > 0 && !expectDone(oldDone)[15], "the fixture must mark some, not all, new lessons");
  assert(ls.getItem("tagr2:last") === String(MG.last["7"]), "the last lesson must move to the lesson that took most of its sentences");
  assert(ls.getItem("tagr2:mode") === '"read"' && ls.getItem("tagr2:fs2") === '"m"', "preferences must carry over");
  assert(ls.getItem("tagr2:pos") === null, "reading positions belong to the old order and must not carry over");
  assert(ls.getItem("tagr2:migrated") === "1", "the move must be recorded once");
  for (const [k, v] of Object.entries(old)) assert(ls.getItem(k) === v, `the former key ${k} must stay untouched`);
  assert(a.errors.length === 0, `the Tamil page must boot without errors: ${a.errors.join(" | ")}`);
  // Once moved, later visits never copy again, and choices made in the new order win.
  a = boot({ ...old, "tagr:done": JSON.stringify({ 9: 1, 10: 1, 11: 1, 12: 1, 13: 1, 14: 1, 15: 1, 16: 1, 17: 1, 18: 1 }), "tagr2:migrated": "1", "tagr2:done": '{"1":1}', "tagr2:mode": '"cards"' });
  await wait(50);
  ls = a.w.localStorage;
  assert(ls.getItem("tagr2:done") === '{"1":1}' && ls.getItem("tagr2:mode") === '"cards"', "the record must move only once");
  // A first visit with no former record just sets the flag; an unreadable former record breaks nothing.
  a = boot({});
  await wait(50);
  assert(a.w.localStorage.getItem("tagr2:migrated") === "1" && a.w.localStorage.getItem("tagr2:done") === null, "a new learner starts empty");
  a = boot({ "tagr:done": "{broken" });
  await wait(50);
  assert(a.w.localStorage.getItem("tagr:done") === "{broken" && a.errors.length === 0, "an unreadable former record must stay as it is and not break the page");
  if (failures.length) { console.error(failures.slice(0, 30).join("\n")); console.error(`Tamil rebuild validation failed: ${failures.length} of ${assertions}`); process.exit(1); }
  console.log(`Tamil 16-lesson course passed: ${assertions} assertions — placement, quotes, person tables, song links, record migration`);
})();
