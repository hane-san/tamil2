const fs = require("node:fs");
const path = require("node:path");
const { JSDOM, VirtualConsole } = require("jsdom");

const root = path.resolve(__dirname, "..");
const failures = [];
let assertions = 0;
const VERSION = "20261129-01";
const NE_VERSION = "20261219-01"; // Nepali cards.json data version
const CACHE_VERSION = "20261222-02"; // bump with every runtime change, even when no data changes
function assert(condition, message) { assertions += 1; if (!condition) failures.push(message); }
const read = rel => fs.readFileSync(path.join(root, rel), "utf8");

// 1. Launcher: one tap to either language, no automatic redirect.
const launcher = read("index.html");
assert(launcher.includes('href="songs/?v=20261017-01"'), "launcher must link to the Tamil song library");
assert(launcher.includes(`href="tamil/?v=${VERSION}"`) && launcher.includes('data-course="tagr2:"'), "launcher must link to the Tamil grammar course");
assert(!launcher.includes('href="textbook.html"'), "the former textbook is reached through the grammar course, not a separate link");
assert(launcher.includes(`href="nepali/?v=${VERSION}"`) && launcher.includes('data-course="ne2:"'), "launcher must link to the Nepali course");
assert(!/http-equiv="refresh"/i.test(launcher), "launcher must not auto-redirect with meta refresh");
assert(!/location\.replace/.test(launcher), "launcher must not auto-redirect with location.replace");
assert(launcher.includes(`manifest-v50.webmanifest?v=${VERSION}`), "launcher must use manifest v50");

// 1b. "Continue" button: shown only after a choice, one tap to the last place, never opens by itself.
{
  const bootLauncher = storage => {
    const dom = new JSDOM(launcher, { url: "https://tamil2.local/", runScripts: "dangerously", beforeParse(w) {
      for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, v);
    } });
    return dom.window;
  };
  let w = bootLauncher({});
  assert(w.document.getElementById("cont").hidden, "continue button must stay hidden before any choice");
  w = bootLauncher({ "tamil2-launcher-last-v1": "ne", "ne2:last": "3" });
  let cont = w.document.getElementById("cont");
  assert(!cont.hidden && cont.getAttribute("href") === `nepali/?v=${VERSION}#l3` && cont.textContent.includes("ネパール語") && cont.textContent.includes("第3課"), "continue button must open the last Nepali lesson");
  assert(w.location.href === "https://tamil2.local/", "launcher must not navigate by itself");
  w = bootLauncher({ "tamil2-launcher-last-v1": "ne" });
  cont = w.document.getElementById("cont");
  assert(!cont.hidden && cont.getAttribute("href") === `nepali/?v=${VERSION}`, "continue button without a stored lesson must open the course");
  w = bootLauncher({ "tamil2-launcher-last-v1": "ru", "ru600:last": "12" });
  cont = w.document.getElementById("cont");
  assert(!cont.hidden && cont.getAttribute("href") === `russian/?v=${VERSION}#l12` && cont.textContent.includes("ロシア語") && cont.textContent.includes("第12課"), "continue button must open the last Russian lesson");
  w = bootLauncher({ "tamil2-launcher-last-v1": "ta" });
  assert(w.document.getElementById("cont").getAttribute("href") === "songs/?v=20261017-01", "continue button must open the Tamil songs");
  // The Tamil card splits into songs and grammar; both are one tap from the launcher.
  const ways = [...w.document.querySelectorAll('.lang.ta .way')].map(a => a.getAttribute("href"));
  assert(ways.join() === `songs/?v=20261017-01,tamil/?v=${VERSION}`, "the Tamil card must offer songs and grammar");
  w = bootLauncher({ "tamil2-launcher-last-v1": "tg", "tagr:last": "5" });
  // A lesson number stored under the 19-lesson prefix (tagr:) points at a different lesson in the 16-lesson
  // order, so the launcher does not reuse it; the course page migrates it on first open (tests/tamil-rebuild.cjs).
  assert(w.document.getElementById("cont").getAttribute("href") === `tamil/?v=${VERSION}`, "an old-order Tamil lesson number must not be offered as the new lesson");
  w = bootLauncher({ "tamil2-launcher-last-v1": "tg", "tagr2:last": "5" });
  cont = w.document.getElementById("cont");
  assert(!cont.hidden && cont.getAttribute("href") === `tamil/?v=${VERSION}#l5` && cont.textContent.includes("文法から学ぶ") && cont.textContent.includes("第5課"), "continue button must open the last Tamil grammar lesson");
  // Someone who last chose the former textbook continues in the grammar course.
  w = bootLauncher({ "tamil2-launcher-last-v1": "tb" });
  cont = w.document.getElementById("cont");
  assert(!cont.hidden && cont.getAttribute("href") === `tamil/?v=${VERSION}` && cont.textContent.includes("文法から学ぶ"), "a remembered textbook choice must continue in the grammar course");
  const ne = w.document.querySelector('.lang[data-lang="ne"]');
  ne.addEventListener("click", e => e.preventDefault());
  ne.click();
  assert(w.localStorage.getItem("tamil2-launcher-last-v1") === "ne", "choosing a language must remember it");
  // The launcher (the app's start page) registers the offline worker over http(s) only.
  const registered = [];
  const bootWithWorker = url => new JSDOM(launcher, { url, runScripts: "dangerously", beforeParse(win) {
    Object.defineProperty(win.navigator, "serviceWorker", { value: { register: (src) => { registered.push([url, src]); return Promise.resolve(); } } });
  } });
  bootWithWorker("https://tamil2.local/");
  bootWithWorker("file:///tamil2/index.html");
  assert(registered.length === 1 && registered[0][1] === "sw.js" && registered[0][0].startsWith("https:"), "the launcher must register sw.js over http(s) and not from file://");
}

