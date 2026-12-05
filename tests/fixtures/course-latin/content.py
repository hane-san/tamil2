# Test-only fixture (see course.json): a Latin-script course. Words of the course language are marked with D(); nothing else is wrapped.
ORDER = [("s0", [1]), ("s1", [2])]
HERO = [("日本語", [("k2", "ご飯を", ""), ("k3", "食べる", "")]), ("検査", [("k3", D("makan"), ""), ("k2", D("nasi"), "")])]
sec("s0", "一", "0　検査の課", f"""
{core("語は D() で示したものだけ現地語として描く。English words stay plain.")}
<p>{D("Saya")} と {D("makan")}。{ex("Saya makan nasi.", "", "サヤ マカン ナシ。", "私はご飯を食べます。", alt="Saya makan nasi.")}</p>
""")
sec("s1", "二", "1　二つ目の課", f"""
{core("接頭辞のチップ。")}
<p>{D("membaca")}</p>
""")
