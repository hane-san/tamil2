// SessionStart hook: show the next tasks and the latest work log entry so a new session starts in context.
import fs from "node:fs";
import path from "node:path";

const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();
const read = rel => { try { return fs.readFileSync(path.join(root, rel), "utf8"); } catch { return ""; } };
const section = (text, heading) => {
  const start = text.indexOf(heading);
  if (start < 0) return "";
  const rest = text.slice(start + heading.length);
  const next = rest.search(/\n## /);
  return (next < 0 ? rest : rest.slice(0, next)).trim();
};
const roadmap = section(read("docs/ROADMAP.md"), "## 次にやること");
const log = read("docs/WORKLOG.md");
const firstEntry = (log.match(/\n### [\s\S]*?(?=\n### |$)/) || [""])[0].trim();
const out = [
  "【tamil2 セッション開始メモ】会話はゆるふわお嬢様口調で。詳細は CLAUDE.md。",
  roadmap && `■ 次にやること（docs/ROADMAP.md）\n${roadmap}`,
  firstEntry && `■ 直近の作業（docs/WORKLOG.md）\n${firstEntry}`,
].filter(Boolean).join("\n\n");
console.log(out);
