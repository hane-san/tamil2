"""例文（items.json）から「語 → ローマ字」の対応表 lex.json を作る。

使い方: python3 tools/course-engine/make_lex.py --course nepali
同じ語に違うローマ字が付いていたら止まる（一語形一読みの違反）。
解説だけに出てくる語は content.py の MAN に手で足す。
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
name = sys.argv[sys.argv.index("--course") + 1]
course = os.path.join(ROOT, "tools", name)
items = json.load(open(os.path.join(course, "items.json")))
strip = lambda s: re.sub(r"[।?,.!？]", "", s).split()
lex, bad = {}, []
for it in items:
    t, r = strip(it["target"]), strip(it["roman"])
    if len(t) != len(r):
        bad.append(f"語数が合わない: {it['target']}")
        continue
    for a, b in zip(t, r):
        if a in lex and lex[a] != b:
            bad.append(f"{a}: {lex[a]} / {b}")
        lex.setdefault(a, b)
if bad:
    print("\n".join(bad)); sys.exit(1)
json.dump(lex, open(os.path.join(course, "lex.json"), "w"), ensure_ascii=False, indent=0)
print(f"lex.json: {len(lex)} 語")
