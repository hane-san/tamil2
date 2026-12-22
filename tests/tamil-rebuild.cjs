// Tamil grammar course, 16-lesson order (2026-12-19, TAMIL_COURSE_AUDIT.md §11).
// - every sentence sits at or after the lesson that teaches all of its grammar (grammar.py), and so does every
//   sentence an explanation quotes;
// - the person-ending tables show only the columns and rows opened so far;
// - each lesson links the song rules that point at it;
// - the learning record moves once from the 19-lesson prefix (tagr:) to tagr2: without touching the old keys.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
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
// The 427 sentences taken over from the textbook are frozen: script, readings, translation and gloss. Sentences added
// later (2026-12-22, TAMIL_COURSE_AUDIT.md §15) carry an "ad-" source and are counted apart from them.
const audited = sentences.filter(it => !it.src.startsWith("ad-")), added = sentences.filter(it => it.src.startsWith("ad-"));
assert(audited.length === 427 && new Set(sentences.map(it => it.target)).size === sentences.length, "all 427 audited sentences must stay, and no sentence may appear twice");
// Sorted by code point, not by UTF-16 unit or locale, to match the frozen digest.
const row = it => ["target", "roman", "structuredRoman", "katakana", "ja", "gloss"].map(k => it[k]).join("\t");
const digest = crypto.createHash("sha256").update(audited.map(row).sort((a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b))).join("\n")).digest("hex");
assert(digest === "28f5a9ee462279ef12cff955504be613b6fcd9949b75857487f39e8784212a45", `the 427 audited sentences must not change in any layer; got ${digest}`);

// 1b. Added sentences: every word is a form the 427 sentences use or one registered in add_words.tsv with its evidence,
//     with the same reading everywhere (also in the Tamil–Telugu course's own register).
const tsv = rel => read(rel).split("\n").filter(l => l.trim() && !l.startsWith("#")).map(l => l.split("\t"));
const bare = s => s.replace(/[?!,.？！、。]/g, "").split(/\s+/).filter(Boolean);
const addWords = new Map(tsv("tools/tamil/add_words.tsv").map(c => [c[0], c])), addRows = tsv("tools/tamil/additions.tsv");
assert(added.length === addRows.length && added.length > 0 && addRows.every(([id, ta, ja]) => added.some(it => it.src === id && it.target === ta && it.ja === ja)), "every row of additions.tsv must be a card, with its own translation");
const reading = new Map(audited.flatMap(it => bare(it.target).map((w, i) => [w, [bare(it.roman)[i], bare(it.katakana)[i]]])));
for (const [w, c] of addWords) {
  assert(c.length === 6 && /[FSNPR]/.test(c[5]), `add_words.tsv: ${w} must state its evidence`);
  assert(!reading.has(w), `add_words.tsv: ${w} is already a form of the 427 sentences`);
}
for (const [w, , src, pr, kana] of tsv("tools/tamil-telugu/ta_words.tsv")) if (src === "Q" && addWords.has(w)) assert(addWords.get(w)[2] === pr && addWords.get(w)[3] === kana, `${w} must have one reading in both Tamil courses`);
for (const it of added) bare(it.target).forEach((w, i) => {
  const [pr, kana] = reading.get(w) || (addWords.has(w) ? addWords.get(w).slice(2, 4) : []);
  assert(pr && bare(it.roman)[i] === pr && bare(it.katakana)[i] === kana, `${it.src}: ${w} must be a registered form with its registered reading`);
});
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
assert(placed.length === sentences.length, `grammar.py must classify all sentences; got ${placed.length}`);
for (const [t, L, unlock, unitL, same] of placed) {
  assert(unlock <= L, `${t}: placed in lesson ${L} before its grammar (lesson ${unlock})`);
  assert(unitL === L, `${t}: its unit must belong to lesson ${L}`);
  assert(same, `${t}: items.json tags must equal grammar.py`);
}