// 2. Manifest and wiring.
const manifest = JSON.parse(read("manifest-v50.webmanifest"));
assert(manifest.start_url === `./?v=${VERSION}`, "manifest v50 must start at the launcher");
assert(manifest.scope === "./", "manifest scope must stay ./");
assert(read("songs/index.html").includes(`../manifest-v50.webmanifest?v=${VERSION}`), "song library must use manifest v50");
assert(read("songs/index.html").includes(`href="../?v=${VERSION}"`), "song library must link back to the launcher");
assert(read("textbook.html").includes("manifest-v50.webmanifest"), "the former textbook address must use manifest v50");
// 2a. The former textbook address forwards each old chapter link to the lesson that now holds it.
{
  const { spawnSync } = require("node:child_process");
  // Each old chapter opens the lesson that now holds most of its sentences (make_items.py --chapters).
  const run = spawnSync("python3", ["tools/tamil/make_items.py", "--chapters"], { cwd: root, encoding: "utf8" });
  assert(run.status === 0, `make_items.py --chapters must run: ${run.stderr}`);
  const chapters = run.status === 0 ? JSON.parse(run.stdout) : {};
  const lessonOf = key => (Object.prototype.hasOwnProperty.call(chapters, key) ? chapters[key] : -1);
  const forward = hash => {
    const vc = new VirtualConsole();
    const dom = new JSDOM(read("textbook.html"), { url: "https://tamil2.local/textbook.html" + hash, runScripts: "dangerously", virtualConsole: vc });
    return dom.window.document.getElementById("go").getAttribute("href");
  };
  for (let n = 0; n <= 20; n++) {
    const L = lessonOf(n === 0 ? "P0" : `L${n}`);
    assert(L >= 0 && forward(`#ch=${n}&view=read`) === `tamil/?v=${VERSION}#l${L}`, `textbook #ch=${n} must open grammar lesson ${L}`);
  }
  for (const code of "ABCDEFGH") {
    const L = lessonOf(code);
    assert(L >= 0 && forward(`#supp=${code}`) === `tamil/?v=${VERSION}#l${L}`, `textbook supplement ${code} must open grammar lesson ${L}`);
  }
  assert(forward("") === `tamil/?v=${VERSION}` && forward("#settings") === `tamil/?v=${VERSION}`, "other textbook addresses open the grammar course contents");
}
const sw = read("sw.js");
assert(sw.includes(`tamil2-launcher-${CACHE_VERSION}`), "service worker cache name must change for this release");
for (const f of ["./manifest-v50.webmanifest", "./nepali/", "./nepali/index.html", `./nepali/cards.json?v=${NE_VERSION}`]) {
  assert(sw.includes(`"${f}"`), `service worker must precache ${f}`);
}

// 2b. Generated files must match their sources (never hand-edit nepali/).
{
  const os = require("node:os");
  const { spawnSync } = require("node:child_process");
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "nepali-build-"));
  const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", "nepali", "--out", tmp], { encoding: "utf8" });
  assert(run.status === 0, `tools/course-engine/build.py must run: ${run.stderr || run.error}`);
  if (run.status === 0) for (const f of ["index.html", "cards.json"]) {
    assert(fs.readFileSync(path.join(tmp, f), "utf8") === read(`nepali/${f}`), `nepali/${f} must equal the output of tools/course-engine/build.py --course nepali (edit the sources, then rebuild)`);
  }
}

