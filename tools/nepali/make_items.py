"""ネパール語コースの例文 items.json を、公開済みの600文を固めた source.json から作る。

使い方: python3 tools/nepali/make_items.py           # items.json と migrate.json を書く
        python3 tools/nepali/make_items.py --check   # 書かずに、両方が最新かだけを確かめる

source.json は v5.19 までの公開版（全15課・30セット・600文）の items.json をそのまま固めたもの。
ここでは語形・読み・カナ・訳・分解訳を一つも変えない。行うのは次の四つだけ：
  1. 課への割り当て：grammar.py が文ごとに使っている文法項目を判定し、いちばん後ろの課の項目の欄へ置く
     （課 N の文は課 N までの文法だけでできている）。
  2. 層の検査：文字・ローマ字・カナの語数が揃うこと、同じ綴りに同じローマ字・カナ（一語形一読み）。
  3. 第0課の単語カード：語・読み・カナは例文の中のその語から取り、意味は分解訳の訳の頭と一致させる。
  4. 学習記録の移行表 migrate.json：新しい課ごとに、その文がどの旧課（ne600: の全15課）から来たか。
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grammar as G  # noqa: E402

SRC = json.load(open(os.path.join(HERE, "source.json"), encoding="utf-8"))

# 旧版（ne600:、全15課）の課の並びと、各課のセット番号（source.json の set）。学習記録の移行はこの課番号から行う。
OLD_ORDER = [[5], [3], [1, 2], [7], [6, 4], [21, 22], [8], [11, 12, 13, 15], [9, 10, 14], [23, 24],
             [17, 18], [19, 20], [25, 26, 27], [28], [16, 29, 30]]
OLD_LESSON = {s: L for L, sets in enumerate(OLD_ORDER) for s in sets}

# 第0課（文字と発音）の単語カード：（文字, 意味）。読み・カナは例文の中のその語から取る。
WORD_CARDS = [
    ("घर", "家"), ("पसल", "店"), ("चिया", "お茶"), ("किताब", "本"), ("पानी", "水"), ("साथी", "友達"),
    ("नाम", "名前"), ("कोठा", "部屋"), ("फोन", "電話"), ("जापान", "日本"), ("बस", "バス"), ("दाइ", "兄"),
    ("भात", "ごはん"),
]
PUNCT = "।?!,.？！、。"


def words(s):
    return re.sub("[" + re.escape(PUNCT) + "]", "", s).split()


def set_id(lesson, part):
    """新しい課の欄の番号：(課＋1)×10＋欄（1から）。"""
    return (lesson + 1) * 10 + part + 1


def lesson_units(L):
    return [u for u, l, _ in G.UNITS if l == L]


def build():
    assert len(SRC) == 600 and len({e["target"] for e in SRC}) == 600, "source.json must hold the 600 published sentences"
    roman, kana, items = {}, {}, []
    for e in SRC:
        t, r, k = words(e["target"]), words(e["roman"]), words(e["katakana"])
        assert len(t) == len(r) == len(k), f"layers do not align: {e['no']}"
        assert all(unicodedata.normalize("NFC", e[f]) == e[f] for f in ("target", "roman", "katakana", "ja")), f"not NFC: {e['no']}"
        for w, a, b in zip(t, r, k):
            assert roman.setdefault(w, a) == a and kana.setdefault(w, b) == b, f"one form, one reading: {w} ({e['no']})"
        tags = G.tag_sentence(e["roman"])
        lesson, unit = G.lesson_of(tags)
        assert lesson >= 1, f"every sentence belongs to lesson 1 or later: {e['no']}"
        items.append({"no": e["no"], "set": set_id(lesson, lesson_units(lesson).index(unit)), "setTitle": G.UNIT_TITLE[unit],
                      "target": e["target"], "roman": e["roman"], "katakana": e["katakana"], "ja": e["ja"], "gloss": e["gloss"],
                      "unit": unit, "tags": sorted(tags, key=lambda u: G.UNIT_ORDER[u]), "old": OLD_LESSON[e["set"]]})

    # 第0課の単語カード（語形・読み・カナ・意味はすべて例文から）
    cards = []
    for w, mean in WORD_CARDS:
        it = next((x for x in items if w in words(x["target"])), None)
        assert it, f"word card {w} must appear in an example sentence"
        i = words(it["target"]).index(w)
        pr, ka = words(it["roman"])[i], words(it["katakana"])[i]
        means = [p.split(" ", 1)[1] for x in items for p in x["gloss"].split("｜") if p.split(" ")[0] == pr and " " in p]
        assert any(m.startswith(mean) for m in means), f"word card {w} meaning {mean} must start a gloss meaning: {means}"
        cards.append({"set": set_id(0, 0), "setTitle": G.UNIT_TITLE["W0"], "target": w, "roman": pr, "katakana": ka,
                      "ja": mean, "gloss": f"{pr} {mean}", "unit": "W0", "tags": [], "old": 0, "word": 1})
    # 課・欄の順、その中は元の番号の順
    return cards + sorted(items, key=lambda x: (x["set"], x["no"]))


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
    for old in range(len(OLD_ORDER)):
        best = max((lessons[L].get(str(old), 0), -L) for L in range(n))
        last[str(old)] = 0 if old == 0 else -best[1]
    return {"from": "ne600:", "lessons": lessons, "last": last}


if __name__ == "__main__":
    items = build()
    outputs = {
        "items.json": json.dumps(items, ensure_ascii=False, indent=0) + "\n",
        "migrate.json": json.dumps(migration(items), ensure_ascii=False, indent=0) + "\n",
    }
    if "--check" in sys.argv:
        stale = [n for n, text in outputs.items()
                 if not os.path.exists(os.path.join(HERE, n)) or open(os.path.join(HERE, n), encoding="utf-8").read() != text]
        if stale:
            print(f"{'・'.join(stale)} が source.json と合っていません。python3 tools/nepali/make_items.py で作り直してください。")
            sys.exit(1)
        print(f"items.json: {len(items)} 件（最新）")
        sys.exit(0)
    for n, text in outputs.items():
        open(os.path.join(HERE, n), "w", encoding="utf-8").write(text)
    per = {}
    for it in items:
        per[G.UNIT_LESSON[it["unit"]]] = per.get(G.UNIT_LESSON[it["unit"]], 0) + 1
    print(f"items.json: {len(items)} 件（課ごと {[per.get(L, 0) for L in range(len(G.LESSONS))]}）")
