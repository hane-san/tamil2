"""ネイティブ確認の一覧（docs/languages/review-<course>.md）を作る。

使い方: python3 tools/course-engine/review_list.py --course nepali           # 作り直す
        python3 tools/course-engine/review_list.py --course nepali --check   # 最新かだけ確かめる

確かめてほしい形は tools/<course>/review.json に書く:
  [{"label": "見出し", "why": "なぜ確信度が低いか", "pattern": "正規表現（現地文字の列に当てる）",
    "lessons": [9]}]   # lessons は任意（その課の例文だけに絞る）
例文は生成物の cards.json から拾うので、例文が変われば一覧も変わる（--check が検査で止める）。
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, arg, course_dir, load_cfg

name = arg("--course")
course = course_dir(name)
cfg = load_cfg(course)
spec = json.load(open(os.path.join(course, "review.json"), encoding="utf-8"))
cards = json.load(open(os.path.join(ROOT, cfg["outDir"], "cards.json"), encoding="utf-8"))

out = [f"# ネイティブ確認の一覧：{cfg['label']}", "",
       f"生成：`python3 tools/course-engine/review_list.py --course {name}`（手で直さない。確かめたい形は `tools/{name}/review.json` に足す）。",
       "状態はすべて「機械検査済み・ネイティブ確認待ち」。確認した結果は監査記録に書き、例文を直すときは原稿（`items.json`）を直して作り直す。", ""]
total = 0
for s in spec:
    rx = re.compile(s["pattern"])
    hits = [c for c in cards if rx.search(c["t"]) and ("lessons" not in s or c["L"] in s["lessons"])]
    total += len(hits)
    out += [f"## {s['label']}（{len(hits)}文）", "", s["why"], ""]
    if hits:
        if cfg.get("latin"):  # ラテン文字の言語はローマ字の層がないので、カナ（と並べる言語）を示す
            alt = cfg.get("alt", {}).get("label")
            out += [f"| 番号 | 文 | カナ |{f' {alt} |' if alt else ''} 訳 |", "|---|---|---|" + ("---|" if alt else "") + "---|"]
            out += [f"| {c['id']} | {c['t']} | {c['k']} |{f' {c.get(chr(97), chr(8212))} |' if alt else ''} {c['j']} |" for c in hits]
        else:
            out += ["| 番号 | 文 | ローマ字 | 訳 |", "|---|---|---|---|"]
            out += [f"| {c['id']} | {c['t']} | {c['r']} | {c['j']} |" for c in hits]
    else:
        out += ["（今の例文には出てこない）"]
    out.append("")
out.insert(4, f"確認してほしい形：{len(spec)}種類、のべ{total}文。")
text = "\n".join(out)
path = os.path.join(ROOT, "docs", "languages", f"review-{name}.md")
if "--check" in sys.argv:
    current = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if current != text:
        print(f"{os.path.relpath(path, ROOT)} が例文と合っていません。python3 tools/course-engine/review_list.py --course {name} で作り直してください。"); sys.exit(1)
    print(f"{os.path.relpath(path, ROOT)}：最新（{total}文）"); sys.exit(0)
open(path, "w", encoding="utf-8").write(text)
print(f"{os.path.relpath(path, ROOT)}：{len(spec)}種類、{total}文")
