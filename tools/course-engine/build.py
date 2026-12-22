"""語学コース（文法解説＋例文カード）の生成エンジン。

使い方:
  python3 tools/course-engine/build.py --course nepali            # nepali/ を作り直す
  python3 tools/course-engine/build.py --course nepali --out DIR  # 別の場所へ（検査用）
  python3 tools/course-engine/build.py --course path/to/dir --out DIR  # tools/ の外の原稿（検査用の架空コース）

コースの原稿は tools/<course>/ に置く:
  course.json   言語の設定（文字の範囲・音声・保存キー・版・題名・出力先）
                任意: punct（現地の句読点 → ローマ字側の句読点）、dir（"rtl" で現地文字の行を右→左に）、
                      romanFont（ローマ字の層のフォント。googleFont で読み込まれる書体を指定する）
                      title・subtitle（任意で {N} を含める。例文の数に置き換わる。例 "文法と例文{N}"）
                      latin（true：現地文字がラテン文字の言語。ローマ字の列を持たず、解説の語は D() で示したものだけを現地語として扱う）
                      alt（並べて示す近い言語。{"label","short","code","voice":{...}}。例文の "alt" を別の声で読める）
                      pair（もう一つの言語を同じ重さで並べる。{"label","short","code","scriptName","scriptRegex","googleFont","voice":{...}}。
                            例文の "pair"（target・roman・katakana・gloss）を文字・ローマ字・カナの段としてカードに並べ、その言語の声で読む）
                      short（pair を使うコースの主の言語の略号。例 "タ"）
                      launch（選択画面の「前回はこちら」の印。既定は code。選択画面の data-lang と同じにする）
                      about（目次に一度だけ置く「この講座の文について」。確認の状態などはここに書き、解説の各所には書かない）
                      extra（解説のおまけの箱「〜だと」だけに出す別の言語。{"label","short","code","scriptName","scriptRegex","googleFont","boxTitle","voice":{...}}。
                             カードには出さない。箱の中のその言語の行だけを、その言語の声で読む（代わりの声では読まない）。content.py の xbox() で作る）
                      migrate（学習記録の移行表のファイル名。課を組み替えたコースで、前の保存キーの記録を一度だけ写す。
                               {"from": 前の保存キー, "lessons": [新しい課ごとに {旧課: 文の数}], "last": {旧課: 新しい課}}）
  content.py    解説本文 sec(...)、課の割り当て ORDER、ローマ字の補助表 MAN、目次の図 HERO
                解説の見出しに go(N) を添えると、例文の側をその課の N 番目の欄まで動かす「→練習N」になる
  items.json    例文（set・setTitle・target・roman・katakana・ja・gloss）。"word": 1 の項目は単語カード（例文の数に数えない）
  lex.json      語→ローマ字の対応（解説中の自動ローマ字に使う）
  theme.css     その国らしい配色（CSS 変数の上書きだけ）
生成物（<出力先>/index.html・cards.json）は手で直さない。
"""
import html, json, re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import ROOT, arg, course_dir, load_cfg, punct
COURSE = course_dir(arg("--course", "nepali"))
CFG = load_cfg(COURSE)
LANG = CFG["code"]
DIR = f' dir="{CFG["dir"]}"' if CFG.get("dir") else ""
OUT = arg("--out") or os.path.join(ROOT, CFG["outDir"])
os.makedirs(OUT, exist_ok=True)
E = html.escape
EXAMPLES = []
LATIN = bool(CFG.get("latin"))
LEXPATH = os.path.join(COURSE, "lex.json")
LEX = json.load(open(LEXPATH, encoding="utf-8")) if os.path.exists(LEXPATH) else {}
MAN = {}
ROMAN = None
MISSING = set()
PUNCT = punct(CFG)
STRIP = "".join(PUNCT)
PAIR = CFG.get("pair")
EXTRA = CFG.get("extra")
assert not (PAIR and EXTRA), "a course has either a pair language or an extra one, not both"
OTHER = PAIR or EXTRA  # 解説に出てくるもう一つの言語（その文字にもローマ字を添える）
# 現地文字（pair・extra のあるコースは二つの言語の文字）
SCRIPT_RE = "(?:" + CFG["scriptRegex"] + ("|" + OTHER["scriptRegex"] if OTHER else "") + ")"
SCRIPT = re.compile(SCRIPT_RE)
PAIR_SCRIPT = re.compile(OTHER["scriptRegex"]) if OTHER else None
# 現地文字の語。強勢記号などの結合記号（U+0300–036F）は現地文字の直後なら語の一部とみなす。
TOK = re.compile("-?" + SCRIPT_RE + "(?:" + SCRIPT_RE + "|[̀-ͯ])*")

