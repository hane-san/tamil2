# Test-only fixture (see course.json). Exercises: stress marks inside words in the explanation,
# punctuation after a word, a hyphenated ending from MAN, two lessons instead of fifteen,
# inflection chips (m), a swap run (swap) and a paradigm table.

MAN = {"-а": "-a"}

ORDER = [("s0", [1]), ("s1", [2])]

HERO = [("日本語", [("k2", "本", ""), ("k3", "です", "")]),
        ("検査", [("k2", D("кни́га"), "kníga"), ("k3", D("Э́то"), "éto")])]

sec("s0", "一", "0　検査の課", f"""
{core("強勢記号の付いた語 кни́га にも、文末の Где кни́га? にも、ローマ字が付く。")}
{paradigm(["", "単"], [("主格", "кни́г|а / ма́м|а")], hot=[(0, 1)])}
<p>語尾 -а と、例 {ex("Э́то кни́га.", "Éto kníga.", "エータ クニーガ。", "これは本です。")}</p>
""")

sec("s1", "二", "1　二つ目の課", f"""
{core("課の数は例文から数える。")}
<p>ма́ма</p>
""")
