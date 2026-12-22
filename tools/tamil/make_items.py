"""タミル語コースの例文 items.json を、教科書から固めた source.json から作る。

使い方: python3 tools/tamil/make_items.py           # items.json と migrate.json を書く
        python3 tools/tamil/make_items.py --check   # 書かずに、両方が最新かだけを確かめる

source.json は v5.15 の文法教科書（第0部・第1〜20課・補講A〜H）の監査済みデータ。
ここでは語形を一つも作らない。行うのは次の五つだけ：
  1. 課への割り当て：grammar.py が文ごとに使っている文法項目を判定し、先取りのない課のうち
     一番早い課へ置く（PLACE の文だけは、それより後ろの課へ）。課の中の欄は grammar.py の BLOCKS
     （解説の見出しの順）で決め、欄の中は語の少ない文から並べる。
  2. 分解訳（gloss）の組み立て：語ごとに「発音ローマ字 意味〈直訳〉」。
     意味はその文の形態素の訳 → なければ他の文の同じ語の訳 → なければ直訳の該当部分。
  3. 層の検査：文字・ローマ字・カナの語数が揃うこと。
  4. 一語形一読み：同じ綴りに別のローマ字・カナが付いた文は、後から出た方を外して報告する。
     同じ文が二度出たら、先に出た方だけを残す（文は OLD_LESSONS の順に読む）。
  5. 学習記録の移行表 migrate.json：新しい課ごとに、その文がどの旧課（v5.17 の全19課）から来たか。
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grammar as G  # noqa: E402

SRC = json.load(open(os.path.join(HERE, "source.json"), encoding="utf-8"))
UNIT = {u["key"]: u for u in SRC["units"]}

# 旧版（v5.17、全19課）の課ごとの単元。教科書の第N課は Ln、補講は A〜H、第0部は P0。
# 文はこの順に読む（重複と一語形一読みは先勝ち）。学習記録の移行もこの課番号から行う。
OLD_LESSONS = [
    ["P0"], ["L1"], ["L2"], ["L3"], ["L4"], ["L5"], ["L6"],
    ["L7", "L8"], ["L9"], ["L10", "L11"], ["L12", "L13"],
    ["L14", "A"], ["L15", "B"], ["L16", "C", "D"], ["L17", "L18"],
    ["E", "F"], ["L19"], ["L20"], ["G", "H"],
]
# 先取りなしで置ける最初の課より後ろの欄へ置く文。{文の id: ユニット}（TAMIL_COURSE_AUDIT.md §改編）
PLACE = {
    # 「〜は良い・大きい」と比べる文（nallā irukku・aḷavukku・mātiri）は、形容・比較の欄で読む
    **{i: "U4-2" for i in ("sb-01", "l16-01", "l16-07", "sp16-05", "sd-03", "sd-04", "sd-05", "sd-10", "sd-11")},
    # 「来るように言った」（不定詞＋coṉṉ-）は、「来て」と言った（引用）と並べて読む
    "l19-05": "U5-5",
}
# 第0課（文字と発音）の単語カード：（文字, 意味）。読み・カナは例文の中のその語から取り、意味は分解訳の訳の頭と一致させる。
WORD_CARDS = [
    ("தண்ணி", "水"), ("பணம்", "お金"), ("வீடு", "家"), ("கடை", "店"), ("காபி", "コーヒー"), ("புத்தகம்", "本"),
    ("கோவில்", "寺院"), ("அம்மா", "母親"), ("தமிழ்", "タミル語"), ("மழை", "雨"), ("பறவை", "鳥"), ("ரயில்", "列車"),
    ("டிக்கெட்", "切符"),
]
WORD_TITLE = "文字と音を見分ける語"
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


def set_id(lesson, part):
    """新しい課の欄の番号：(課＋1)×10＋欄（1から）。"""
    return (lesson + 1) * 10 + part + 1


def place(e, sr):
    """文の文法項目・置くユニット・置く課。"""
    tags = G.tag_sentence(e["ta"], sr, e["ja"])
    unlock = G.unlock_lesson(tags)
    units = G.LESSONS[unlock][2]
    unit = units[max(units.index(G.TAGS[t][0]) for t in tags if G.TAGS[t][0] in units)]
    if e["id"] in PLACE:
        unit = PLACE[e["id"]]
        assert G.UNIT_LESSON[unit] >= unlock, f"PLACE would teach {e['id']} before its grammar (lesson {unlock})"
    return sorted(tags), unit, G.UNIT_LESSON[unit]


def build():
    order = []  # (旧課, sentences)
    for L, keys in enumerate(OLD_LESSONS):
        for k in keys:
            u = UNIT[k]
            order.append((L, k, u["examples"]))
            # ドリルの正解のうち、文になっているもの（空欄補充の一語だけの答えは除く）
            scene = u.get("scenes", []) + [d for d in u.get("drills", []) if d["ta"][-1] in ".?"]
            if scene:
                order.append((L, k, scene))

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
    for old_lesson, key, ss in order:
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
            tags, unit, lesson = place(e, e["sr"])
            part, title = G.block(lesson, tags, e["sr"])
            # roman（カードに出す層）は発音ローマ字。structuredRoman は層の検査用（ハイフンを除くと文字の厳密転写）。
            items.append({"set": set_id(lesson, part), "setTitle": title, "target": e["ta"],
                          "roman": e["pr"], "structuredRoman": e["sr"], "pronunciationRoman": e["pr"], "katakana": e["kana"],
                          "ja": end_ja(e["ja"]), "gloss": "｜".join(parts), "src": e["id"],
                          "unit": unit, "tags": tags, "old": old_lesson})
    assert fixed == set(CORRECTIONS), f"corrections not applied: {set(CORRECTIONS) - fixed}"

    # 第0課の単語カード（語形・読み・カナ・意味はすべて例文から）
    words_ = []
    for n, (w, mean) in enumerate(WORD_CARDS, 1):
        hit = next(((it, words(it["target"]).index(w)) for it in items if w in words(it["target"])), None)
        assert hit, f"word card {w} must appear in an example sentence"
        it, i = hit
        pr, sr, ka = words(it["roman"])[i], words(it["structuredRoman"])[i], words(it["katakana"])[i]
        means = [p.split(" ", 1)[1] for x in items for p in x["gloss"].split("｜") if p.split(" ")[0] == pr and " " in p]
        assert any(m.startswith(mean) for m in means), f"word card {w} meaning {mean} must start a gloss meaning: {means}"
        words_.append({"set": set_id(0, 0), "setTitle": WORD_TITLE, "target": w, "roman": pr, "structuredRoman": sr,
                       "pronunciationRoman": pr, "katakana": ka, "ja": mean, "gloss": f"{pr} {mean}", "src": f"w0-{n:02d}",
                       "unit": "S0", "tags": [], "old": 0, "word": 1})
    # 課・欄の順、その中は語の少ない文から（同じ語数なら文を読んだ順）
    items = words_ + sorted(items, key=lambda x: (x["set"], len(words(x["target"]))))
    for L, bs in G.BLOCKS.items():
        got = {it["set"] for it in items}
        assert all(set_id(L, i) in got for i in range(len(bs))), f"lesson {L} has an empty block"
    return items, report


def migration(items):
    """学習記録の移行表（app.js の migrate）。
    lessons[新しい課] = {旧課: 文の数}。旧課で「終えた」課から来た文が 2/3 以上なら、新しい課も終えた扱いにする。
    last[旧課] = 新しい課：旧課の文がいちばん多く入った課（同数なら早い課）。旧第0課は新第0課。"""
    n = len(G.LESSONS)
    lessons = [{} for _ in range(n)]
    for it in items:
        L = G.UNIT_LESSON[it["unit"]]
        lessons[L][str(it["old"])] = lessons[L].get(str(it["old"]), 0) + 1
    last = {}
    for old in range(len(OLD_LESSONS)):
        got = [(lessons[L].get(str(old), 0), -L) for L in range(n)]
        best = max(got)
        last[str(old)] = 0 if old == 0 else -best[1]
    return {"from": "tagr:", "lessons": lessons, "last": last}


def chapter_lessons(items):
    """旧教科書の住所（textbook.html の #ch=N・#supp=X）→ その章の文がいちばん多く入った新しい課（同数なら早い課）。
    第0部（文字と名詞格の早見）は第0課（文字と発音）。"""
    out = {}
    for key in UNIT:
        srcs = {e["id"] for e in UNIT[key]["examples"] + UNIT[key].get("scenes", []) + UNIT[key].get("drills", [])}
        got = {}
        for it in items:
            if it["src"] in srcs:
                L = G.UNIT_LESSON[it["unit"]]
                got[L] = got.get(L, 0) + 1
        out[key] = 0 if key == "P0" else min(got, key=lambda L: (-got[L], L))
    return out


if __name__ == "__main__":
    items, report = build()
    outputs = {
        "items.json": json.dumps(items, ensure_ascii=False, indent=0) + "\n",
        "migrate.json": json.dumps(migration(items), ensure_ascii=False, indent=0) + "\n",
    }
    if "--chapters" in sys.argv:
        print(json.dumps(chapter_lessons(items)))
        sys.exit(0)
    if "--check" in sys.argv:
        stale = [n for n, text in outputs.items()
                 if not os.path.exists(os.path.join(HERE, n)) or open(os.path.join(HERE, n), encoding="utf-8").read() != text]
        if stale:
            print(f"{'・'.join(stale)} が source.json と合っていません。python3 tools/tamil/make_items.py で作り直してください。")
            sys.exit(1)
        print(f"items.json: {len(items)} 文（最新）")
        sys.exit(0)
    for n, text in outputs.items():
        open(os.path.join(HERE, n), "w", encoding="utf-8").write(text)
    print(f"items.json: {len(items)} 文")
    for line in report:
        print("  " + line)
