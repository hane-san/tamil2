// Every grammar course built by tools/course-engine (tools/<course>/course.json) is checked here:
// the generated files equal their sources, the data layers are clean, one written form has one
// reading, the launcher and service worker are wired, and the page boots and speaks safely.
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { JSDOM, VirtualConsole } = require("jsdom");

const root = path.resolve(__dirname, "..");
const failures = [];
let assertions = 0;
function assert(condition, message) { assertions += 1; if (!condition) failures.push(message); }
const read = rel => fs.readFileSync(path.join(root, rel), "utf8");
const wait = ms => new Promise(r => setTimeout(r, ms));

const courses = fs.readdirSync(path.join(root, "tools"))
  .filter(d => fs.existsSync(path.join(root, "tools", d, "course.json")))
  .map(d => ({ name: d, cfg: JSON.parse(read(`tools/${d}/course.json`)) }));
assert(courses.length >= 1, "at least one course must exist under tools/<course>/course.json");

const defaults = JSON.parse(read("tools/course-engine/defaults.json"));
const punctOf = cfg => Object.keys({ ...defaults.punct, ...(cfg.punct || {}) });
const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\\-]/g, "\\$&");
const launcher = read("index.html");
const sw = read("sw.js");

function boot(html, cards, storage, voices) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => errors.push(e.message));
  const dom = new JSDOM(html, { url: "https://tamil2.local/course/#l1", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, JSON.stringify(v));
    w.HTMLElement.prototype.scrollIntoView = function () {};
    w.scrollTo = () => {};
    w.matchMedia = () => ({ matches: false });
    w.fetch = async () => ({ ok: true, json: async () => cards });
    w.__spoken = [];
    w.speechSynthesis = { getVoices: () => voices, speak: u => w.__spoken.push(u), cancel() {}, speaking: false, pending: false, addEventListener() {} };
    w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  } });
  return { dom, errors };
}

