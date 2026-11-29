"""tools/russian/sentences.txt から items.json を作る（第2列・第3列は ruphon.py が決定論的に作る）。

使い方: python3 tools/russian/make_items.py           # items.json を作り直す
        python3 tools/russian/make_items.py --check   # 最新か・強勢の約束を守っているかだけ確かめる

sentences.txt の書き方:
  # 1 | セットの題                       ← セットの見出し（番号と題）
  文 | 訳 | 分解訳 [| チップ ; チップ ...] [| s=入れ替えたスロット]
  分解訳の中のキリル文字の語は、自動でローマ字に置き換わる。
  チップ: 語=語幹|語尾<原形:タグ  末尾に ! で「この課で習う」、~ で「語幹が変わる」（例 кни́гу=кни́г|у<кни́га:対格・単・女!）
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ruphon import sentence_roman, sentence_kana, stress_problem, WORD, roman, kana

src = os.path.join(HERE, "sentences.txt")
items, bad = [], []
set_no, set_title = None, None
for n, line in enumerate(open(src, encoding="utf-8"), 1):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("//"):
        continue
    if line.startswith("# "):
        num, title = line[2:].split(" | ", 1)
        set_no, set_title = int(num), title.strip()
        continue
    parts = [p.strip() for p in line.split(" | ")]
    if len(parts) < 3:
        bad.append(f"{n}: 欄が足りない: {line}"); continue
    target, ja, gloss = parts[:3]
    for w in WORD.findall(target):
        why = stress_problem(w)
        if why:
            bad.append(f"{n}: {w}: {why}")
    item = {"no": len(items) + 1, "set": set_no, "setTitle": set_title, "target": target,
            "roman": sentence_roman(target), "katakana": sentence_kana(target), "ja": ja,
            "gloss": WORD.sub(lambda m: sentence_roman(m.group(0)), gloss)}
    for extra in parts[3:]:
        if extra.startswith("s="):
            item["swap"] = extra[2:]
            continue
        chips = []
        for c in extra.split(" ; "):
            m = re.fullmatch(r"(.+?)=(.*?)\|(.*?)<(.+?):(.+?)([!~]*)", c.strip())
            if not m:
                bad.append(f"{n}: チップの書き方: {c}"); continue
            w, stem, end, lemma, tag, flags = m.groups()
            toks = [t.strip("?,.!") for t in target.split()]
            cap = w[:1].upper() + w[1:]
            if w not in toks and cap in toks:  # 文頭の大文字に合わせる（原形は小文字のまま）
                w = cap
                if stem: stem = stem[:1].upper() + stem[1:]
                else: end = end[:1].upper() + end[1:]
            if w not in toks:
                bad.append(f"{n}: チップの語が文にない: {w}"); continue
            chip = {"w": w, "lemma": lemma, "stem": stem, "end": end, "tag": tag}
            if "!" in flags: chip["new"] = True
            if "~" in flags: chip["alt"] = True
            chips.append(chip)
        item["m"] = chips
    if set_no is None:
        bad.append(f"{n}: セットの見出しより前に文がある")
    items.append(item)
# 規格書（docs/languages/kana-ru.md）§8 の実例検証セットと実装が一致するか。
spec = os.path.join(HERE, "..", "..", "docs", "languages", "kana-ru.md")
spec_text = open(spec, encoding="utf-8").read()
section = spec_text[spec_text.index("## 8."):spec_text.index("## 9.")]
rows = re.findall(r"^\| ([\u0400-\u04FF][^|]*?) \| ([^|]+?) \| ([^|]+?) \| [^|]+ \|$", section, re.M)
if len(rows) < 20:
    bad.append(f"規格書の検証セットが読めない（{len(rows)}行）")
for w, r, k in rows:
    if roman(w) != r or kana(w) != k:
        bad.append(f"規格書§8と実装が違う: {w} 規格 {r}／{k}・実装 {roman(w)}／{kana(w)}")
seen = {}
for it in items:
    if it["target"] in seen:
        bad.append(f"重複: {it['target']}（{seen[it['target']]}・{it['no']}）")
    seen[it["target"]] = it["no"]
if bad:
    print("\n".join(bad)); sys.exit(1)
text = json.dumps(items, ensure_ascii=False, indent=1) + "\n"
path = os.path.join(HERE, "items.json")
if "--check" in sys.argv:
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
        print("tools/russian/items.json が sentences.txt と合っていません。python3 tools/russian/make_items.py で作り直してください。"); sys.exit(1)
    print(f"items.json：最新（{len(items)}文）"); sys.exit(0)
open(path, "w", encoding="utf-8").write(text)
print(f"items.json：{len(items)}文、セット {sorted(set(i['set'] for i in items))}")