// 3. Nepali data layer.
const cards = JSON.parse(read("nepali/cards.json"));
// Rebuilt into 16 lessons (NEPALI_COURSE_AUDIT.md): the 600 sentences in lessons 1–15 and 13 word cards in lesson 0.
assert(cards.filter(c => c.L > 0).length === 600 && cards.filter(c => c.L === 0).length === 13, `Nepali course must contain 600 sentences and 13 word cards; got ${cards.length}`);
const ids = new Set();
const deva = /[ऀ-ॿ]/u;
for (const c of cards) {
  ids.add(c.id);
  for (const k of ["id", "L", "p", "t", "r", "k", "j", "g"]) assert(c[k] !== undefined && c[k] !== "", `${c.id}: field ${k} must be present`);
  assert(deva.test(c.t) && !/[A-Za-z]/.test(c.t), `${c.id}: script layer must be Devanagari only`);
  assert(!deva.test(c.r), `${c.id}: romanisation must not contain Devanagari`);
  assert(/[ァ-ヶー]/u.test(c.k) && !deva.test(c.k), `${c.id}: kana layer must be katakana`);
  assert(Number.isInteger(c.L) && c.L >= 0 && c.L <= 15, `${c.id}: lesson index out of range`);
  assert(c.id.startsWith(`${c.L}-`), `${c.id}: id must start with its lesson number`);
}
assert(ids.size === cards.length, "Nepali sentence ids must be unique");
assert(new Set(cards.map(c => c.t)).size === cards.length, "Nepali sentences must not repeat");
// One written form, one reading (word level, romanisation and kana).
const strip = s => s.replace(/[।?,.!？、。]/gu, "").split(/\s+/u).filter(Boolean);
const romanOf = new Map(), kanaOf = new Map();
for (const c of cards) {
  const t = strip(c.t), r = strip(c.r), k = strip(c.k);
  assert(t.length === r.length && t.length === k.length, `${c.id}: word counts must align across layers`);
  t.forEach((w, i) => {
    if (romanOf.has(w)) assert(romanOf.get(w) === r[i], `${w}: one form must have one romanisation (${romanOf.get(w)} / ${r[i]})`);
    else romanOf.set(w, r[i]);
    if (kanaOf.has(w)) assert(kanaOf.get(w) === k[i], `${w}: one form must have one kana reading (${kanaOf.get(w)} / ${k[i]})`);
    else kanaOf.set(w, k[i]);
  });
}

// 4. Nepali page boots, renders a lesson and refuses to speak with a non-Nepali voice.
const html = read("nepali/index.html");
assert(html.includes(`const DATA_VERSION = '${NE_VERSION}';`) && html.includes("fetch('cards.json?v=' + DATA_VERSION)"), "Nepali page must fetch the versioned data file");
assert(html.includes(`href="../?v=${VERSION}"`), "Nepali page must link back to the launcher");
assert(!/はねさん/u.test(html + JSON.stringify(cards)), "public files must not contain personal nicknames");
function boot(storage) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const dom = new JSDOM(html, { url: "https://tamil2.local/nepali/#l4", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, JSON.stringify(v));
    w.HTMLElement.prototype.scrollIntoView = function () {};
    w.scrollTo = () => {};
    w.matchMedia = () => ({ matches: false });
    w.fetch = async () => ({ ok: true, json: async () => cards });
    w.__spoken = [];
    w.speechSynthesis = { getVoices: () => [{ lang: "hi-IN", name: "Hindi" }], speak: u => w.__spoken.push(u), cancel() {}, speaking: false, pending: false, addEventListener() {} };
    w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  } });
  return { dom, errors };
}
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  // Default: cards first in split view, explanation text small, Hindi voice only as a labelled stand-in.
  const a = boot({});
  let w = a.dom.window, d = w.document;
  await wait(50);
  assert(d.querySelectorAll(".lesson").length === 16, "Nepali page must have 16 lessons");
  const l4 = d.getElementById("l4");
  assert(l4 && !l4.hidden, "#l4 must open lesson 4");
  const shown = l4.querySelectorAll(".cd2").length;
  assert(shown === cards.filter(c => c.L === 4).length && shown > 0, `lesson 4 must render its sentences; got ${shown}`);
  assert(d.body.dataset.mode === "split", "default view must place explanation and cards together");
  assert(d.body.dataset.fs === "s", "explanation text must default to the smallest size");
  assert(/body\[data-mode=split\] \.prc\{order:-1\}/.test(html), "cards must come before the explanation in the split view");
  const first = l4.querySelector(".cd2");
  first.click();
  await wait(20);
  assert(w.__spoken.length === 1, "tapping a card must speak once when a stand-in voice is allowed");
  assert(w.__spoken[0] && w.__spoken[0].text === first.dataset.t, "only the Devanagari line may be passed to TTS");
  assert(d.getElementById("status").textContent.includes("ヒンディー語の声"), "a Hindi stand-in voice must be labelled as such");
  w.location.hash = "toc";
  await wait(20);
  assert(!d.getElementById("toc").hidden, "#toc must show the table of contents");
  assert(a.errors.length === 0, `Nepali page must boot without errors: ${a.errors.join(" | ")}`);
  // Stand-in switched off: never read Nepali with another language's voice.
  const b = boot({ "ne2:hiFallback": false });
  w = b.dom.window; d = w.document;
  await wait(50);
  d.getElementById("l4").querySelector(".cd2").click();
  await wait(20);
  assert(w.__spoken.length === 0, "with the stand-in off, a Hindi voice must never read Nepali");
  assert(d.getElementById("status").textContent.includes("ネパール語の音声が見つかりません"), "missing Nepali voice must be reported");
  assert(b.errors.length === 0, `Nepali page must boot without errors: ${b.errors.join(" | ")}`);
  if (failures.length) { console.error(failures.slice(0, 30).join("\n")); console.error(`launcher validation failed: ${failures.length} of ${assertions}`); process.exit(1); }
  console.log(`launcher and Nepali course validation passed: ${assertions} assertions`);
})();
