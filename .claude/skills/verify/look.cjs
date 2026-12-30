// 教材を本物のブラウザ（幅390pxのスマートフォン相当）で開き、見た目と読み上げを確かめる道具。
//   node .claude/skills/verify/look.cjs 'nepali/#l3' /tmp/shot.png     開いて撮り、壊れていないかを報告
// 操作して確かめるときは、使い捨てのスクリプトから open() を使う（SKILL.md に例がある）。
// Playwright は、Claude Code のクラウド環境には入っている。リポジトリの依存には加えない。
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");

const root = path.resolve(__dirname, "../../..");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".webmanifest": "application/manifest+json", ".png": "image/png" };

function serve() {
  const server = http.createServer((req, res) => {
    let file = path.join(root, decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
    if (!fs.existsSync(file)) { res.writeHead(404).end(); return; }
    res.writeHead(200, { "content-type": `${TYPES[path.extname(file)] || "application/octet-stream"}; charset=utf-8` }).end(fs.readFileSync(file));
  });
  return new Promise(resolve => server.listen(0, "127.0.0.1", () => resolve(server)));
}

// ヘッドレスのブラウザに声はないので、代役に「どの言語の声で・何を読んだか」を記録させる。
function fakeVoices(langs) {
  const said = (window.__spoken = []);
  const synth = {
    speaking: false, pending: false, paused: false, onvoiceschanged: null,
    getVoices: () => langs.map(lang => ({ lang, name: lang, localService: true, default: false })),
    addEventListener() {}, removeEventListener() {}, cancel() {}, pause() {}, resume() {},
    speak(u) { said.push({ lang: (u.voice && u.voice.lang) || u.lang, text: u.text }); setTimeout(() => { if (u.onstart) u.onstart({}); if (u.onend) u.onend({}); }, 5); },
  };
  Object.defineProperty(window, "speechSynthesis", { value: synth, configurable: true });
  window.SpeechSynthesisUtterance = function (text) { this.text = text; };
}

async function open(where, { width = 390, height = 844, dark = false, voices = ["ta-IN", "te-IN", "ne-NP", "ru-RU", "id-ID", "ms-MY", "ja-JP"] } = {}) {
  const { chromium } = require("playwright");
  const server = await serve();
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width, height }, isMobile: true, hasTouch: true, deviceScaleFactor: 2, colorScheme: dark ? "dark" : "light", serviceWorkers: "block" });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  page.on("response", r => { if (r.status() >= 400 && r.url().includes("127.0.0.1")) errors.push(`${r.status()} ${new URL(r.url()).pathname}`); });
  await page.addInitScript(fakeVoices, voices);
  await page.goto(`http://127.0.0.1:${server.address().port}/${where.replace(/^\//, "")}`, { waitUntil: "load" });
  await page.waitForTimeout(600);
  return {
    page, errors,
    spoken: () => page.evaluate(() => window.__spoken.splice(0)),
    overflow: () => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
    close: async () => { await browser.close(); server.close(); },
  };
}

module.exports = { open };

if (require.main === module) (async () => {
  const [where = "", shot] = process.argv.slice(2);
  const app = await open(where);
  if (shot) await app.page.screenshot({ path: shot });
  const wide = await app.overflow();
  console.log(`題：${await app.page.title()}\nエラー：${app.errors.length ? app.errors.join(" / ") : "なし"}\n横のはみ出し：${wide}px${shot ? `\n画像：${shot}` : ""}`);
  await app.close();
  process.exit(app.errors.length || wide > 0 ? 1 : 0);
})();
