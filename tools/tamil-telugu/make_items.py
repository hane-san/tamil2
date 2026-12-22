"""タミル語×テルグ語コースの例文 items.json を pairs.txt から作る。

使い方: python3 tools/tamil-telugu/make_items.py           # items.json・te_layers.json・確認一覧を書く
        python3 tools/tamil-telugu/make_items.py --check   # 書かずに、どれも最新かだけを確かめる

語形は一つも作らない。行うのは次のことだけ：
  タミル語：文を語に分け、各語を tools/tamil/items.json（監査済み427文。source.json から生成）の登録と照合する。
            登録にない語形があれば止める。ローマ字（発音）・構造ローマ字・カナは登録の読みをそのまま並べる。
            分解訳は ta_words.tsv（この講座のラベル）。分解訳のローマ字は登録の読みと一致しなければ止める。
            427文にない語形は、ta_words.tsv に「Q・ローマ字・カナ・メモ・構造ローマ字」を付けて登録したものだけ使える（確認一覧に載る。2026-12-14 利用者の了承）。
  テルグ語：各語が te_words.tsv に登録されていること（出典 N:… か確認待ち Q）。ローマ字とカナは tephon.py が
            文字から決定論的に作る。分解訳のローマ字がその翻字と一致しなければ止める。
  そのほか：同じ文の重複、使われていない登録（ta_words・te_words）、語数の食い違いで止める。
出力：
  items.json      エンジン用（タミル語が主、テルグ語は "pair"）
  te_layers.json  テルグ語の層の検査用（tools/lang-check/layers_check.py --lang te）
  docs/languages/review-tamil-telugu.md  ネイティブ確認待ち（Q）のテルグ語と、427文にないタミル語の組み合わせの一覧
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from tephon import kana as te_kana, roman as te_roman

PUNCT = "?!,.？！、。"
KANA_PUNCT = {".": "。", "?": "？", "!": "！", ",": "、"}
ZW = "‌‍"


def words(s):
    return re.sub("[" + re.escape(PUNCT) + "]", "", s).split()


def tail(s):
    """文末の句読点（ローマ字側）。"""
    m = re.search("[" + re.escape(PUNCT) + "]+$", s.strip())
    return m.group(0) if m else ""


def nfc(s):
    return unicodedata.normalize("NFC", s)


def read_tsv(name):
    rows = {}
    for n, line in enumerate(open(os.path.join(HERE, name), encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        form = nfc(cols[0].strip())
        assert form not in rows, f"{name}:{n}: 同じ語形が二度登録されています: {form}"
        rows[form] = cols[1:]
    return rows


def gloss_roman(seg):
    """分解訳の一区切り「roman＋roman 意味…」のローマ字部分（＋を外して続けたもの）。"""
    head = seg.split(" ", 1)[0]
    return head.replace("＋", "").replace("+", "")


# ---- タミル語の登録（監査済みの語形と読み） ----
# タミル語コースの追加分（src が ad-。TAMIL_COURSE_AUDIT.md §15）は427文の外なので、土台に入れない
TA_ITEMS = [it for it in json.load(open(os.path.join(ROOT, "tools", "tamil", "items.json"), encoding="utf-8"))
            if not it.get("src", "").startswith("ad-")]
TA = {}
for it in TA_ITEMS:
    t, r, s, k = words(it["target"]), words(it["roman"]), words(it["structuredRoman"]), words(it["katakana"])
    assert len(t) == len(r) == len(s) == len(k), f"tools/tamil/items.json の語数が揃っていません: {it['target']}"
    for i, w in enumerate(t):
        # 発音ローマ字とカナは一語形一読み（tools/tamil の検査が保証）。構造ローマ字は語の区切り方が文で違いうるので、最初の登録を使う
        e = TA.setdefault(w, (r[i], s[i], k[i]))
        assert (e[0], e[2]) == (r[i], k[i]), f"tools/tamil/items.json で一語形二読み: {w}"

TA_GLOSS = read_tsv("ta_words.tsv")
TE_WORDS = read_tsv("te_words.tsv")

errors, used_ta, used_te = [], set(), set()
items, layers, seen_ta, seen_te = [], [], set(), set()
set_no, set_title = None, None
for n, line in enumerate(open(os.path.join(HERE, "pairs.txt"), encoding="utf-8"), 1):
    line = line.rstrip("\n")
    if not line.strip() or (line.startswith("#") and not line.startswith("##")):
        continue
    if line.startswith("##"):
        num, _, title = line[2:].strip().partition("｜")
        set_no, set_title = int(num), title.strip()
        continue
    cols = [c.strip() for c in line.split("｜")]
    if len(cols) < 3 or set_no is None:
        errors.append(f"pairs.txt:{n}: 「タミル語 ｜ テルグ語 ｜ 訳」の形ではありません: {line}")
        continue
    ta, te, ja = nfc(cols[0]), nfc(cols[1]), cols[2]
    swap = next((c[2:] for c in cols[3:] if c.startswith("s=")), "")
    where = f"pairs.txt:{n}"
    if ta in seen_ta: errors.append(f"{where}: タミル語の文が重複しています: {ta}")
    if te in seen_te: errors.append(f"{where}: テルグ語の文が重複しています: {te}")
    seen_ta.add(ta); seen_te.add(te)

    # タミル語
    r, s, k, g = [], [], [], []
    for w in words(ta):
        if w in TA:
            wr, ws, wk = TA[w]
        elif w in TA_GLOSS and len(TA_GLOSS[w]) >= 4 and TA_GLOSS[w][1].strip() == "Q":
            # 427文にない語形（確認待ち）。読みは ta_words.tsv に手で登録し、確認一覧に載せる
            # 構造ローマ字（6列目）は厳密転写をハイフンで区切ったもの。layers_check.py が現地文字と突き合わせる
            wr, wk = TA_GLOSS[w][2].strip(), TA_GLOSS[w][3].strip()
            ws = TA_GLOSS[w][5].strip() if len(TA_GLOSS[w]) > 5 else ""
            if not ws:
                errors.append(f"{where}: ta_words.tsv の確認待ちの語形 {w} に構造ローマ字（6列目）がありません")
        else:
            errors.append(f"{where}: タミル語の語形 {w} は監査済みの427文になく、ta_words.tsv に確認待ち（Q・ローマ字・カナ）の登録もありません")
            continue
        r.append(wr); s.append(ws); k.append(wk)
        if w not in TA_GLOSS:
            errors.append(f"{where}: ta_words.tsv に {w}（{wr}）の分解訳がありません")
            continue
        used_ta.add(w)
        seg = TA_GLOSS[w][0].strip()
        if gloss_roman(seg).lower() != wr.lower():
            errors.append(f"{where}: ta_words.tsv の {w} の分解訳のローマ字 {gloss_roman(seg)} が登録の読み {wr} と違います")
        g.append(seg)
    end = tail(ta)
    ta_item = {"roman": " ".join(r) + end, "structuredRoman": " ".join(s) + end,
               "pronunciationRoman": " ".join(r) + end,  # 427文でも発音の層はローマ字と同じ
               "katakana": " ".join(k) + "".join(KANA_PUNCT.get(c, c) for c in end), "gloss": "｜".join(g)}

    # テルグ語
    tr = te_roman(te)
    tg = []
    for w in words(te):
        if w not in TE_WORDS:
            errors.append(f"{where}: te_words.tsv に {w}（{te_roman(w)}）がありません")
            continue
        used_te.add(w)
        cols_w = TE_WORDS[w]
        seg, src = cols_w[0].strip(), (cols_w[1].strip() if len(cols_w) > 1 else "")
        if not (src == "Q" or src.startswith("N:")):
            errors.append(f"{where}: te_words.tsv の {w} の出典は N:… か Q: {src!r}")
        if gloss_roman(seg) != te_roman(w):
            errors.append(f"{where}: te_words.tsv の {w} の分解訳のローマ字 {gloss_roman(seg)} が翻字 {te_roman(w)} と違います")
        tg.append(seg)
    te_item = {"target": te, "roman": tr, "katakana": te_kana(tr), "gloss": "｜".join(tg)}
    if len(words(te)) != len(words(tr)) or len(words(tr)) != len(words(te_item["katakana"])):
        errors.append(f"{where}: テルグ語の層の語数が揃いません: {te}")

    it = {"set": set_no, "setTitle": set_title, "target": ta, **ta_item, "ja": ja, "pair": te_item}
    if swap:
        it["swap"] = swap
    items.append(it)
    layers.append({"id": f"{set_no}-{len(items)}", "target": te, "roman": tr, "katakana": te_item["katakana"], "ja": ja, "gloss": te_item["gloss"]})

for w in TA_GLOSS:
    if w not in used_ta: errors.append(f"ta_words.tsv の {w} はどの文にも使われていません")
    if w in TA and len(TA_GLOSS[w]) > 1 and TA_GLOSS[w][1].strip():
        errors.append(f"ta_words.tsv の {w} は427文にある語形なので、出典の列（Q）を付けません")
for w in TE_WORDS:
    if w not in used_te: errors.append(f"te_words.tsv の {w} はどの文にも使われていません")
if errors:
    print("\n".join(errors)); sys.exit(1)

# ---- ネイティブ確認待ち（Q）のテルグ語の一覧 ----
qs = [(w, c) for w, c in TE_WORDS.items() if len(c) > 1 and c[1].strip() == "Q"]
ns = [w for w, c in TE_WORDS.items() if len(c) > 1 and c[1].strip().startswith("N:")]
review = ["# ネイティブ確認の一覧：タミル語×テルグ語（テルグ語の側）", "",
          "生成：`python3 tools/tamil-telugu/make_items.py`（手で直さない。語の登録は `tools/tamil-telugu/te_words.tsv`）。",
          "状態はすべて「機械検査済み・ネイティブ確認待ち」。タミル語の語形は監査済みの427文にあるものが基本で、"
          "427文にない語形（確認待ち）と、427文にない組み合わせの文は、末尾の二つの表に載せる。",
          f"テルグ語の語形 {len(TE_WORDS)} 語のうち、利用者の参照ノート（N）に同じ形があるもの {len(ns)} 語、参照ノートにないもの（Q）{len(qs)} 語。"
          "N も参照ノート自体がネイティブ確認前なので、確認の対象に含む。下の表は Q の語と、その語を使う例文。", "",
          "| 語 | ローマ字 | 分解訳 | メモ | 例文 |", "|---|---|---|---|---|"]
for w, c in qs:
    ex = [i["pair"]["target"] for i in items if w in words(i["pair"]["target"])]
    review.append(f"| {w} | {te_roman(w)} | {c[0].strip()} | {(c[2].strip() if len(c) > 2 else '')} | {' / '.join(ex)} |")
ta_q = [(w, c) for w, c in TA_GLOSS.items() if w not in TA]
review += ["", "## タミル語：427文にない語形（確認待ち）", "",
           f"{len(ta_q)} 語。読み（ローマ字・カナ）は既存の語形の読み方にならって手で登録したもの。", "",
           "| 語 | ローマ字 | カナ | 分解訳 | メモ | 例文 |", "|---|---|---|---|---|---|"]
for w, c in ta_q:
    ex = [i["target"] for i in items if w in words(i["target"])]
    review.append(f"| {w} | {c[2].strip()} | {c[3].strip()} | {c[0].strip()} | {(c[4].strip() if len(c) > 4 else '')} | {' / '.join(ex)} |")
TA_SENTS = {i["target"] for i in TA_ITEMS}
fresh = [i for i in items if i["target"] not in TA_SENTS]
review += ["", "## タミル語：427文にない組み合わせの文", "",
           f"{len(items)} 組のうち {len(fresh)} 文。確認待ちの語形（上の表）を含む文のほかは、語形も読みも監査済みの登録のまま。確認するのは語の組み合わせと語順の自然さ。", "",
           "| タミル語 | ローマ字 | 訳 |", "|---|---|---|"]
review += [f"| {i['target']} | {i['roman']} | {i['ja']} |" for i in fresh]
review_text = "\n".join(review) + "\n"

outs = {
    os.path.join(HERE, "items.json"): json.dumps(items, ensure_ascii=False, indent=1) + "\n",
    os.path.join(HERE, "te_layers.json"): json.dumps(layers, ensure_ascii=False, indent=1) + "\n",
    os.path.join(ROOT, "docs", "languages", "review-tamil-telugu.md"): review_text,
}
if "--check" in sys.argv:
    stale = [os.path.relpath(p, ROOT) for p, text in outs.items() if not os.path.exists(p) or open(p, encoding="utf-8").read() != text]
    if stale:
        print("最新ではありません（python3 tools/tamil-telugu/make_items.py で作り直す）: " + ", ".join(stale)); sys.exit(1)
    print(f"items.json: {len(items)} 組（最新）"); sys.exit(0)
for p, text in outs.items():
    open(p, "w", encoding="utf-8").write(text)
print(f"items.json: {len(items)} 組、テルグ語 {len(TE_WORDS)} 語（N {len(ns)}・Q {len(qs)}）")
