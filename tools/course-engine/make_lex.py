"""例文（items.json）から「語 → ローマ字」の対応表 lex.json を作る。

使い方: python3 tools/course-engine/make_lex.py --course nepali
        python3 tools/course-engine/make_lex.py --course nepali --check   # 書かずに、lex.json が最新かだけを確かめる
同じ語に違うローマ字が付いていたら止まる（一語形一読みの違反）。
解説だけに出てくる語は content.py の MAN に手で足す。
句読点は defaults.json の既定に course.json の punct を重ねたもの。
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, course_dir, load_cfg, punct, words

course = course_dir(arg("--course"))
cfg = load_cfg(course)
table = punct(cfg)
items = json.load(open(os.path.join(course, "items.json"), encoding="utf-8"))
lex, bad = {}, []
# pair（並べるもう一つの言語）の文も同じ表に入れる。文字が違うので、二つの言語の語がぶつかることはない
rows = [] if cfg.get("latin") else [(it["target"], it["roman"]) for it in items] + [(it["pair"]["target"], it["pair"]["roman"]) for it in items if it.get("pair")]
for target, roman in rows:  # ラテン文字の言語はローマ字の表を持たない（lex.json は空）
    t, r = words(target, table), words(roman, table)
    if len(t) != len(r):
        bad.append(f"語数が合わない: {target}")
        continue
    for a, b in zip(t, r):
        if a in lex and lex[a] != b:
            bad.append(f"{a}: {lex[a]} / {b}")
        lex.setdefault(a, b)
if bad:
    print("\n".join(bad)); sys.exit(1)
path = os.path.join(course, "lex.json")
if "--check" in sys.argv:
    current = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
    if current != lex:
        print(f"lex.json が例文と合っていません。python3 tools/course-engine/make_lex.py --course {arg('--course')} で作り直してください。"); sys.exit(1)
    print(f"lex.json: {len(lex)} 語（最新）"); sys.exit(0)
json.dump(lex, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"lex.json: {len(lex)} 語")