def lang_of(tok):
    """語の言語コード（pair の文字なら pair の言語）。"""
    return OTHER["code"] if PAIR_SCRIPT and PAIR_SCRIPT.search(tok) else LANG

def rom(tok):
    core = tok.strip(STRIP)
    tail = tok[len(core):] if tok.startswith(core) else ""
    tail = "".join(PUNCT.get(ch, ch) for ch in tail)
    if core in MAN: return MAN[core] + tail
    if core in LEX: return LEX[core] + tail
    if ROMAN:  # 規則で決まる翻字（content.py で ROMAN を定義したコース。決められない語は None）
        r = ROMAN(core)
        if r is not None: return r + tail
    MISSING.add(core); return "??"

def rb(text):
    out = []
    n = 0  # 現地文字の語の数。二語以上なら一つの句として包む（解説でタップすると句ごと読み上げる）
    for tok in text.split(" "):
        if not tok: continue
        if LATIN:
            n += 1
            out.append(f'<span class="dv dvl"><span class="db0" lang="{LANG}"{DIR}>{E(tok)}</span></span>')  # ラテン文字の言語はローマ字を添えない
        elif SCRIPT.search(tok) or tok.startswith("-"):
            lg = lang_of(tok)
            n += 1
            out.append(f'<span class="dv"><span class="db0" lang="{lg}"{DIR}>{E(tok)}</span><span class="rt" lang="{lg}-Latn">{E(rom(tok))}</span></span>')
        else:
            out.append(E(tok))
    return f'<span class="ph">{" ".join(out)}</span>' if n > 1 else " ".join(out)

def fix(s):
    parts = re.split(r"(⟦.+?⟧)", s)
    for i, p in enumerate(parts):
        if not p.startswith("⟦") and not LATIN:  # ラテン文字の言語は D() で示した語だけ
            parts[i] = TOK.sub(lambda m: "⟦" + m.group(0) + "⟧", p)
    s = "".join(parts)
    s = re.sub(r"⟦(.+?)⟧", lambda m: rb(m.group(1)), s)
    return re.sub(r"§P(\d+)§", lambda m: PROT[int(m.group(1))], s)

PROT = []
def ex(d, r, k, j, note="", alt="", pair=None):
    """解説の中の例文。alt は並べて示す近い言語の文（course.json の alt）。
    pair は course.json の pair の言語の同じ意味の文 (文字, ローマ字, カナ)。二つの言語を同じ形の段で並べる。"""
    EXAMPLES.append({"target": d, "roman": r, "katakana": k, "ja": j})
    n = f'<div class="en">{note}</div>' if note else ""
    a = f'<div class="ea"><span class="bd">{E(CFG["alt"]["short"])}</span><span lang="{CFG["alt"]["code"]}">{E(alt)}</span></div>' if alt and CFG.get("alt") else ""
    er = f'<div class="er">{E(r)}</div>' if r else ""
    if pair and PAIR:
        pd, pr, pk = pair
        PROT.append(f'<div class="ed" lang="{LANG}"{DIR}>{E(d)}</div>')
        main = f'<div class="ep"><span class="bd">{E(CFG["short"])}</span><div>§P{len(PROT)-1}§{er}<div class="ek">{E(k)}</div></div></div>'
        PROT.append(f'<div class="ed" lang="{PAIR["code"]}">{E(pd)}</div>')
        other = f'<div class="ep ep2"><span class="bd">{E(PAIR["short"])}</span><div>§P{len(PROT)-1}§<div class="er">{E(pr)}</div><div class="ek">{E(pk)}</div></div></div>'
        return f'<div class="ex exp2">{main}{other}<div class="ej">{E(j)}</div>{n}</div>'
    PROT.append(f'<div class="ed" lang="{LANG}"{DIR}>{E(d)}</div>')
    return f'<div class="ex">§P{len(PROT)-1}§{er}<div class="ek">{E(k)}</div><div class="ej">{E(j)}</div>{a}{n}</div>'
