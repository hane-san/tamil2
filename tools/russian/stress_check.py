"""ロシア語コースの強勢を辞書と照合する（手動で実行する。CI では走らない）。

使い方: python3 tools/russian/stress_check.py --dict DIR [--out FILE]
  DIR には OpenRussian の辞書データ（https://github.com/Badestrand/russian-dictionary の
  nouns.csv・verbs.csv・adjectives.csv・others.csv、CC BY-SA 4.0）を置く。データはリポジトリに入れない。
照合する語：例文（cards.json）、チップの原形、解説（index.html の現地文字。表の語幹＋語尾を含む）。
比べるのは「強勢の位置」（ё は強勢として扱い、辞書が е と書いていても同じ位置なら一致）。単音節語は対象外。
"""
import csv, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "course-engine"))
from common import arg

VOW = "аеёиоуыэюя"
ACUTE = "́"
csv.field_size_limit(10 ** 9)


def canon(word):
    """(е に揃えた素の綴り, 強勢母音の位置 or None)。強勢は ' か U+0301 か ё。"""
    w = word.lower().replace("'", ACUTE).replace("’", ACUTE)
    bare, pos, vi = [], None, -1
    for ch in w:
        if ch == ACUTE:
            if vi >= 0: pos = vi
            continue
        if ch in VOW:
            vi += 1
            if ch == "ё" and pos is None: pos = vi
        bare.append("е" if ch == "ё" else ch)
    return "".join(bare), pos, vi + 1


def load(dirpath):
    index = {}
    cols = {"nouns.csv": None, "verbs.csv": None, "adjectives.csv": None, "others.csv": None}
    for name in cols:
        with open(os.path.join(dirpath, name), encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                for key, val in row.items():
                    if not isinstance(val, str) or not val or key in ("bare", "translations_en", "translations_de", "gender", "partner", "animate",
                                          "indeclinable", "sg_only", "pl_only", "aspect"):
                        continue
                    for part in re.split(r"[,/;()]", val):
                        for tok in part.strip().split():
                            tok = tok.strip("*!?.")
                            if not re.fullmatch(r"[а-яё'’\-]+", tok.lower()):
                                continue
                            b, p, n = canon(tok)
                            if n < 2 or p is None:
                                continue
                            index.setdefault(b, set()).add(p)
    return index


def course_words():
    out = {}
    cards = json.load(open(os.path.join(ROOT, "russian", "cards.json"), encoding="utf-8"))
    for c in cards:
        for t in re.findall(r"[Ѐ-ӿ][Ѐ-ӿ́-]*", c["t"]):
            out.setdefault(t, set()).add(c["id"])
        for m in c.get("m", []):
            out.setdefault(m["lemma"], set()).add(c["id"] + "（原形）")
    page = open(os.path.join(ROOT, "russian", "index.html"), encoding="utf-8").read()
    for span in re.findall(r'<span class="db0" lang="ru"[^>]*>(.*?)</span>', page):
        t = html.unescape(re.sub(r"<[^>]+>", "", span)).strip("?,.!")
        if t and not t.startswith("-"):  # -ее などの語尾の断片は語ではない
            out.setdefault(t, set()).add("解説")
    return out


def main():
    index = load(arg("--dict"))
    ok, bad, missing = [], [], []
    for word, where in sorted(course_words().items()):
        for part in word.split("-"):
            b, p, n = canon(part)
            if n < 2:
                continue
            if b not in index:
                missing.append((part, where)); continue
            (ok if p in index[b] else bad).append((part, where, index[b]))
    lines = [f"照合した語（多音節）：一致 {len(ok)}・食い違い {len(bad)}・辞書になし {len(missing)}", "", "## 食い違い"]
    for w, where, poss in bad:
        b, _, _ = canon(w)
        variants = []
        for p in sorted(poss):
            vi, s = -1, ""
            for ch in b:
                s += ch
                if ch in VOW:
                    vi += 1
                    if vi == p: s += ACUTE
            variants.append(s)
        lines.append(f"- {w}（{'・'.join(sorted(where))[:80]}）→ 辞書：{'／'.join(variants)}")
    lines += ["", "## 辞書になし"] + [f"- {w}（{'・'.join(sorted(where))[:60]}）" for w, where in missing]
    text = "\n".join(lines) + "\n"
    if arg("--out"):
        open(arg("--out"), "w", encoding="utf-8").write(text)
    print(text)


main()
