"""tools/indonesian/sentences.txt から items.json を作る（カナは idphon.py、分解訳は vocab.tsv から決定論的に作る）。

使い方: python3 tools/indonesian/make_items.py           # items.json を作り直す
        python3 tools/indonesian/make_items.py --check   # 最新か・約束を守っているかだけ確かめる

sentences.txt の書き方:
  # 1 | セットの題                         ← セットの見出し（番号と題）
  インドネシア語 | マレー語 | 訳 [| チップ ; チップ ...] [| s=入れ替えたスロット] [| n=分解訳の末尾に付ける注]
  チップ: 語=接頭辞+語幹|接尾辞<原形:タグ  末尾に ! で「この課で習う」、~ で「形が変わる」
          （例 menulis=me+nulis|<tulis:meN-（t が n に）!~ 、bukakan=buka|kan<buka:-kan!）
  分解訳は vocab.tsv の語→意味から作る。表にない語があると止まる（意味を推測で補わない）。
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from idphon import sentence_kana, kana

PUNCT = ".,?!"
JAPANESE = re.compile(r"[ぁ-んァ-ヶ一-龯]")
bad = []

# ---- 語→意味の表 ----
single, multi, used = {}, {}, set()
for n, line in enumerate(open(os.path.join(HERE, "vocab.tsv"), encoding="utf-8"), 1):
    line = line.rstrip("\n")
    if not line or line.startswith("#"):
        continue
    if "\t" not in line:
        bad.append(f"vocab.tsv {n}: タブがない: {line}"); continue
    key, val = line.split("\t", 1)
    table = multi if " " in key else single
    if key.lower() in table:
        bad.append(f"vocab.tsv {n}: 見出しが重なっている: {key}")
    table[key.lower()] = (key, val)


def segment(key, val):
    return val if re.match(r"[A-Za-z]", val) else f"{key} {val}"


def gloss_of(target, n):
    toks = target.split()
    cores = [t.strip(PUNCT) for t in toks]
    segs, i = [], 0
    while i < len(toks):
        for size in (3, 2):
            if i + size <= len(toks) and all(toks[j] == cores[j] for j in range(i, i + size - 1)):
                k = " ".join(cores[i:i + size]).lower()
                if k in multi:
                    used.add(("m", k)); segs.append(segment(*multi[k])); i += size
                    break
        else:
            k = cores[i].lower()
            if k in single:
                used.add(("s", k)); segs.append(segment(*single[k]))
            else:
                bad.append(f"{n}: vocab.tsv に意味がない語: {cores[i]}")
            i += 1
    return "｜".join(segs)


# ---- 例文 ----
items = []
set_no, set_title = None, None
for n, line in enumerate(open(os.path.join(HERE, "sentences.txt"), encoding="utf-8"), 1):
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
    target, alt, ja = parts[:3]
    if JAPANESE.search(target) or JAPANESE.search(alt) or not alt:
        bad.append(f"{n}: インドネシア語・マレー語の欄に日本語がある（または空）: {line}")
    try:
        kn = sentence_kana(target)
    except ValueError as e:
        bad.append(f"{n}: {e}"); continue
    item = {"no": len(items) + 1, "set": set_no, "setTitle": set_title, "target": target, "alt": alt,
            "katakana": kn, "ja": ja, "gloss": gloss_of(target, n)}
    note = ""
    for extra in parts[3:]:
        if extra.startswith("s="):
            item["swap"] = extra[2:]; continue
        if extra.startswith("n="):
            note = extra[2:]; continue
        chips = []
        toks = [t.strip(PUNCT) for t in target.split()]
        for c in extra.split(" ; "):
            m = re.fullmatch(r"(.+?)=(.*?)\|(.*?)<(.+?):(.+?)([!~]*)", c.strip())
            if not m:
                bad.append(f"{n}: チップの書き方: {c}"); continue
            w, left, end, lemma, tag, flags = m.groups()
            pre, stem = left.split("+", 1) if "+" in left else ("", left)
            if w not in toks and w[:1].upper() + w[1:] in toks:  # 文頭の大文字に合わせる（原形は小文字のまま）
                w = w[:1].upper() + w[1:]
                if pre: pre = pre[:1].upper() + pre[1:]
                elif stem: stem = stem[:1].upper() + stem[1:]
                else: end = end[:1].upper() + end[1:]
            if w not in toks:
                bad.append(f"{n}: チップの語が文にない: {w}"); continue
            if pre + stem + end != w:
                bad.append(f"{n}: チップの分け方が語と合わない: {pre}+{stem}+{end} ≠ {w}"); continue
            chip = {"w": w, "lemma": lemma, "stem": stem, "end": end, "tag": tag}
            if pre: chip["pre"] = pre
            if "!" in flags: chip["new"] = True
            if "~" in flags: chip["alt"] = True
            chips.append(chip)
        item["m"] = chips
    if note:
        item["gloss"] += f" ※{note}"
    if set_no is None:
        bad.append(f"{n}: セットの見出しより前に文がある")
    items.append(item)

for kind, table in (("s", single), ("m", multi)):
    for k, (key, _) in table.items():
        if (kind, k) not in used:
            bad.append(f"vocab.tsv: 例文に出てこない見出し（消すか例文を足す）: {key}")

# 規格書（docs/languages/kana-id.md）§8 の実例検証セットと実装が一致するか。
spec = open(os.path.join(HERE, "..", "..", "docs", "languages", "kana-id.md"), encoding="utf-8").read()
section = spec[spec.index("## 8."):spec.index("## 9.")]
rows = re.findall(r"^\| ([A-Za-z][A-Za-z\-]*) \| ([^|]+?) \| [^|]+ \|$", section, re.M)
if len(rows) < 30:
    bad.append(f"規格書の検証セットが読めない（{len(rows)}行）")
for w, k in rows:
    if kana(w) != k:
        bad.append(f"規格書§8と実装が違う: {w} 規格 {k}・実装 {kana(w)}")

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
        print("tools/indonesian/items.json が sentences.txt と合っていません。python3 tools/indonesian/make_items.py で作り直してください。"); sys.exit(1)
    print(f"items.json：最新（{len(items)}文）"); sys.exit(0)
open(path, "w", encoding="utf-8").write(text)
print(f"items.json：{len(items)}文、セット {sorted(set(i['set'] for i in items))}")