(async () => {
  for (const { name, cfg } of courses) {
    const tag = `[${name}]`;
    for (const k of ["code", "label", "title", "outDir", "scriptName", "scriptRegex", "storagePrefix", "dataVersion", "launcherVersion", "manifest", "voice"]) {
      assert(cfg[k] !== undefined && cfg[k] !== "", `${tag} course.json must define ${k}`);
    }
    const out = cfg.outDir;
    const script = new RegExp(cfg.scriptRegex, "u");

    // Generated files equal the output of the engine.
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), `${name}-build-`));
    const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", name, "--out", tmp], { encoding: "utf8" });
    assert(run.status === 0, `${tag} tools/course-engine/build.py must run: ${run.stderr || run.error}`);
    assert(!/MISSING/.test(run.stdout || ""), `${tag} every word in the explanations must have a romanisation (fill MAN in content.py)`);
    if (run.status === 0) for (const f of ["index.html", "cards.json"]) {
      assert(fs.readFileSync(path.join(tmp, f), "utf8") === read(`${out}/${f}`), `${tag} ${out}/${f} must equal the engine output (edit tools/${name}/, then rebuild)`);
    }

    // The romanisation table is up to date with the sentences.
    const lex = spawnSync("python3", [path.join(root, "tools/course-engine/make_lex.py"), "--course", name, "--check"], { encoding: "utf8" });
    assert(lex.status === 0, `${tag} tools/${name}/lex.json must equal make_lex.py output: ${lex.stdout}${lex.stderr}`);

    // Courses whose items.json is compiled from a source (tools/<course>/make_items.py) must be current.
    if (fs.existsSync(path.join(root, "tools", name, "make_items.py"))) {
      const mi = spawnSync("python3", [path.join(root, "tools", name, "make_items.py"), "--check"], { encoding: "utf8" });
      assert(mi.status === 0, `${tag} tools/${name}/items.json must equal make_items.py output: ${mi.stdout}${mi.stderr}`);
    }

    // The native-review list (if the course has one) is up to date with the sentences.
    if (fs.existsSync(path.join(root, "tools", name, "review.json"))) {
      const rv = spawnSync("python3", [path.join(root, "tools/course-engine/review_list.py"), "--course", name, "--check"], { encoding: "utf8" });
      assert(rv.status === 0, `${tag} docs/languages/review-${name}.md must equal review_list.py output: ${rv.stdout}${rv.stderr}`);
    }

    // Wiring: launcher button, service worker, data version.
    assert(launcher.includes(`href="${out}/?v=`), `${tag} launcher must link to ${out}/`);
    assert(sw.includes(`"./${out}/index.html"`) && sw.includes(`"./${out}/cards.json?v=${cfg.dataVersion}"`), `${tag} service worker must precache ${out}/ with the current data version`);
    const html = read(`${out}/index.html`);
    assert(html.includes(`const DATA_VERSION = '${cfg.dataVersion}';`), `${tag} page must fetch the current data version`);
    assert(html.includes(`href="../?v=${cfg.launcherVersion}"`), `${tag} page must link back to the launcher`);
    assert(!/はねさん/u.test(html), `${tag} public files must not contain personal nicknames`);

    // Data layers and one form, one reading.
    const cards = JSON.parse(read(`${out}/cards.json`));
    const ids = new Set(), texts = new Set();
    const romanOf = new Map(), kanaOf = new Map();
    const punctRe = new RegExp(`[${punctOf(cfg).map(escapeRe).join("")}]`, "gu");
    const strip = s => s.replace(punctRe, "").split(/\s+/u).filter(Boolean);
    for (const c of cards) {
      ids.add(c.id); texts.add(c.t);
      for (const k of ["id", "L", "p", "t", "r", "j", "g"]) assert(c[k] !== undefined && c[k] !== "", `${tag} ${c.id}: field ${k} must be present`);
      assert(script.test(c.t), `${tag} ${c.id}: script layer must use ${cfg.scriptName}`);
      assert(!script.test(c.r), `${tag} ${c.id}: romanisation must not contain ${cfg.scriptName}`);
      if (c.k) assert(/[ァ-ヶー]/u.test(c.k) && !script.test(c.k), `${tag} ${c.id}: kana layer must be katakana`);
      assert(c.id.startsWith(`${c.L}-`), `${tag} ${c.id}: id must start with its lesson number`);
      const t = strip(c.t), r = strip(c.r), k = c.k ? strip(c.k) : null;
      assert(t.length === r.length && (!k || t.length === k.length), `${tag} ${c.id}: word counts must align across layers`);
      t.forEach((w, i) => {
        if (romanOf.has(w)) assert(romanOf.get(w) === r[i], `${tag} ${w}: one form must have one romanisation (${romanOf.get(w)} / ${r[i]})`);
        else romanOf.set(w, r[i]);
        if (k) {
          if (kanaOf.has(w)) assert(kanaOf.get(w) === k[i], `${tag} ${w}: one form must have one kana reading (${kanaOf.get(w)} / ${k[i]})`);
          else kanaOf.set(w, k[i]);
        }
      });
    }
    assert(ids.size === cards.length, `${tag} sentence ids must be unique`);

    // Every word of every sentence appears in its gloss (the 分解訳 leaves nothing out).
    {
      const norm = s => s.normalize("NFC").toLowerCase().replace(/^[()（）]+|[()（）।?,.!？、。]+$/gu, "");
      const latin = /[A-Za-zÀ-ɏḀ-ỿʹʺ]/u, japanese = /[ぁ-んァ-ヶ一-龯〈〉]/u;
      const alias = cfg.glossAlias || {};
      for (const c of cards) {
        const cov = new Set();
        for (let seg of c.g.split(/[｜〕→]/u)) {
          seg = seg.split("※")[0].replace(/〔/gu, " ");
          for (const tok of seg.split(/\s+/u).filter(Boolean)) {
            if (!latin.test(tok) || japanese.test(tok)) break;
            const parts = tok.split(/[＋+]/u).filter(Boolean);
            cov.add(norm(parts.join("")));
            parts.forEach(p => cov.add(norm(p)));
          }
        }
        for (const w of c.r.split(/\s+/u).map(norm).filter(Boolean)) {
          const ok = cov.has(w) || (alias[w] && cov.has(norm(alias[w].replace(/[＋+]/gu, ""))));
          assert(ok, `${tag} ${c.id}: the gloss must cover the word "${w}"`);
        }
      }
    }
    assert(texts.size === cards.length, `${tag} sentences must not repeat`);

    // Courses without chips keep their options unchanged.
    if (!cards.some(c => c.m)) assert(!html.includes('id="optMc"'), `${tag} a course without chips must not show the chip toggle`);
    for (const c of cards) if (c.m) for (const m of c.m) assert(m.stem + m.end === m.w && strip(c.t).includes(m.w), `${tag} ${c.id}: chip ${m.w} must split its word and appear in the sentence`);

    // Boot: default split view with cards first, small explanation text, safe speech.
    const own = [{ lang: cfg.voice.codes[0], name: "own" }];
    const fb = cfg.voice.fallback;
    {
      const { dom, errors } = boot(html, cards, {}, own);
      const w = dom.window, d = w.document;
      await wait(50);
      const sec = d.getElementById("l1");
      assert(sec && !sec.hidden, `${tag} #l1 must open lesson 1`);
      assert(sec.querySelectorAll(".cd2").length === cards.filter(c => c.L === 1).length, `${tag} lesson 1 must render all its sentences`);
      assert(d.body.dataset.mode === "split" && d.body.dataset.fs === "s", `${tag} default view must be split with small explanation text`);
      const first = sec.querySelector(".cd2");
      first.click();
      await wait(20);
      assert(w.__spoken.length === 1 && w.__spoken[0].text === first.dataset.t.replace(/́/g, ""), `${tag} tapping a card must speak only the script line, once`);
      // Recall mode: off by default; when on, cards start closed and the first tap opens and reads.
      const rv = d.getElementById("optRv");
      assert(rv && !rv.checked && !d.body.classList.contains("recall"), `${tag} recall mode must be off by default`);
      rv.checked = true; rv.dispatchEvent(new w.Event("change"));
      assert(d.body.classList.contains("recall") && w.localStorage.getItem(`${cfg.storagePrefix}optRv`) === "true", `${tag} recall mode must switch on and be remembered`);
      const second = sec.querySelectorAll(".cd2")[1];
      assert(second && !second.classList.contains("open"), `${tag} in recall mode a card must start closed`);
      second.click();
      await wait(20);
      assert(second.classList.contains("open") && w.__spoken.length === 2 && w.__spoken[1].text === second.dataset.t.replace(/́/g, ""), `${tag} in recall mode the first tap must open the card and read only the script line`);
      rv.checked = false; rv.dispatchEvent(new w.Event("change"));
      assert(!d.body.classList.contains("recall") && !sec.querySelector(".cd2.open"), `${tag} switching recall mode off must close opened cards`);
      assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
    }
    // Lesson-end navigation, progress, word book and search.
    {
      const { dom, errors } = boot(html, cards, { [`${cfg.storagePrefix}done`]: { 0: 1 } }, own);
      const w = dom.window, d = w.document;
      await wait(50);
      const nav1 = d.querySelector("#l1 .exp .lnav");
      assert(nav1 && nav1.querySelector('a.lp').getAttribute("href") === "#l0" && nav1.querySelector('a.ln').getAttribute("href") === "#l2", `${tag} a lesson must end with links to the previous and next lessons`);
      assert(d.querySelector("#l1 .list .lnav"), `${tag} the card list must end with the lesson links too`);
      const lastL = cards[cards.length - 1].L;
      assert(d.querySelector(`#l${lastL} .exp .lnav a.ln`).getAttribute("href") === "#toc", `${tag} the last lesson must lead back to the table of contents`);
      assert(d.getElementById("prog").textContent.includes("1／"), `${tag} the table of contents must show how many lessons are done`);
      w.location.hash = "#find";
      await wait(30);
      assert(!d.getElementById("find").hidden && d.getElementById("toc").hidden, `${tag} #find must open the word book`);
      assert(d.querySelectorAll("#fwords .fw").length > 0, `${tag} the word book must list words`);
      const probe = cards.find(c => c.L === 2) || cards[0];
      const word = probe.t.split(/\s+/)[0].replace(/[।?,.!？、。！]/gu, "");
      const q = d.getElementById("fq");
      q.value = word.replace(/\u0301/g, ""); q.dispatchEvent(new w.Event("input"));
      const rows = [...d.querySelectorAll("#fwords .fw .fwt")].map(e => e.textContent);
      assert(rows.some(t => t.toLowerCase() === word.toLowerCase()), `${tag} searching "${word}" without stress marks must find the word`);
      const sents = [...d.querySelectorAll("#fsents .fs2")];
      assert(sents.length > 0, `${tag} searching must also find sentences`);
      const first = d.querySelector("#fwords .fw");
      first.click();
      await wait(10);
      assert(w.__spoken.length >= 1, `${tag} tapping a word must read it aloud`);
      const target = sents[0];
      target.click(); w.location.hash = target.getAttribute("href");
      await wait(40);
      const L = Number(target.getAttribute("href").slice(2));
      assert(!d.getElementById("l" + L).hidden, `${tag} tapping a sentence must open its lesson`);
      assert(d.querySelector(`#l${L} .cd2.flash`), `${tag} the found sentence must be highlighted`);
      w.location.hash = "#find-l1";
      await wait(30);
      assert(d.getElementById("fl").value === "1" && [...d.querySelectorAll("#fwords .fwl")].every(e => e.textContent.startsWith("第1課")), `${tag} #find-l1 must list the new words of lesson 1`);
      assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
    }

    // Resume: without a lesson in the address, open the last lesson and its scroll positions.
    {
      const last = cards[cards.length - 1].L;
      const storage = { [`${cfg.storagePrefix}last`]: last, [`${cfg.storagePrefix}pos`]: { [last]: { e: 120, c: 340, w: 0 } } };
      const errors = [];
      const vc = new VirtualConsole(); vc.on("jsdomError", e => errors.push(e.message));
      const dom = new JSDOM(html, { url: "https://tamil2.local/course/", runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
        for (const [k, v] of Object.entries(storage)) w.localStorage.setItem(k, JSON.stringify(v));
        w.HTMLElement.prototype.scrollIntoView = function () {};
        w.scrollTo = () => {};
        w.matchMedia = () => ({ matches: false });
        w.fetch = async () => ({ ok: true, json: async () => cards });
        w.speechSynthesis = { getVoices: () => own, speak() {}, cancel() {}, speaking: false, pending: false, addEventListener() {} };
        w.SpeechSynthesisUtterance = function (t) { this.text = t; };
      } });
      const w = dom.window, d = w.document;
      await wait(50);
      const sec = d.getElementById(`l${last}`);
      assert(w.location.hash === `#l${last}` && sec && !sec.hidden, `${tag} opening without a hash must resume the last lesson`);
      assert(w.localStorage.getItem("tamil2-launcher-last-v1") === cfg.code, `${tag} opening a course must mark it as the launcher's last choice`);
      assert(sec.querySelector(".exp").scrollTop === 120 && sec.querySelector(".prc").scrollTop === 340, `${tag} the last lesson must restore its pane scroll positions`);
      sec.querySelector(".exp").scrollTop = 500;
      w.location.hash = "#toc";
      await wait(30);
      assert(!d.getElementById("toc").hidden, `${tag} the table of contents must stay reachable`);
      const saved = JSON.parse(w.localStorage.getItem(`${cfg.storagePrefix}pos`));
      assert(saved[last] && saved[last].e === 500, `${tag} leaving a lesson must save its scroll position`);
      assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
    }
    if (fb) {
      const { dom, errors } = boot(html, cards, { [`${cfg.storagePrefix}hiFallback`]: false }, [{ lang: fb.codes[0], name: "stand-in" }]);
      const w = dom.window, d = w.document;
      await wait(50);
      d.getElementById("l1").querySelector(".cd2").click();
      await wait(20);
      assert(w.__spoken.length === 0, `${tag} with the stand-in off, another language's voice must never read the course`);
      assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
    }
  }

  // A chip whose stem+ending is not the word must stop the build.
  {
    const src = path.join(root, "tests/fixtures/course-cyrl");
    const bad = fs.mkdtempSync(path.join(os.tmpdir(), "fixture-bad-src-"));
    for (const f of fs.readdirSync(src)) fs.copyFileSync(path.join(src, f), path.join(bad, f));
    const items = JSON.parse(fs.readFileSync(path.join(bad, "items.json"), "utf8"));
    items[0].m[0].end = "у";
    fs.writeFileSync(path.join(bad, "items.json"), JSON.stringify(items));
    const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", bad, "--out", fs.mkdtempSync(path.join(os.tmpdir(), "fixture-bad-out-"))], { encoding: "utf8" });
    assert(run.status !== 0 && /stem\+end must equal the word/.test(run.stderr), "[fixture course-cyrl] a chip with stem+ending != word must fail the build");
  }

  // Engine generality: a test-only course in another script, with stress marks and two lessons.
  {
    const tag = "[fixture course-cyrl]";
    const src = path.join(root, "tests/fixtures/course-cyrl");
    const lex = spawnSync("python3", [path.join(root, "tools/course-engine/make_lex.py"), "--course", src, "--check"], { encoding: "utf8" });
    assert(lex.status === 0, `${tag} fixture lex.json must equal make_lex.py output: ${lex.stdout}${lex.stderr}`);
    for (const dir of ["", "rtl"]) {
      let course = src;
      if (dir) {
        course = fs.mkdtempSync(path.join(os.tmpdir(), "fixture-rtl-src-"));
        for (const f of fs.readdirSync(src)) fs.copyFileSync(path.join(src, f), path.join(course, f));
        const cfg = JSON.parse(fs.readFileSync(path.join(course, "course.json"), "utf8"));
        fs.writeFileSync(path.join(course, "course.json"), JSON.stringify({ ...cfg, dir }));
      }
      const out = fs.mkdtempSync(path.join(os.tmpdir(), "fixture-out-"));
      const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", course, "--out", out], { encoding: "utf8" });
      assert(run.status === 0, `${tag} fixture must build: ${run.stderr}`);
      if (run.status !== 0) continue;
      assert(!/MISSING/.test(run.stdout), `${tag} words with stress marks must be found in lex.json: ${run.stdout}`);
      const html = fs.readFileSync(path.join(out, "index.html"), "utf8");
      const cards = JSON.parse(fs.readFileSync(path.join(out, "cards.json"), "utf8"));
      const d0 = dir ? ` dir="${dir}"` : "";
      assert(html.includes(`<span class="db0" lang="ru"${d0}>кни́га</span><span class="rt" lang="ru-Latn">kníga</span>`), `${tag} a word with a stress mark must stay one word with its romanisation (dir=${dir || "none"})`);
      assert(html.includes(`<div class="ed" lang="ru"${d0}>`), `${tag} explanation examples must carry the script direction (dir=${dir || "none"})`);
      assert(/<h2>全2課[ <]/.test(html) && !html.includes("全15課"), `${tag} the lesson count must come from the data`);
      assert(cards.length === 3 && cards.every(c => c.id.startsWith(`${c.L}-`)), `${tag} cards must be numbered by lesson`);
      const { dom, errors } = boot(html, cards, { "fixture:done": { 0: 1, 1: 1 } }, [{ lang: "ru-RU", name: "own" }]);
      const w = dom.window, doc = w.document;
      await wait(50);
      const next = doc.querySelector("#nextBox a");
      assert(next && next.getAttribute("href") === "#l1" && next.textContent.includes("全2課"), `${tag} finishing every lesson must point to the last lesson and the real count`);
      const card = doc.getElementById("l1").querySelector(".cd2");
      assert(card && (card.querySelector(".tx").getAttribute("dir") || "") === dir, `${tag} card script line must carry the script direction (dir=${dir || "none"})`);
      card.click();
      await wait(20);
      assert(w.__spoken.length === 1 && w.__spoken[0].text === "Где книга?", `${tag} speech must drop stress marks and read only the script line`);
      // Inflection chips, swap headers and the paradigm table.
      const chip = card.querySelector(".mc .chip");
      assert(chip && !chip.classList.contains("new") && chip.querySelector(".end").textContent === "а" && chip.querySelector(".fm").textContent === "кни́га" && chip.textContent.includes("主格・単・女"), `${tag} a known ending must render as a grey chip (lemma → stem+ending, tag)`);
      assert(card.querySelector(".mc").nextElementSibling.classList.contains("gl"), `${tag} chips must sit just above the gloss`);
      w.location.hash = "#l0";
      await wait(30);
      const l0 = doc.getElementById("l0");
      assert(l0.querySelectorAll(".chip.new").length === 2, `${tag} endings learnt in the lesson must be marked new`);
      assert(l0.querySelectorAll(".swh").length === 1 && l0.querySelector(".swh").textContent === "入れ替え｜名詞", `${tag} a swap run must get one header naming the slot`);
      const hot = l0.querySelector(".pdg td.hot");
      assert(hot && hot.querySelectorAll("b.end").length === 2 && hot.textContent.includes("kníga"), `${tag} paradigm cells must mark endings and carry romanisation`);
      const optMc = doc.getElementById("optMc");
      assert(optMc && optMc.checked, `${tag} a course with chips must offer the chip toggle`);
      optMc.checked = false; optMc.dispatchEvent(new w.Event("change"));
      assert(doc.body.classList.contains("hmc") && w.localStorage.getItem("fixture:optMc") === "false", `${tag} the chip toggle must hide chips and be remembered`);
      assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
    }
  }
  if (failures.length) { console.error(failures.slice(0, 40).join("\n")); console.error(`course validation failed: ${failures.length} of ${assertions}`); process.exit(1); }
  console.log(`course validation passed: ${courses.length} course(s), ${assertions} assertions`);
})();
