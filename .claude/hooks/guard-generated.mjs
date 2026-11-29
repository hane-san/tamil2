// PreToolUse hook: stop direct edits to generated course files (they are built by tools/course-engine).
import fs from "node:fs";
import path from "node:path";

let input = "";
for await (const chunk of process.stdin) input += chunk;
let file = "";
try { file = JSON.parse(input)?.tool_input?.file_path || ""; } catch { process.exit(0); }
if (!file) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();
const rel = path.relative(root, path.resolve(root, file)).split(path.sep).join("/");
const toolsDir = path.join(root, "tools");
const outDirs = fs.existsSync(toolsDir)
  ? fs.readdirSync(toolsDir).flatMap(d => {
      const cfg = path.join(toolsDir, d, "course.json");
      try { return [JSON.parse(fs.readFileSync(cfg, "utf8")).outDir]; } catch { return []; }
    })
  : [];
if (outDirs.some(dir => rel === `${dir}/index.html` || rel === `${dir}/cards.json`)) {
  console.error(`${rel} は生成物です。tools/<course>/ の原稿か tools/course-engine/ を直してから、python3 tools/course-engine/build.py --course <course> で作り直してください。`);
  process.exit(2);
}
process.exit(0);