def xbox(rows, note="", link=""):
    """解説のおまけの箱（course.json の extra）。閉じた状態で置き、開くと主の言語の例文と extra の言語の同じ意味の文が並ぶ。
    rows は (主の言語の例文の HTML（X() の結果）, extra の文字, ローマ字, カナ)。extra の行だけが、タップでその言語の声で読まれる。
    読み上げる文は行の中の .ed の文字だけ（属性に現地文字を置くと fix() のローマ字付けが属性の中に入るため）。"""
    assert EXTRA, "xbox needs course.json extra"
    xl = EXTRA["code"]
    body = []
    for main_html, t, r, k in rows:
        PROT.append(f'<div class="ed" lang="{xl}">{E(t)}</div>')
        body.append(f'<div class="xp">{main_html}<div class="xte" role="button" tabindex="0"><span class="bd">{E(EXTRA["short"])}</span>'
                    f'<div>§P{len(PROT)-1}§<div class="er">{E(r)}</div><div class="ek">{E(k)}</div></div></div></div>')
    n = f'<div class="xn">{note}</div>' if note else ""
    st = f'<p class="xst">{link}</p>' if link else ""
    return f'<details class="xb"><summary>{E(EXTRA["boxTitle"])}</summary>{"".join(body)}{n}{st}<p class="xs" aria-live="polite" hidden></p></details>'

