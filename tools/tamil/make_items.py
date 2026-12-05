"""タミル語コースの例文 items.json を、教科書から固めた source.json から作る。

使い方: python3 tools/tamil/make_items.py           # items.json を書く
        python3 tools/tamil/make_items.py --check   # 書かずに、items.json が最新かだけを確かめる

source.json は v5.15 の文法教科書（第0部・第1〜20課・補講A〜H）の監査済みデータ。
ここでは語形を一つも作らない。行うのは次の四つだけ：
  1. 課への割り当て（UNITS の順。課の順序＝前提の順序）
  2. 分解訳（gloss）の組み立て：語ごとに「発音ローマ字 意味〈直訳〉」。
     意味はその文の形態素の訳 → なければ他の文の同じ語の訳 → なければ直訳の該当部分。
  3. 層の検査：文字・ローマ字・カナの語数が揃うこと。
  4. 一語形一読み：同じ綴りに別のローマ字・カナが付いた文は、後から出た方を外して報告する。
     同じ文が二度出たら、先に出た方だけを残す。
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = json.load(open(os.path.join(HERE, "source.json"), encoding="utf-8"))
UNIT = {u["key"]: u for u in SRC["units"]}

# 課（L）ごとの単元。教科書の第N課は Ln、補講は A〜H、第0部は P0。
LESSONS = [
    ["P0"], ["L1"], ["L2"], ["L3"], ["L4"], ["L5"], ["L6"],
    ["L7", "L8"], ["L9"], ["L10", "L11"], ["L12", "L13"],
    ["L14", "A"], ["L15", "B"], ["L16", "C", "D"], ["L17", "L18"],
    ["E", "F"], ["L19"], ["L20"], ["G", "H"],
]
# 例文の組の題（カードの欄の見出し）。省略時は教科書の題。
SET_TITLE = {
    "P0": "名詞の役割を一望する",
}
PUNCT = "?!,.？！、。"
# source.json は凍結したまま、層の食い違いだけをここで直す（理由は TAMIL_COURSE_AUDIT.md）。
# {文の id: {欄: (直す前, 直した後)}}。直す前の値が source.json と違えば止まる。
CORRECTIONS = {
    # 対格 -ai の登録発音は -e（APPROVED_RULES の enne・ade と同じ）。カナも ネーラッテ（短い テ）。
    "sg-08": {"pr": ("avanga rayil nērattē māttinānga.", "avanga rayil nēratte māttinānga.")},
}


def words(s):
    return re.sub("[" + re.escape(PUNCT) + "]", "", s).split()


def end_ja(s):
    s = s.strip()
    return s if s and s[-1] in "。？！?!" else s + "。"


def with_lit(mean, lp):
    """直訳が形の内訳（「家・到達」「行く・現在・私」のように・で区切ったもの）を足すときだけ〈〉で添える。"""
    return f"{mean}〈{lp}〉" if lp and "・" in lp and lp != mean else mean


def morph_groups(t, morph):
    """形態素（句・語・接尾辞）を語の並びに対応させる。
    形態素は次のどれか：語と一致する／複数の語と一致する（句）／語の頭に当たる（後ろに接尾辞が続く）／
    直前の語の続き（-ன்னு のような接尾辞）。対応が付かなければ None。
    返り値：[(語の始まり, 語の終わり, [形態素の番号…])]"""
    groups, pos, open_ = [], 0, False
    for i, m in enumerate(morph):
        toks = words(m[0])
        head = pos < len(t) and toks and t[pos:pos + len(toks) - 1] == toks[:-1] and pos + len(toks) <= len(t)
        last = t[pos + len(toks) - 1] if head else ""
        if head and last == toks[-1]:
            groups.append([pos, pos + len(toks), [i]]); pos += len(toks); open_ = False
        elif head and last.startswith(toks[-1].rstrip("்")) and len(last) > len(toks[-1].rstrip("்")):
            groups.append([pos, pos + len(toks), [i]]); pos += len(toks); open_ = True
        elif open_:
            groups[-1][2].append(i)
        else:
            return None
    # 語の頭だけの形態素で終わった語（続きの接尾辞がない）は対応なしとする
    if pos != len(t) or any(len(g[2]) == 1 and g[1] - g[0] >= 1 and t[g[1] - 1] != words(morph[g[2][0]][0])[-1] for g in groups):
        return None
    return groups


def gloss(e, t, r, lexicon):
    """分解訳の各区切り（｜で結ぶ）。作れなければ None。"""
    lit = [p.strip() for p in e["lit"].split("＋")] if e.get("lit") else []
    morph = e.get("morph")
    if morph:
        groups = morph_groups(t, morph)
        if groups:
            lm = lit if len(lit) == len(morph) else []
            out = []
            for a, b, ms in groups:
                mean = "＋".join(with_lit(morph[i][1], lm[i] if lm else "") for i in ms)
                if not mean:
                    return None
                out.append(" ".join(r[a:b]) + " " + mean)
            return out
    lw = lit if len(lit) == len(t) else []
    out = []
    for i, (w, rw) in enumerate(zip(t, r)):
        mean = lexicon.get(w)
        lp = lw[i] if lw else ""
        if not mean and not lp:
            return None
        out.append(f"{rw} {with_lit(mean, lp) if mean else lp}")
    return out


def build():
    order = []  # (set id, title, sentence)
    for L, keys in enumerate(LESSONS):
        for k in keys:
            u = UNIT[k]
            base = (list(UNIT).index(k) + 1) * 10
            order.append((base + 1, SET_TITLE.get(k, u["nav"]), u["examples"]))
            # ドリルの正解のうち、文になっているもの（空欄補充の一語だけの答えは除く）
            scene = u.get("scenes", []) + [d for d in u.get("drills", []) if d["ta"][-1] in ".?"]
            if scene:
                order.append((base + 2, f"場面で使う（{u['nav']}）", scene))

    # 他の文の形態素から引く語の意味（先に出た訳を使う）
    lexicon = {}
    for _, _, ss in order:
        for e in ss:
            for m in e.get("morph", []):
                w = m[0].strip(PUNCT)
                if m[1] and w not in lexicon:
                    lexicon[w] = m[1]

    roman, kana, seen = {}, {}, set()
    items, report = [], []
    fixed = set()
    for set_id, title, ss in order:
        for e in ss:
            if e["id"] in CORRECTIONS:
                e = dict(e)
                for field, (old, new) in CORRECTIONS[e["id"]].items():
                    assert e[field] == old, f"correction for {e['id']}.{field} no longer matches source.json"
                    e[field] = new
                fixed.add(e["id"])
            t, r, k = words(e["ta"]), words(e["pr"]), words(e["kana"])
            assert len(t) == len(r) == len(k) == len(words(e["sr"])), f"layers do not align: {e['id']}"
            assert all(unicodedata.normalize("NFC", e[f]) == e[f] for f in ("ta", "sr", "pr", "kana", "ja")), f"not NFC: {e['id']}"
            assert "D" not in (e.get("conf") or ""), f"confidence D is not published: {e['id']}"
            if e["ta"] in seen:
                report.append(f"重複のため外す {e['id']}: {e['ta']}")
                continue
            clash = [w for w, a, b in zip(t, r, k) if roman.get(w, a) != a or kana.get(w, b) != b]
            if clash:
                report.append(f"一語形一読みに反するため外す {e['id']}: " + "、".join(f"{w}（{roman[w]}／{kana[w]}）" for w in clash))
                continue
            parts = gloss(e, t, r, lexicon)
            if not parts:
                report.append(f"分解訳を作れないため外す {e['id']}: {e['ta']}")
                continue
            seen.add(e["ta"])
            for w, a, b in zip(t, r, k):
                roman[w], kana[w] = a, b
            # roman（カードに出す層）は発音ローマ字。structuredRoman は層の検査用（ハイフンを除くと文字の厳密転写）。
            items.append({"set": set_id, "setTitle": title, "target": e["ta"], "roman": e["pr"], "structuredRoman": e["sr"],
                          "pronunciationRoman": e["pr"], "katakana": e["kana"],
                          "ja": end_ja(e["ja"]), "gloss": "｜".join(parts), "src": e["id"]})
    assert fixed == set(CORRECTIONS), f"corrections not applied: {set(CORRECTIONS) - fixed}"
    return items, report


if __name__ == "__main__":
    items, report = build()
    path = os.path.join(HERE, "items.json")
    text = json.dumps(items, ensure_ascii=False, indent=0) + "\n"
    if "--check" in sys.argv:
        current = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        if current != text:
            print("items.json が source.json と合っていません。python3 tools/tamil/make_items.py で作り直してください。")
            sys.exit(1)
        print(f"items.json: {len(items)} 文（最新）")
        sys.exit(0)
    open(path, "w", encoding="utf-8").write(text)
    print(f"items.json: {len(items)} 文")
    for line in report:
        print("  " + line)
