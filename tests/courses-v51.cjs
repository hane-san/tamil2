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
      for (const k of ["id", "L", "p", "t", "j", "g"].concat(cfg.latin ? [] : ["r"])) assert(c[k] !== undefined && c[k] !== "", `${tag} ${c.id}: field ${k} must be present`);
      assert(script.test(c.t), `${tag} ${c.id}: script layer must use ${cfg.scriptName}`);
      if (cfg.latin) assert(c.r === "", `${tag} ${c.id}: a Latin-script course has no romanisation layer`);
      else assert(!script.test(c.r), `${tag} ${c.id}: romanisation must not contain ${cfg.scriptName}`);
      if (c.a !== undefined) assert(cfg.alt && c.a.trim() && !/[ァ-ヶぁ-ん一-龯]/u.test(c.a), `${tag} ${c.id}: the ${cfg.alt ? cfg.alt.label : "alt"} line must be a sentence in that language`);
      if (c.k) assert(/[ァ-ヶー]/u.test(c.k) && !script.test(c.k), `${tag} ${c.id}: kana layer must be katakana`);
      assert(c.id.startsWith(`${c.L}-`), `${tag} ${c.id}: id must start with its lesson number`);
      const t = strip(c.t), r = cfg.latin ? t : strip(c.r), k = c.k ? strip(c.k) : null;
      assert(t.length === r.length && (!k || t.length === k.length), `${tag} ${c.id}: word counts must align across layers`);
      t.forEach((w, i) => {
        if (cfg.latin) { /* no romanisation layer */ }
        else if (romanOf.has(w)) assert(romanOf.get(w) === r[i], `${tag} ${w}: one form must have one romanisation (${romanOf.get(w)} / ${r[i]})`);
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
        for (const w of (cfg.latin ? c.t : c.r).split(/\s+/u).map(norm).filter(Boolean)) {
          const ok = cov.has(w) || (alias[w] && cov.has(norm(alias[w].replace(/[＋+]/gu, ""))));
          assert(ok, `${tag} ${c.id}: the gloss must cover the word "${w}"`);
        }
      }
    }
    assert(texts.size === cards.length, `${tag} sentences must not repeat`);

    // Courses without chips keep their options unchanged.
    if (!cards.some(c => c.m)) assert(!html.includes('id="optMc"'), `${tag} a course without chips must not show the chip toggle`);
    for (const c of cards) if (c.m) for (const m of c.m) assert((m.pre || "") + m.stem + m.end === m.w && strip(c.t).includes(m.w), `${tag} ${c.id}: chip ${m.w} must split its word (prefix + stem + ending) and appear in the sentence`);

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
      assert(w.localStorage.getItem("tamil2-launcher-last-v1") === (cfg.launch || cfg.code), `${tag} opening a course must mark it as the launcher's last choice`);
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

  // Pair courses (course.json "pair"): every card carries a second language in its own layers,
  // one form of that language has one reading, and taps read the right language in the right voice.
  for (const { name, cfg } of courses.filter(c => c.cfg.pair)) {
    const tag = `[${name} pair]`;
    const P = cfg.pair;
    for (const k of ["label", "short", "code", "scriptName", "scriptRegex", "voice"]) assert(P[k] !== undefined && P[k] !== "", `${tag} pair must define ${k}`);
    assert(cfg.short && cfg.launch, `${tag} a pair course needs a short mark and its own launcher key`);
    const out = cfg.outDir;
    const cards = JSON.parse(read(`${out}/cards.json`));
    const html = read(`${out}/index.html`);
    const mainScript = new RegExp(cfg.scriptRegex, "u");
    const pairScript = new RegExp(P.scriptRegex, "u");
    const pairOnly = new RegExp(`^(?:${P.scriptRegex}|[\\s.,?!…;:()'’])+$`, "u");
    const punctRe = new RegExp(`[${punctOf(cfg).map(escapeRe).join("")}]`, "gu");
    const strip = s => s.replace(punctRe, "").split(/\s+/u).filter(Boolean);
    const romanOf = new Map(), kanaOf = new Map();
    for (const c of cards) {
      for (const k of ["pt", "pr", "pk", "pg"]) assert(typeof c[k] === "string" && c[k].trim(), `${tag} ${c.id}: field ${k} must be present`);
      if (!c.pt) continue;
      assert(pairOnly.test(c.pt) && !mainScript.test(c.pt), `${tag} ${c.id}: the paired sentence must be in ${P.scriptName} only`);
      assert(!pairScript.test(c.pr) && !mainScript.test(c.pr), `${tag} ${c.id}: the paired romanisation must be Latin`);
      assert(/[ァ-ヶー]/u.test(c.pk) && !pairScript.test(c.pk), `${tag} ${c.id}: the paired kana must be katakana`);
      const t = strip(c.pt), r = strip(c.pr), k = strip(c.pk);
      assert(t.length === r.length && t.length === k.length, `${tag} ${c.id}: paired word counts must align across layers`);
      t.forEach((w, i) => {
        if (romanOf.has(w)) assert(romanOf.get(w) === r[i], `${tag} ${w}: one form must have one romanisation (${romanOf.get(w)} / ${r[i]})`);
        else romanOf.set(w, r[i]);
        if (kanaOf.has(w)) assert(kanaOf.get(w) === k[i], `${tag} ${w}: one form must have one kana reading (${kanaOf.get(w)} / ${k[i]})`);
        else kanaOf.set(w, k[i]);
      });
      const cov = new Set();
      for (const seg of c.pg.split("｜")) {
        const head = seg.split(/\s+/u)[0];
        cov.add(head.replace(/[＋+]/gu, "").toLowerCase());
      }
      for (const w of r) assert(cov.has(w.toLowerCase()), `${tag} ${c.id}: the paired gloss must cover the word "${w}"`);
    }
    assert(html.includes('id="optPb"'), `${tag} the options must let the learner hide the paired language`);
    assert(html.includes(`"launch":"${cfg.launch}"`) || html.includes(`"launch": "${cfg.launch}"`), `${tag} the page must carry its launcher key`);

    // Taps: the course block reads the course sentence, the paired block the paired one,
    // anywhere else both in turn; each in its own voice. Hiding the paired language reads only the course sentence.
    const voices = [{ lang: cfg.voice.codes[0], name: "own" }, { lang: P.voice.codes[0], name: "pair" }];
    const { dom, errors } = boot(html, cards, {}, voices);
    const w = dom.window, d = w.document;
    let cur = null; const said = [];
    w.speechSynthesis = { getVoices: () => voices, addEventListener() {}, paused: false, get pending() { return false; }, get speaking() { return !!cur; },
      cancel() { if (cur) { const u = cur; cur = null; setTimeout(() => u.onerror && u.onerror({ error: "interrupted" }), 5); } },
      speak(u) { said.push(u); cur = u; setTimeout(() => { if (cur === u) { cur = null; u.onend && u.onend(); } }, 20); } };
    w.speechSynthesis.getVoices();
    w.location.hash = "#l1"; await wait(60);
    const card = d.querySelector("#l1 .cd2.cp");
    assert(card && card.querySelector(".pa") && card.querySelector(".pb"), `${tag} a card shows a block for each language`);
    if (card) {
      const c = cards.find(x => x.id === card.dataset.id);
      assert(card.querySelector(`.pb [lang="${P.code}"]`) && card.querySelector(`.pa [lang="${cfg.code}"]`), `${tag} each block marks its language`);
      card.querySelector(".pb").click(); await wait(60);
      assert(said.length === 1 && said[0].text === c.pt && said[0].lang.toLowerCase().startsWith(P.code), `${tag} tapping the paired block reads only the paired sentence in its voice`);
      card.querySelector(".pa").click(); await wait(60);
      assert(said.length === 2 && said[1].text === c.t && said[1].lang.toLowerCase().startsWith(cfg.code), `${tag} tapping the course block reads only the course sentence in its voice`);
      card.querySelector(".ja").click(); await wait(120);
      assert(said.length === 4 && said[2].text === c.t && said[3].text === c.pt && said[3].lang.toLowerCase().startsWith(P.code), `${tag} tapping elsewhere reads the course sentence, then the paired one (got ${said.slice(2).map(u => u.lang).join(",")})`);
      const pb = d.getElementById("optPb");
      pb.checked = false; pb.dispatchEvent(new w.Event("change"));
      assert(d.body.classList.contains("hpb"), `${tag} switching the paired language off hides it`);
      card.querySelector(".ja").click(); await wait(120);
      assert(said.length === 5 && said[4].text === c.t, `${tag} with the paired language hidden, a tap reads only the course sentence`);
      pb.checked = true; pb.dispatchEvent(new w.Event("change"));
    }
    w.location.hash = "#find"; await wait(30);
    const q = d.getElementById("fq");
    const probe = strip(cards.find(c => c.pt).pt)[0];
    q.value = probe; q.dispatchEvent(new w.Event("input"));
    const row = [...d.querySelectorAll("#fwords .fw")].find(b => b.querySelector(".fwt").textContent === probe);
    assert(row && row.querySelector(".fwt").lang === P.code && row.querySelector(".fwl").dataset.k === P.short, `${tag} the word book lists the paired language's words with its mark`);
    if (row) { const n = said.length; row.click(); await wait(40); assert(said.length === n + 1 && said[n].lang.toLowerCase().startsWith(P.code), `${tag} a paired word is read in the paired voice`); }
    assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
  }

  // Latin-script course with a parallel neighbouring-language line (fixture course-latin).
  {
    const tag = "[fixture course-latin]";
    const src = path.join(root, "tests/fixtures/course-latin");
    const out = fs.mkdtempSync(path.join(os.tmpdir(), "fixture-latin-"));
    const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", src, "--out", out], { encoding: "utf8" });
    assert(run.status === 0 && !/MISSING/.test(run.stdout), `${tag} must build: ${run.stderr}${run.stdout}`);
    const lex = spawnSync("python3", [path.join(root, "tools/course-engine/make_lex.py"), "--course", src, "--check"], { encoding: "utf8" });
    assert(lex.status === 0, `${tag} lex.json must stay empty for a Latin-script course: ${lex.stdout}`);
    if (run.status === 0) {
      const html = fs.readFileSync(path.join(out, "index.html"), "utf8");
      const cards = JSON.parse(fs.readFileSync(path.join(out, "cards.json"), "utf8"));
      assert(!html.includes('class="rt"') && html.includes('<span class="dv dvl"><span class="db0" lang="id">makan</span></span>'), `${tag} course words get no romanisation line`);
      assert(html.includes("English words stay plain") && !html.includes('lang="id">English'), `${tag} only D() words are treated as the course language`);
      assert(!html.includes('id="optRo"') && html.includes('id="optAlt"') && html.includes('id="optAltFb"'), `${tag} options: no romanisation toggle; the alt line and its voice fallback can be switched`);
      assert(html.includes('<div class="ea"><span class="bd">MY</span><span lang="ms">Saya makan nasi.</span></div>'), `${tag} explanation examples can show the alt line`);
      assert(cards.every(c => c.r === "") && cards[1].a === "Saya mahu ke pejabat.", `${tag} cards carry no romanisation and the alt sentence`);
      const voices = [{ lang: "id-ID", name: "Damayanti" }, { lang: "ms-MY", name: "Amira" }];
      {
        const { dom, errors } = boot(html, cards, {}, voices);
        const w = dom.window, d = w.document;
        w.location.hash = "#l0"; await wait(60);
        const card = d.querySelectorAll("#l0 .cd2")[1];
        assert(card && !card.querySelector(".ro"), `${tag} a card has no romanisation line`);
        const marks = [...card.querySelectorAll(".alt mark.df")].map(m => m.textContent);
        assert(marks.join(" ") === "mahu pejabat.", `${tag} only the words that differ are marked in the alt line (got ${marks.join(" ")})`);
        card.querySelector(".alt .at").click(); await wait(10);
        const u = w.__spoken[w.__spoken.length - 1];
        assert(u && u.text === "Saya mahu ke pejabat." && u.lang === "ms-MY", `${tag} tapping the alt line reads it in the alt voice`);
        card.querySelector(".tx").click(); await wait(10);
        const u2 = w.__spoken[w.__spoken.length - 1];
        assert(u2.text === "Saya mau ke kantor." && u2.lang === "id-ID", `${tag} tapping elsewhere reads the course sentence in its own voice`);
        w.location.hash = "#l1"; await wait(40);
        const pre = d.querySelector("#l1 .chip .end.pre");
        assert(pre && pre.textContent === "mem" && pre.parentElement.textContent === "membaca", `${tag} prefix chips show the prefix in red before the stem`);
        const vary = d.querySelector("#l1 .chip");
        assert(vary.classList.contains("vary") && !vary.classList.contains("alt") && !vary.closest(".alt"), `${tag} a stem-change chip is not styled or handled as the alt line`);
        vary.click(); await wait(10);
        const u3 = w.__spoken[w.__spoken.length - 1];
        assert(u3 && u3.text === "Dia membaca buku." && u3.lang === "id-ID", `${tag} tapping a stem-change chip reads the course sentence in its own voice`);
        w.location.hash = "#find"; await wait(30);
        const q = d.getElementById("fq"); q.value = "kantor"; q.dispatchEvent(new w.Event("input"));
        const row = [...d.querySelectorAll("#fwords .fw")].find(b => b.querySelector(".fwt").textContent === "kantor");
        assert(row && row.querySelector(".fwm").textContent === "事務所", `${tag} the word book takes meanings from the gloss without a romanisation layer`);
        q.value = "pejabat"; q.dispatchEvent(new w.Event("input"));
        assert(d.querySelectorAll("#fsents .fs2").length === 1, `${tag} sentence search also looks in the alt line`);
        assert(errors.length === 0, `${tag} page must boot without errors: ${errors.join(" | ")}`);
      }
      {
        // No alt voice: by default (fallback off, 2026-12-05) the alt line is never read in the course voice;
        // the status says so and shows how to add the voice. Turning the fallback on reads it in the course voice.
        const { dom } = boot(html, cards, {}, [voices[0]]);
        const w = dom.window, d = w.document;
        const fb = d.getElementById("optAltFb");
        assert(fb && !fb.checked && !html.includes('id="optAltFb" checked'), `${tag} the alt-voice fallback is off by default`);
        const st = d.getElementById("status").textContent;
        assert(st.includes("マレー語の行は読み上げません") && st.includes("（検査用の案内）"), `${tag} the status explains the missing alt voice and how to add it (got ${st})`);
        w.location.hash = "#l0"; await wait(60);
        d.querySelectorAll("#l0 .cd2")[1].querySelector(".alt .at").click(); await wait(10);
        assert(w.__spoken.length === 0, `${tag} without an alt voice, the alt line is not read in another voice by default`);
        fb.checked = true; fb.dispatchEvent(new w.Event("change"));
        d.querySelectorAll("#l0 .cd2")[1].querySelector(".alt .at").click(); await wait(10);
        assert(w.__spoken.length === 1 && w.__spoken[0].lang === "id-ID", `${tag} with the fallback turned on, the course voice reads the alt line`);
        assert(w.localStorage.getItem("fixlat:altFb") === "true", `${tag} the fallback choice is remembered`);
        // The course sentence itself is never read in the alt voice, even when only the alt voice exists.
        const only = boot(html, cards, {}, [voices[1]]);
        only.dom.window.location.hash = "#l0"; await wait(60);
        only.dom.window.document.querySelectorAll("#l0 .cd2")[1].querySelector(".tx").click(); await wait(10);
        assert(only.dom.window.__spoken.length === 0, `${tag} the course sentence is not read in the alt voice`);
      }
      {
        // A Malayalam voice ("ml-IN", name contains "Malay") is never taken for Malay, even with the fallback on.
        const vs = [voices[0], { lang: "ml-IN", name: "Microsoft Midhun Online (Natural) - Malayalam (India)" }];
        const { dom } = boot(html, cards, {}, vs);
        const w = dom.window, d = w.document;
        assert(d.getElementById("status").textContent.includes("マレー語の行は読み上げません"), `${tag} a Malayalam voice is not reported as the alt voice`);
        w.location.hash = "#l0"; await wait(60);
        const card = d.querySelectorAll("#l0 .cd2")[1];
        card.querySelector(".alt .at").click(); await wait(10);
        assert(w.__spoken.length === 0, `${tag} the alt line is not read in a Malayalam voice`);
        const fb = d.getElementById("optAltFb"); fb.checked = true; fb.dispatchEvent(new w.Event("change"));
        card.querySelector(".alt .at").click(); await wait(10);
        assert(w.__spoken.length === 1 && w.__spoken[0].lang === "id-ID", `${tag} with the fallback on, the course voice reads the alt line, not the Malayalam one`);
        // A voice that reports no language code is recognised by its name.
        const named = boot(html, cards, {}, [voices[0], { lang: "", name: "Bahasa Melayu" }]);
        named.dom.window.location.hash = "#l0"; await wait(60);
        named.dom.window.document.querySelectorAll("#l0 .cd2")[1].querySelector(".alt .at").click(); await wait(10);
        assert(named.dom.window.__spoken.length === 1 && named.dom.window.__spoken[0].voice.name === "Bahasa Melayu", `${tag} a voice without a language code is matched by its name`);
      }
      {
        // Which part was used: keyboard, text selection, and the highlight of the line being read.
        const { dom } = boot(html, cards, {}, voices);
        const w = dom.window, d = w.document;
        w.location.hash = "#l0"; await wait(60);
        const card = d.querySelectorAll("#l0 .cd2")[1], alt = card.querySelector(".alt");
        assert(alt.tabIndex === 0, `${tag} the alt line can be reached with Tab`);
        alt.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
        assert(w.__spoken.at(-1).lang === "ms-MY" && w.__spoken.at(-1).text === card.dataset.a, `${tag} Enter on the alt line reads the alt line in the alt voice`);
        assert(card.classList.contains("on") && card.classList.contains("alt-on"), `${tag} while the alt line plays, the card shows that the alt line is being read`);
        card.dispatchEvent(new w.KeyboardEvent("keydown", { key: " ", bubbles: true }));
        assert(w.__spoken.at(-1).lang === "id-ID" && w.__spoken.at(-1).text === card.dataset.t, `${tag} Space on the card reads the course sentence`);
        assert(card.classList.contains("on") && !card.classList.contains("alt-on"), `${tag} while the course sentence plays, the alt line is not marked`);
        const n = w.__spoken.length;
        const range = d.createRange(); range.selectNodeContents(card.querySelector(".tx"));
        w.getSelection().removeAllRanges(); w.getSelection().addRange(range);
        card.querySelector(".tx").click(); await wait(10);
        assert(w.__spoken.length === n, `${tag} selecting text with the mouse does not read it aloud`);
        w.getSelection().removeAllRanges();
        card.querySelector(".alt .bd").click(); await wait(10);
        assert(w.__spoken.length === n + 1 && w.__spoken.at(-1).lang === "ms-MY", `${tag} the alt badge belongs to the alt line`);
      }
      {
        // Interrupting: a new tap stops the voice that is playing, and only the last tap is read.
        const { dom } = boot(html, cards, {}, voices);
        const w = dom.window, d = w.document;
        let cur = null, cancels = 0; const said = [];
        w.speechSynthesis = { getVoices: () => voices, addEventListener() {}, paused: false, get pending() { return false; }, get speaking() { return !!cur; },
          cancel() { cancels++; if (cur) { const u = cur; cur = null; setTimeout(() => u.onerror && u.onerror({ error: "interrupted" }), 5); } },
          speak(u) { said.push(u); cur = u; setTimeout(() => { if (cur === u) { cur = null; u.onend && u.onend(); } }, 300); } };
        w.location.hash = "#l0"; await wait(60);
        const card = d.querySelectorAll("#l0 .cd2")[1];
        card.querySelector(".tx").click();
        assert(said.length === 1 && said[0].lang === "id-ID", `${tag} the first tap reads at once`);
        card.querySelector(".alt .at").click();
        assert(said.length === 1 && cancels === 1, `${tag} a tap while a voice plays stops it first (and an idle engine is not cancelled; got ${cancels})`);
        await wait(250);
        assert(said.length === 2 && said[1].lang === "ms-MY" && said[1].text === card.dataset.a, `${tag} after the interruption the alt line is read in the alt voice`);
        card.querySelector(".tx").click(); card.querySelector(".alt .at").click(); card.querySelector(".tx").click();
        await wait(250);
        assert(said.length === 3 && said[2].lang === "id-ID" && said[2].text === card.dataset.t, `${tag} after quick taps only the last one is read (got ${said.slice(2).map(u => u.lang).join(",")})`);
        await wait(400);
        assert(!card.classList.contains("on"), `${tag} the highlight goes when reading ends`);
      }
    }
  }

  // A prefix chip whose prefix+stem+ending is not the word must stop the build.
  {
    const src = path.join(root, "tests/fixtures/course-latin");
    const bad = fs.mkdtempSync(path.join(os.tmpdir(), "fixture-latin-bad-"));
    for (const f of fs.readdirSync(src)) fs.copyFileSync(path.join(src, f), path.join(bad, f));
    const items = JSON.parse(fs.readFileSync(path.join(bad, "items.json"), "utf8"));
    items[2].m[0].pre = "me";
    fs.writeFileSync(path.join(bad, "items.json"), JSON.stringify(items));
    const run = spawnSync("python3", [path.join(root, "tools/course-engine/build.py"), "--course", bad, "--out", fs.mkdtempSync(path.join(os.tmpdir(), "fixture-latin-bad-out-"))], { encoding: "utf8" });
    assert(run.status !== 0 && /stem\+end must equal the word/.test(run.stderr), "[fixture course-latin] a prefix chip that does not spell the word must fail the build");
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