// 2b. Inside a lesson the cards follow the explanation: every sentence sits in the last block whose form it uses
// (grammar.py BLOCKS), so no block uses a form of a later block, and a block runs from short to long.
const blocks = py(`
import json, sys
sys.path.insert(0, "tools/tamil")
import grammar as G
out = []
for it in json.load(open("tools/tamil/items.json", encoding="utf-8")):
    if it.get("word"): continue
    L = it["set"] // 10 - 1
    out.append([it["target"], L, it["set"] % 10, it["setTitle"], list(G.block(L, it["tags"], it["structuredRoman"]))])
print(json.dumps({"placed": out, "titles": {L: [t for t, _ in b] for L, b in G.BLOCKS.items()}}))`) || { placed: [], titles: {} };
for (const [t, L, part, title, [i, name]] of blocks.placed) assert(part === i + 1 && title === name, `${t}: lesson ${L} block ${part}「${title}」 must be ${i + 1}「${name}」`);
for (let L = 1; L <= 15; L++) {
  const inL = cards.filter(c => c.L === L), titles = blocks.titles[L] || [];
  assert(titles.length >= 2 && titles.length <= 9, `lesson ${L} must be divided into 2 to 9 blocks`);
  assert(JSON.stringify([...new Set(inL.map(c => c.p))]) === JSON.stringify(titles.map((_, i) => i + 1)), `lesson ${L}: the cards must run through its ${titles.length} blocks in order`);
  inL.forEach((c, i) => { if (i && inL[i - 1].p === c.p) assert(inL[i - 1].t.split(" ").length <= c.t.split(" ").length, `lesson ${L}: ${c.t} is shorter than the card before it`); });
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

// 3b. The headings of a lesson lead to its blocks in order, and every block is reached from a heading.
for (const sec of doc.querySelectorAll("section.lesson")) {
  const L = Number(sec.dataset.l), n = (blocks.titles[L] || []).length, reached = new Set();
  let last = 0;
  for (const b of sec.querySelectorAll(".exp .jp")) {
    const [, from, to] = b.textContent.match(/練習(\d+)(?:〜(\d+))?/) || [];
    assert(Number(from) === Number(b.dataset.p) && Number(from) >= last, `lesson ${L}: ${b.textContent} must follow the order of the cards`);
    last = Number(from);
    for (let i = Number(from); i <= Number(to || from); i++) reached.add(i);
  }
  assert(reached.size === n, `lesson ${L}: the headings must reach all ${n} blocks; got ${[...reached]}`);
}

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

// 7. Bonus boxes 「テルグ語だと」 (course.json extra): one closed box in each of lessons 1–15, this lesson's own
//    sentences only, Telugu lines taken unchanged from the Tamil–Telugu course, and no Telugu anywhere else.
const TE = /[\u0C00-\u0C7F]/;
const ttItems = new Map(JSON.parse(read("tools/tamil-telugu/items.json")).map(it => [it.target, it.pair]));
const ttLesson = new Map(JSON.parse(read("tamil-telugu/cards.json")).map(c => [c.t, c.L]));
const ttLessons = new Set(ttLesson.values());
assert(cfg.extra && cfg.extra.code === "te" && cfg.extra.voice && cfg.extra.voice.codes.includes("te-in"), "course.json must declare Telugu as the extra language with its own voice");
let boxRows = 0;
for (const sec of doc.querySelectorAll("section.lesson")) {
  const L = Number(sec.dataset.l);
  const boxes = sec.querySelectorAll("details.xb");
  assert(boxes.length === (L === 0 ? 0 : 1), `lesson ${L} must have ${L === 0 ? "no" : "one"} Telugu bonus box; got ${boxes.length}`);
  if (!boxes.length) continue;
  const box = boxes[0];
  assert(!box.open && box.querySelector("summary")?.textContent.trim() === cfg.extra.boxTitle, `lesson ${L}: the box starts closed under its title`);
  const rows = box.querySelectorAll(".xp");
  assert(rows.length >= 2 && rows.length <= 3, `lesson ${L}: the box holds two or three pairs; got ${rows.length}`);
  const tt = new Set();
  for (const row of rows) {
    boxRows += 1;
    const ta = row.querySelector(".ex .ed")?.textContent.trim();
    const te = row.querySelector(".xte .ed[lang=te]");
    assert(ta && lessonOf.get(ta) === L, `lesson ${L}: the box may only use this lesson's sentences; got ${ta} (lesson ${lessonOf.get(ta)})`);
    const pair = ttItems.get(ta);
    assert(pair && te, `lesson ${L}: ${ta} must have its pair in the Tamil–Telugu course`);
    if (!pair || !te) continue;
    tt.add(ttLesson.get(ta));
    const xte = te.closest(".xte");
    assert(te.textContent.trim() === pair.target && xte.querySelector(".er")?.textContent.trim() === pair.roman && xte.querySelector(".ek")?.textContent.trim() === pair.katakana,
      `lesson ${L}: the Telugu line for ${ta} must be the pair course's own (script, roman, kana)`);
    assert(xte.getAttribute("role") === "button" && xte.getAttribute("tabindex") === "0", `lesson ${L}: the Telugu line is a button`);
  }
  // The check status is said once in the table of contents (§8), not in every box.
  const st = box.querySelector(".xst");
  assert(!/確認待ち|確認済み|機械検査/.test(box.textContent), `lesson ${L}: the box carries no status line of its own`);
  const link = st && st.querySelector('a[href^="../tamil-telugu/"]');
  const n = link ? Number((link.getAttribute("href").match(/#l(\d+)$/) || [])[1]) : NaN;
  assert(link && link.getAttribute("href") === `../tamil-telugu/?v=${cfg.launcherVersion}#l${n}` && ttLessons.has(n) && tt.has(n),
    `lesson ${L}: the box links a Tamil–Telugu lesson that holds one of its sentences; got ${link && link.getAttribute("href")}`);
  assert(box.querySelector(".xs[hidden]"), `lesson ${L}: the no-voice message starts hidden`);
}
assert(boxRows >= 30, `the bonus boxes must hold the pairs; got ${boxRows}`);
// Telugu stays inside the boxes: not in the cards, the word list, the lesson titles or any attribute.
assert(!cards.some(c => TE.test(JSON.stringify(c))) && !items.some(it => TE.test(JSON.stringify(it))), "the Tamil cards and items must hold no Telugu");
const outside = [...doc.querySelectorAll("section.lesson *")].filter(el => !el.closest("details.xb") && !el.children.length && TE.test(el.textContent));
assert(outside.length === 0, `Telugu may appear only inside the bonus boxes; found ${outside.slice(0, 3).map(e => e.textContent).join(" | ")}`);
assert(![...doc.querySelectorAll("*")].some(el => [...el.attributes].some(a => TE.test(a.value))), "no attribute may carry Telugu script (the romaniser would break it)");
for (const c of ["nepali", "russian", "indonesian", "tamil-telugu"]) {
  const other = read(`${c}/index.html`);
  assert(!/class="xb"|class="xte"/.test(other), `${c} must not get bonus boxes`);
  assert(!JSON.parse(read(`tools/${c}/course.json`)).extra, `${c} has no extra language`);
}

// 8. Notes about checking (machine-checked, awaiting a native check) appear once, in the table of contents,
//    never in the lesson explanations. Same for the Tamil–Telugu course, which shares the sentences.
const META = /確認待ち|要確認|確認済み|機械検査|監査|確かめていない|確かめが済|ネイティブ|427文|追加分/;
for (const [course, page] of [["tamil", doc], ["tamil-telugu", new JSDOM(read("tamil-telugu/index.html")).window.document]]) {
  const conf = JSON.parse(read(`tools/${course}/course.json`));
  const about = page.querySelector("#toc .note.about");
  assert(about && about.textContent.includes("ネイティブ確認待ち") && about.textContent.includes(conf.about), `${course}: the table of contents states the check status once`);
  assert(!/ネイティブ確認済み/.test(page.body.textContent), `${course}: nothing may claim a native check`);
  for (const sec of page.querySelectorAll("section.lesson")) {
    const m = sec.querySelector(".pane.exp").textContent.match(META);
    assert(!m, `${course} lesson ${sec.dataset.l}: the explanation must not carry notes about checking ("${m && m[0]}")`);
  }
}

// 6. Learning record: copied once from tagr: to tagr2:, old keys untouched.
function boot(storage, voices = [], spoken = []) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const d = new JSDOM(html, { url: "https://tamil2.local/tamil/", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, v);
    w.HTMLElement.prototype.scrollIntoView = function () {};
    w.scrollTo = () => {};
    w.matchMedia = () => ({ matches: false });
    w.fetch = async () => ({ ok: true, json: async () => cards });
    w.speechSynthesis = { getVoices: () => voices, speak(u) { spoken.push(u); setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, speaking: false, pending: false, addEventListener() {} };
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
  const addedIn = L => added.filter(it => it.set.toString().slice(0, -1) - 1 === L).length; // added sentences had no former lesson
  assert(MG.lessons.every((src, L) => Object.values(src).reduce((a, b) => a + b, 0) === (byL.get(L) || []).length - addedIn(L)), "migrate.json must count every card of each new lesson that a former lesson had");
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
  // 7b. Tapping a Telugu line reads it in a Telugu voice only; with no Telugu voice the box says so and stays silent.
  const taV = { lang: "ta-IN", name: "Tamil" }, teV = { lang: "te-IN", name: "Telugu" };
  let spoken = [];
  a = boot({}, [taV, teV], spoken);
  await wait(50);
  const xte = a.w.document.querySelector("#l2 .xte");
  xte.dispatchEvent(new a.w.MouseEvent("click", { bubbles: true }));
  await wait(250);
  assert(spoken.length === 1 && spoken[0].text === xte.querySelector(".ed").textContent && spoken[0].voice === teV && spoken[0].lang === "te-IN",
    `a Telugu line must be read once in the Telugu voice; got ${spoken.map(u => `${u.text}/${u.lang}`).join(", ")}`);
  assert(a.w.document.querySelector("#l2 .xs").hidden, "with a Telugu voice the box shows no warning");
  const before = spoken.length;
  xte.dispatchEvent(new a.w.KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  await wait(250);
  assert(spoken.length === before + 1 && spoken.at(-1).lang === "te-IN", "Enter on a Telugu line reads it as well");
  assert(a.errors.length === 0, `the page must run the boxes without errors: ${a.errors.join(" | ")}`);
  spoken = [];
  a = boot({}, [taV], spoken);
  await wait(50);
  a.w.document.querySelector("#l2 .xte").dispatchEvent(new a.w.MouseEvent("click", { bubbles: true }));
  await wait(250);
  const xs = a.w.document.querySelector("#l2 .xs");
  assert(spoken.length === 0, "without a Telugu voice nothing is read (never in the Tamil voice)");
  assert(!xs.hidden && xs.textContent.includes("テルグ語の声が見つかりませんでした") && xs.textContent.includes(cfg.extra.voice.hint), "without a Telugu voice the box says so, with the hint");
  if (failures.length) { console.error(failures.slice(0, 30).join("\n")); console.error(`Tamil rebuild validation failed: ${failures.length} of ${assertions}`); process.exit(1); }
  console.log(`Tamil 16-lesson course passed: ${assertions} assertions — placement, quotes, person tables, song links, record migration, Telugu bonus boxes`);
})();
