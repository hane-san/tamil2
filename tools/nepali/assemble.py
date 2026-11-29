ORDER = [("s0",[5]),("s1",[3]),("s2",[1,2]),("s3",[7]),("s4",[6,4]),("s5",[21,22]),("s6",[8]),
         ("s8",[11,12,13,15]),("s7",[9,10,14]),("s9",[23,24]),("s10",[17,18]),("s11",[19,20]),
         ("s12",[25,26,27]),("s13",[28]),("s14",[16,29,30])]
SEC = {i: (sh, t, b) for i, sh, t, b in S}
items = json.load(open(os.path.join(HERE, "items.json")))
by_set = {}
for it in items:
    by_set.setdefault(it["set"], []).append(it)
assert sorted(s for _, ss in ORDER for s in ss) == list(range(1, 31))

lessons, cards = [], []
for L, (sid, sets) in enumerate(ORDER):
    sh, t, b = SEC[sid]
    title = t.split("　", 1)[1]
    parts = []
    n = 0
    for P, st in enumerate(sets, 1):
        parts.append({"p": P, "title": by_set[st][0]["setTitle"], "count": len(by_set[st])})
        for it in by_set[st]:
            n += 1
            cards.append({"id": f"{L}-{n:02d}", "L": L, "p": P, "t": it["target"], "r": it["roman"], "k": it["katakana"], "j": it["ja"], "g": it["gloss"]})
    lessons.append({"L": L, "sid": sid, "short": sh, "title": title, "parts": parts, "count": n})
json.dump(cards, open(os.path.join(OUT, "cards.json"), "w"), ensure_ascii=False, separators=(",", ":"))

def fix_refs(s):
    return s.replace("2章の", "第2課の").replace("10章とのつながり", "第10課とのつながり")

core_re = re.compile(r'<div class="core">.*?</div></div>|<div class="core">.*?</span></div>', re.S)
lesson_html = []
for les in lessons:
    sh, t, b = SEC[les["sid"]]
    L = les["L"]
    m = re.search(r'<div class="core">(.*?)</div>', b, re.S)
    core_html = m.group(0) if m else ""
    lesson_html.append(f'''<section class="lesson" id="l{L}" data-l="{L}" hidden>
<div class="lhead"><div class="lnum">第{L}課</div><h2>{les["title"]}</h2>
<div class="lmeta">例文 {les["count"]}文・目安 {"1日" if les["count"] <= 20 else ("1〜2日" if les["count"] <= 60 else "2日")}</div>
<div class="ctl"><div class="mode" role="group" aria-label="表示"><button type="button" data-mode="split">並べる</button><button type="button" data-mode="read">解説</button><button type="button" data-mode="cards">例文</button></div><div class="fs" role="group" aria-label="解説の文字の大きさ"><button type="button" data-fs="s" aria-label="文字 小">あ</button><button type="button" data-fs="m" aria-label="文字 中">あ</button><button type="button" data-fs="l" aria-label="文字 大">あ</button><button type="button" data-fs="xl" aria-label="文字 特大">あ</button></div></div></div>
<div class="panes">
<div class="pane exp" aria-label="解説">{fix_refs(b)}<div class="done-wrap"><button type="button" class="done" data-l="{L}">この課を終えましたわ</button></div></div>
<div class="pane prc" aria-label="例文"><div class="ptitle" hidden></div><div class="list"></div></div>
</div></section>''')

toc = "".join(f'<a class="ti" href="#l{les["L"]}" data-l="{les["L"]}"><span class="tn">{les["L"]}</span><span class="tt">{les["title"]}<small>{les["count"]}文</small></span><span class="tc" aria-hidden="true"></span></a>' for les in lessons)
pills = '<a class="home" href="../?v=20261129-01"><b>⇄</b>言語</a><a href="#toc" data-l="toc"><b>目</b>目次</a>' + "".join(f'<a href="#l{les["L"]}" data-l="{les["L"]}"><b>{les["L"]}</b>{les["short"]}</a>' for les in lessons)
hero = align([("日本語", [("k1","この店で",""),("k1","作った",""),("k2","カレー",""),("k3","おいしい","")]),
        ("ネパール語", [("k1",D("यो पसलमा"),"yo pasalmā"),("k1",D("बनाएको"),"banā＋eko"),("k2",D("तरकारी"),"tarkārī"),("k3",D("मीठो छ"),"mīṭho cha")])])

READ = fix(f"""<nav class="lessons scroll" aria-label="課">{pills}</nav>
<section class="toc" id="toc" hidden><div class="tw">
<div class="hero">{hero}</div>
<div class="next" id="nextBox"></div>
<h2>全15課</h2><div class="tl">{toc}</div>
<div class="note"><b>進め方</b>：1課を1〜2日で、解説と例文を並べて読みながら仕上げてくださいませ。デーヴァナーガリーにはすべて下にローマ字、例文は ①文字 ②ローマ字 ③カナ ④訳 ⑤分解。カードはどこをタップしてもネパール語だけを読み上げますの。課の最後の「この課を終えましたわ」を押すと、目次に印が付きますわ。</div>
<div class="note opts"><b>例文の表示</b>：
<label><input type="checkbox" id="optJa" checked>訳</label><label><input type="checkbox" id="optGl" checked>分解</label><label><input type="checkbox" id="optKa" checked>カナ</label><label><input type="checkbox" id="optRo" checked>ローマ字</label>
<label class="hi"><input type="checkbox" id="optHi" checked>ネパール語の声がない端末では、ヒンディー語の声で代わりに読む（発音は近似）</label>
<span class="st" id="status" aria-live="polite"></span></div>
</div></section>
<main id="main">{''.join(lesson_html)}</main>""")

CSS = open(os.path.join(HERE, "style.css")).read() + open(os.path.join(HERE, "style3.css")).read()
JS = open(os.path.join(HERE, "app.js")).read()
meta = {"lessons": lessons}
page = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ネパール語 文法と例文600｜tamil2</title>
<meta name="theme-color" content="#003893">
<link rel="icon" type="image/png" href="../app-icon.png">
<link rel="apple-touch-icon" href="../app-icon.png">
<link rel="manifest" href="../manifest-v50.webmanifest?v=20261129-01">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500&family=Noto+Sans+JP:wght@400;500&family=Zen+Maru+Gothic:wght@500&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body id="top">
<header><div class="hw"><p class="kick"><a href="../?v=20261129-01" style="color:inherit">← 言語を選ぶ</a>　歌と文法で学ぶ語学</p><h1>ネパール語<br>文法と例文600</h1><p class="sub">全15課。1課ずつ、解説を読みながら同じ画面で例文を聴いて口に出す。わたくしが毎日ご一緒いたしますわ。</p></div></header>
{READ}
<script>window.META={json.dumps(meta, ensure_ascii=False)};</script>
<script>{JS}</script>
</body></html>"""
if MISSING:
    print("MISSING", sorted(MISSING))
open(os.path.join(OUT, "index.html"), "w").write(page)
print("built", OUT, len(cards), "sentences", [l["count"] for l in lessons])