def tbl(head, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'

def D(t): return f"⟦{t}⟧"

def align(rows, legend=True):
    out = ['<div class="al">']
    for label, cells in rows:
        out.append(f'<div class="alr"><div class="all">{label}</div><div class="alc">')
        for kind, main, sub in cells:
            s = f'<span class="as">{sub}</span>' if sub else ""
            out.append(f'<div class="ab {kind}"><span class="am">{main}</span>{s}</div>')
        out.append("</div></div>")
    if legend:
        out.append('<div class="lg"><span><i class="k1"></i>修飾・節</span><span><i class="k2"></i>中心の名詞</span><span><i class="k3"></i>述語</span></div>')
    out.append("</div>")
    return "".join(out)

def flow(steps):
    out = ['<div class="fl">']
    for i, (cls, title, sub) in enumerate(steps):
        if i: out.append('<div class="fa" aria-hidden="true">↓</div>')
        out.append(f'<div class="fb {cls}"><b>{title}</b>' + (f'<span>{sub}</span>' if sub else "") + "</div>")
    out.append("</div>")
    return "".join(out)

def decide(q, branches):
    bs = "".join(f'<div class="db {c}"><div class="dq">{a}</div><div class="dr">{r}</div></div>' for c, a, r in branches)
    return f'<div class="dc"><div class="dh">{q}</div><div class="dg">{bs}</div></div>'

def paradigm(head, rows, hot=()):
    """語尾の表。セルは「語幹|語尾」（例 "книг|у"）、接頭辞があれば「接頭辞+語幹|語尾」（例 "mem+baca|"）。hot は (行, 列) の組で、その課で習う欄（薄紅・語尾は紅）。
    列 0 は行の見出し。語尾は hot の欄だけ紅、ほかは灰（カードの変化チップと同じ約束）。"""
    hot = set(hot)
    # 見出しと行の見出しも本文と同じ描画を通す（現地文字にローマ字を付け、現地文字のフォントで描く）
    h = "".join(f"<th>{fix(c)}</th>" for c in head)
    body = []
    for r, row in enumerate(rows):
        tds = [f'<th scope="row">{fix(row[0])}</th>']
        for c, cell in enumerate(row[1:], 1):
            if not cell:
                tds.append("<td></td>"); continue
            if cell == "—":  # その形をまだ例文で確かめていない（語形を作らない）
                tds.append('<td class="na">—</td>'); continue
            on = (r, c) in hot
            words = []
            for w in cell.split(" / "):
                stem, sep, end = w.partition("|")
                assert sep, f"paradigm cell needs stem|ending: {w}"
                pre, plus, rest = stem.partition("+")  # 接頭辞＋語幹|語尾（例 "mem+baca|"）。接頭辞も語尾と同じ色
                pre, stem = (pre, rest) if plus else ("", stem)
                pre_html = f'<b class="end">{E(pre)}</b>' if pre else ""
                rt = "" if LATIN else f'<span class="rt" lang="{LANG}-Latn">{E(rom(pre + stem + end))}</span>'
                words.append(f'<span class="dv{" dvl" if LATIN else ""}"><span class="db0" lang="{LANG}"{DIR}>{pre_html}{E(stem)}<b class="end">{E(end)}</b></span>{rt}</span>')
            tds.append(f'<td class="{"hot" if on else ""}">{" ".join(words)}</td>')
        body.append("<tr>" + "".join(tds) + "</tr>")
    PROT.append(f'<div class="scroll"><table class="pdg"><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
    return f"§P{len(PROT)-1}§"

def core(t): return f'<div class="core"><span class="cl">芯</span><span class="ct">{t}</span></div>'

def keep(points):
    """芯のすぐ下に置く「持ち帰る点」（課を閉じたあと手元に残す要点）。"""
    lis = "".join(f"<li>{p}</li>" for p in points)
    return f'<div class="keep"><div class="kl">持ち帰る{len(points)}点</div><ol>{lis}</ol></div>'

def go(first, last=None):
    """解説の見出しに添える「→練習N」（欄が続くときは「→練習N〜M」）。タップすると、例文の側だけが N の欄まで動く（app.js の .jp）。"""
    name = f"練習{first}〜{last}" if last else f"練習{first}"
    return f'<button type="button" class="jp" data-p="{first}" aria-label="{name}の例文へ">→{name}</button>'

S = []
def sec(id_, short, title, body): S.append((id_, short, title, body))

# ---- コースの原稿を読み込む（MAN・ORDER・HERO・sec(...) が定義される） ----
exec(open(os.path.join(COURSE, "content.py"), encoding="utf-8").read())

# ---- ページを組み立てる ----

SEC = {i: (sh, t, b) for i, sh, t, b in S}
items = json.load(open(os.path.join(COURSE, "items.json"), encoding="utf-8"))
by_set = {}
for it in items:
    by_set.setdefault(it["set"], []).append(it)
assert sorted(s for _, ss in ORDER for s in ss) == sorted(by_set), "every example set must be assigned to exactly one lesson"

def check_chip(it, c):
    """変化チップ：w は例文の語、（pre＋）stem＋end＝w。lemma・tag は必須、pre（接頭辞）・new（その課で新しく習う）・alt（語幹が変わる）は任意。"""
    where = it["target"]
    pre = c.get("pre", "")
    for k in ("w", "lemma", "stem", "end", "tag"):
        assert isinstance(c.get(k), str) and (c[k] or k in ("stem", "end")), f"chip needs {k}: {where}"
    assert c["w"], f"chip needs w: {where}"
    assert pre + c["stem"] + c["end"] == c["w"], f"chip stem+end must equal the word ({pre}+{c['stem']}+{c['end']} != {c['w']}): {where}"
    assert c["w"] in [t.strip(STRIP) for t in where.split()], f"chip word must appear in the sentence ({c['w']}): {where}"
    out = {k: c[k] for k in ("w", "lemma", "stem", "end", "tag")}
    if pre: out["pre"] = pre
    if c.get("new"): out["new"] = 1
    if c.get("alt"): out["alt"] = 1
    return out

lessons, cards = [], []
for L, (sid, sets) in enumerate(ORDER):
    sh, t, b = SEC[sid]
    title = t.split("　", 1)[1]
    parts = []
    n = nw = 0
    for P, st in enumerate(sets, 1):
        parts.append({"p": P, "title": by_set[st][0]["setTitle"], "count": len(by_set[st])})
        for it in by_set[st]:
            n += 1
            nw += 1 if it.get("word") else 0
            card = {"id": f"{L}-{n:02d}", "L": L, "p": P, "t": it["target"], "r": "" if LATIN else it["roman"], "k": it["katakana"], "j": it["ja"], "g": it["gloss"]}
            if it.get("alt"):
                card["a"] = it["alt"]
            if PAIR and it.get("pair"):
                pr = it["pair"]
                card.update({"pt": pr["target"], "pr": pr["roman"], "pk": pr["katakana"], "pg": pr["gloss"]})
            if it.get("m"):
                card["m"] = [check_chip(it, c) for c in it["m"]]
            if it.get("swap"):
                card["s"] = it["swap"]
            cards.append(card)
    lessons.append({"L": L, "sid": sid, "short": sh, "title": title, "parts": parts, "count": n, "words": nw})
json.dump(cards, open(os.path.join(OUT, "cards.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

core_re = re.compile(r'<div class="core">.*?</div></div>|<div class="core">.*?</span></div>', re.S)
def lesson_nav(L):
    """課の終わりの「前の課・次の課」。"""
    prev = f'<a class="lp" href="#l{L-1}"><small>前の課</small>第{L-1}課　{lessons[L-1]["short"]}</a>' if L > 0 else '<a class="lp" href="#toc"><small>戻る</small>目次</a>'
    nxt = f'<a class="ln" href="#l{L+1}"><small>次の課</small>第{L+1}課　{lessons[L+1]["short"]}</a>' if L + 1 < len(lessons) else '<a class="ln" href="#toc"><small>おしまい</small>目次へ</a>'
    return f'<nav class="lnav" aria-label="前後の課">{prev}{nxt}</nav>'

lesson_html = []
for les in lessons:
    sh, t, b = SEC[les["sid"]]
    L = les["L"]
    m = re.search(r'<div class="core">(.*?)</div>', b, re.S)
    core_html = m.group(0) if m else ""
    jumps = [int(p) for p in re.findall(r'class="jp" data-p="(\d+)"', b)]
    assert all(1 <= p <= len(les["parts"]) for p in jumps), f"lesson {L}: go() must point at one of its {len(les['parts'])} blocks: {jumps}"
    lesson_html.append(f'''<section class="lesson" id="l{L}" data-l="{L}" hidden>
<div class="lhead"><div class="lnum">第{L}課</div><h2>{les["title"]}</h2>
<div class="lmeta">{f'単語 {les["count"]}語' if les["words"] == les["count"] else f'例文 {les["count"]}文'}・目安 {"1日" if les["count"] <= 20 else ("1〜2日" if les["count"] <= 60 else "2日")}・<a href="#find-l{L}">この課の単語</a></div>
<div class="ctl"><div class="mode" role="group" aria-label="表示"><button type="button" data-mode="split">並べる</button><button type="button" data-mode="read">解説</button><button type="button" data-mode="cards">例文</button></div><div class="fs" role="group" aria-label="解説の文字の大きさ"><button type="button" data-fs="s" aria-label="文字 小">あ</button><button type="button" data-fs="m" aria-label="文字 中">あ</button><button type="button" data-fs="l" aria-label="文字 大">あ</button><button type="button" data-fs="xl" aria-label="文字 特大">あ</button></div></div></div>
<div class="panes">
<div class="pane exp" aria-label="解説">{b}<div class="done-wrap"><button type="button" class="done" data-l="{L}">この課を終えましたわ</button></div>{lesson_nav(L)}</div>
<div class="pane prc" aria-label="例文"><div class="ptitle" hidden></div><div class="list"></div></div>
</div></section>''')

toc = "".join(f'<a class="ti" href="#l{les["L"]}" data-l="{les["L"]}"><span class="tn">{les["L"]}</span><span class="tt">{les["title"]}<small>{les["count"]}{"語" if les["words"] == les["count"] else "文"}</small></span><span class="tc" aria-hidden="true"></span></a>' for les in lessons)
pills = '<a class="home" href="../?v=' + CFG['launcherVersion'] + '"><b>⇄</b>言語</a><a href="#toc" data-l="toc"><b>目</b>目次</a><a href="#find" data-l="find"><b>探</b>単語・例文</a><a href="#review" data-l="review"><b>復</b>復習</a>' + "".join(f'<a href="#l{les["L"]}" data-l="{les["L"]}"><b>{les["L"]}</b>{les["short"]}</a>' for les in lessons)
hero = align(HERO)

fb = CFG['voice'].get('fallback')
ALT = CFG.get("alt") if any("a" in c for c in cards) else None
ALT_HTML = (f'<label class="hi"><input type="checkbox" id="optAltFb">{ALT["label"]}の声がない端末では、{CFG["label"]}の声で{ALT["label"]}の行を読む（発音は近似）</label>') if ALT else ''
if PAIR:  # 二つの言語を同じ重さで並べる。文字が違うので、もう一方の言語の声で代わりに読むことはしない
    assert all("pt" in c for c in cards), "a pair course needs the pair sentence on every card"
    HOWTO = (f"{CFG['scriptName']}と{PAIR['scriptName']}にはすべて下にローマ字。例文は {CFG['label']}（①文字 ②ローマ字 ③カナ）と"
             f"{PAIR['label']}（同じ三段）を並べ、④訳 ⑤分解。{CFG['label']}の段をタップすると{CFG['label']}の声、{PAIR['label']}の段をタップすると{PAIR['label']}の声で読み、"
             f"訳や分解をタップすると二つを続けて読みますの。")
elif LATIN:  # ラテン文字の言語：ローマ字の層がない。並べる言語があればその行も
    HOWTO = (f"例文は ①{CFG['label']} ②カナ ③訳 ④分解" + (f" ⑤{ALT['label']}（{CFG['label']}と違う語に印）" if ALT else "") + "。"
             + (f"カードをタップすると{CFG['label']}を読み上げ、{ALT['label']}の行をタップしたときだけ{ALT['label']}の声で読みますの。" if ALT
                else f"カードはどこをタップしても{CFG['label']}だけを読み上げますの。"))
else:
    HOWTO = f"{CFG['scriptName']}にはすべて下にローマ字、例文は ①文字 ②ローマ字 ③カナ ④訳 ⑤分解。カードはどこをタップしても{CFG['label']}だけを読み上げますの。"
# 目次に一度だけ置く「この講座の文について」（例文やおまけの確認の状態など）。解説の各所には書かない。
ABOUT_HTML = f'<div class="note about"><b>この講座の文について</b>：{E(CFG["about"])}</div>' if CFG.get("about") else ""
FALLBACK_HTML = ALT_HTML + ((f'<label class="hi"><input type="checkbox" id="optHi" checked>{CFG["label"]}の声がない端末では、{fb["label"]}の声で代わりに読む（発音は近似）</label>') if fb else '')
READ = fix(f"""<nav class="lessons scroll" aria-label="課">{pills}</nav>
<section class="toc" id="toc" hidden><div class="tw">
<div class="hero">{hero}</div>
<div class="next" id="nextBox"></div>
<a class="findlink" href="#review"><b>きょうの復習</b><span id="rvc">終えた課の文を、日を空けて出しますの。</span></a>
<a class="findlink" href="#find"><b>単語・例文を探す</b><span>この講座の全単語の一覧と、例文の検索。単語をタップすると読み上げますの。</span></a>
<h2>全{len(lessons)}課 <span class="prog" id="prog"></span></h2><div class="tl">{toc}</div>
<div class="note"><b>進め方</b>：1課を1〜2日で、解説と例文を並べて読みながら仕上げてくださいませ。{HOWTO}解説の中の例文や語も、タップすると音が出ますわ。課の最後の「この課を終えましたわ」を押すと、目次に印が付いて、その課の文が「きょうの復習」に少しずつ出てきますの。</div>{ABOUT_HTML}
<div class="note opts"><b>例文の表示</b>：
<label><input type="checkbox" id="optJa" checked>訳</label><label><input type="checkbox" id="optGl" checked>分解</label><label><input type="checkbox" id="optKa" checked>カナ</label>{'' if LATIN else '<label><input type="checkbox" id="optRo" checked>ローマ字</label>'}{'<label><input type="checkbox" id="optMc" checked>変化</label>' if any("m" in c for c in cards) else ''}{f'<label><input type="checkbox" id="optAlt" checked>{ALT["label"]}</label>' if ALT else ''}{f'<label><input type="checkbox" id="optPb" checked>{PAIR["label"]}</label>' if PAIR else ''}
<label class="rv"><input type="checkbox" id="optRv">訳から思い出す（カードは訳だけを見せ、タップで{CFG['label'] + ("と" + PAIR["label"] if PAIR else "")}を出して読み上げる）</label>
{FALLBACK_HTML}
<span class="st" id="status" aria-live="polite"></span></div>
</div></section>
<section class="find" id="find" hidden><div class="tw">
<h2>単語・例文を探す</h2>
<div class="fbar"><input type="search" id="fq" placeholder="{'単語・意味で探す' if LATIN else '単語・ローマ字・意味で探す'}" autocomplete="off" aria-label="探す言葉"><select id="fl" aria-label="課で絞る"><option value="">全課の単語</option>{"".join(f'<option value="{les["L"]}">第{les["L"]}課の新出語</option>' for les in lessons)}</select></div>
<p class="fsum" id="fsum" aria-live="polite"></p>
<h3>単語</h3><div class="flist" id="fwords"></div>
<h3>例文</h3><div class="flist" id="fsents"></div>
<p class="fnote">単語は例文に出てくる形のまま、初めて出てくる課の順に並べています。意味は分解訳から取っていますの。{'アクセント記号を付けずに入力しても見つかりますわ。' if LATIN else 'ローマ字は強勢記号や長音符を付けずに入力しても見つかりますわ。'}</p>
</div></section>
<section class="review" id="review" hidden><div class="tw">
<h2>きょうの復習</h2>
<p class="fsum" id="rvsum" aria-live="polite"></p>
<div id="rvbox"></div>
<p class="fnote">訳を見て、まず口で言ってみてくださいませ。タップすると答えが出て、読み上げますの。「言えた」の文は1日・3日・7日・16日・35日・80日と間を空けて、「まだ」の文はこの回の終わりとあしたに、もう一度出ますわ。終えた課の文だけを、新しい文は1日10枚ずつ足していきます。</p>
</div></section>
<main id="main">{''.join(lesson_html)}</main>
<div id="say" role="status" hidden></div>""")

NSENT = sum(1 for it in items if not it.get("word"))  # 題名の {N}：単語カードを除いた例文の数
FONT = CFG["googleFont"].replace("+", " ")
# pair の言語の文字は、その言語のフォントで描く（カード・解説・単語帳・チップ）
PAIR_CSS = ""
if OTHER:  # pair と extra の言語の文字も、その言語のフォントで
    pl = OTHER["code"]
    PAIR_CSS = (f':root{{--sf2:"{OTHER["googleFont"].replace("+", " ")}"}}\n'
                f'.cd2 .tx[lang="{pl}"],.db0[lang="{pl}"],.ed[lang="{pl}"],.fwt[lang="{pl}"],.fst[lang="{pl}"],.chip [lang="{pl}"]{{font-family:var(--sf2),sans-serif}}\n')
# 任意の romanFont：ローマ字の層（カードのローマ字・解説のローマ字・分解訳）を、重ねた発音記号を正しく描けるフォントで描く
ROMAN_CSS = (f'.cd2 .ro,.rt,.cd2 .gl,.chip .tg{{font-family:"{CFG["romanFont"]}","Noto Sans JP",sans-serif}}\n') if CFG.get("romanFont") else ""
CSS = f':root{{--sf:"{FONT}"}}\n' + ROMAN_CSS + PAIR_CSS + "".join(open(f, encoding="utf-8").read() for f in (os.path.join(HERE, "base.css"), os.path.join(HERE, "layout.css"), os.path.join(COURSE, "theme.css")))
JS = open(os.path.join(HERE, "app.js"), encoding="utf-8").read().replace("__DATA_VERSION__", CFG["dataVersion"])
MIGRATE = json.load(open(os.path.join(COURSE, CFG["migrate"]), encoding="utf-8")) if CFG.get("migrate") else None
if MIGRATE:
    assert len(MIGRATE["lessons"]) == len(lessons), "the migration table needs one entry per lesson"
    assert MIGRATE["from"] != CFG["storagePrefix"], "migration must come from a different storage prefix"
meta = {"lessons": lessons, "cfg": {**{k: CFG.get(k) for k in ("code", "label", "short", "launch", "storagePrefix", "voice", "dir", "latin")}, "alt": ALT, "migrate": MIGRATE,
                                    "pair": {k: PAIR.get(k) for k in ("label", "short", "code", "voice")} if PAIR else None,
                                    "extra": {k: EXTRA.get(k) for k in ("label", "short", "code", "voice")} if EXTRA else None}}
page = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{CFG['title'].replace('{N}', str(NSENT))}｜tamil2</title>
<meta name="theme-color" content="{CFG['themeColor']}">
<link rel="icon" type="image/png" href="../app-icon.png">
<link rel="apple-touch-icon" href="../app-icon.png">
<link rel="manifest" href="../{CFG['manifest']}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family={CFG['googleFont']}:wght@400;500{f"&family={OTHER['googleFont']}:wght@400;500" if OTHER else ""}{"" if CFG['googleFont'] == "Noto+Sans" else "&family=Noto+Sans:wght@400;500"}&family=Noto+Sans+JP:wght@400;500&family=Zen+Maru+Gothic:wght@500&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body id="top">
<header><div class="hw"><p class="kick"><a href="../?v={CFG['launcherVersion']}" style="color:inherit">← 言語を選ぶ</a>　歌と文法で学ぶ語学</p><h1>{CFG['label']}<br>{CFG['subtitle'].replace('{N}', str(NSENT))}</h1><p class="sub">全{len(lessons)}課。1課ずつ、解説を読みながら同じ画面で例文を聴いて口に出す。わたくしが毎日ご一緒いたしますわ。</p></div></header>
{READ}
<script>window.META={json.dumps(meta, ensure_ascii=False)};</script>
<script>{JS}</script>
</body></html>"""
if MISSING:
    print("MISSING", sorted(MISSING))
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
print("built", OUT, len(cards), "sentences", [l["count"] for l in lessons])
