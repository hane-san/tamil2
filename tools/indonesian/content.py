# インドネシア語コースの原稿（解説本文・課の割り当て・目次の図）
# 生成: python3 tools/course-engine/build.py --course indonesian
# この中では engine の部品 E, D, ex, tbl, align, flow, decide, core, paradigm, sec が使える。
# ラテン文字の言語なのでローマ字の層はない（course.json の latin）。インドネシア語の語は D() で示す。
# マレー語の語は M() で示す（読み上げの言語を ms にするだけで、インドネシア語としては扱わない）。
import json, os, sys
sys.path.insert(0, os.path.join(ROOT, "tools", "indonesian"))
from idphon import sentence_kana

_ALT = {it["target"]: it["alt"] for it in json.load(open(os.path.join(ROOT, "tools", "indonesian", "items.json"), encoding="utf-8"))}

def rx(d, j, note="", alt=None):
    """解説の中の例文。カナは例文カードと同じ規則で作り、マレー語の行は例文の原稿から取る。"""
    return ex(d, "", sentence_kana(d), j, note, alt=alt if alt is not None else _ALT[d])

def M(t):
    return f'<i lang="ms">{t}</i>'

def my(t):
    return f'<div class="note"><b>マレー語では</b>：{t}</div>'

# 課の順番と、各課に割り当てる例文セット（sentences.txt の # 番号）。第0〜8課が検定D級、第9〜15課がC級の範囲。
# 33〜37 は頻出語の網羅のために足したセット（各課の末尾。既存のカード番号は変えない）。
ORDER = [("s0", [1, 2]), ("s1", [3, 4]), ("s2", [5, 6]), ("s3", [7, 8]), ("s4", [9, 10]), ("s5", [11, 12]),
         ("s6", [13, 14]), ("s7", [15, 16, 33]), ("s8", [17, 18]), ("s9", [19, 20]), ("s10", [21, 22, 34]),
         ("s11", [23, 24]), ("s12", [25, 26, 35]), ("s13", [27, 28, 36]), ("s14", [29, 30, 37]), ("s15", [31, 32])]

# 目次の冒頭に置く「語順の対応図」
HERO = [("日本語", [("k1", "私は", ""), ("k1", "新しい", ""), ("k2", "本を", ""), ("k3", "読む", "")]),
        ("インドネシア語", [("k1", D("Saya"), "サヤ"), ("k3", D("membaca"), "ムンバチャ"), ("k2", D("buku"), "ブク"), ("k1", D("baru"), "バル")])]

sec("s0", "発音", "0　発音とあいさつ・「これ」「それ」", f"""
{core("綴りはほぼ読みどおり。気をつけるのは e の二つの音と、語末の p・t・k を破裂させないことの二つだけ。「これは〜です」は " + D("ini") + "＋名詞を並べるだけですわ。")}
<p class="lead">インドネシア語は<mark>ラテン文字をほぼローマ字読み</mark>する言語。動詞の活用も、名詞の性も、時制の語尾もありませんの。最初の山は発音の小さな約束だけですわ。</p>
{tbl(["文字", "音", "カナ", "例"], [
 ["c", "チャ行（英語の ch）", "チャ・チ・チュ", D("cari") + "（チャリ）"],
 ["j", "ジャ行", "ジャ・ジ・ジュ", D("jalan") + "（ジャラン）"],
 ["ng", "鼻に抜けるン＋ガ行", "ンガ・ング", D("dengan") + "（ドゥンガン）"],
 ["ny", "ニャ行（一つの音）", "ニャ・ニュ", D("banyak") + "（バニャッ）"],
 ["r", "巻き舌の r", "ラ行", D("rumah") + "（ルマㇵ）"],
 ["h（語末）", "かすかな息", "ㇵ", D("terima kasih") + "（トゥリマ カシㇵ）"],
])}
<h3>e には二つの音がある</h3>
{decide("その e はどちら？", [("k1", "ə（あいまいな「ウ」）", "ほとんどの e。" + D("besar") + "（ブサル）・" + D("selamat") + "（スラマッ）"), ("k3", "é（はっきりした「エ」）", "辞書で é と書く語だけ。" + D("enak") + "（エナッ）・" + D("sore") + "（ソレ）")])}
<p>綴りでは区別しないので、<mark>カナがウ段なら ə、エ段なら é</mark>と覚えてくださいませ。語末の p・t・k は<mark>口の形だけ作って息を止める</mark>ので、カナは「ッ」：{D("selamat")}（スラマッ）・{D("tidak")}（ティダッ）。母音の長短はないので、カナに「ー」は出てきませんわ。</p>
<h3>あいさつは「selamat＋時間」</h3>
{tbl(["インドネシア語", "いつ", "マレー語"], [
 [D("Selamat pagi"), "朝（〜11時ごろ）", M("Selamat pagi")],
 [D("Selamat siang"), "昼（〜15時ごろ）", M("Selamat tengah hari")],
 [D("Selamat sore"), "夕方（〜18時ごろ）", M("Selamat petang")],
 [D("Selamat malam"), "夜", M("Selamat malam")],
])}
<p>「これは本です」は {D("Ini buku")}。<mark>「です」にあたる語はいりません</mark>。近いものは {D("ini")}（これ）、離れたものは {D("itu")}（それ・あれ）ですの。</p>
<div class="note"><b>このコースの表記</b>：例文は ①インドネシア語 ②カナ ③訳 ④分解 ⑤マレー語。カナは語学規格書05（インドネシア語カナ転写規格）の決まりで作っていますわ。<b>MY</b> の行はマレーシアの標準マレー語で、<mark>インドネシア語と違う語に印</mark>が付きます。その行をタップしたときだけマレー語の声で読みますの。</div>
{my("二つの言語はもとは同じマレー語。文法はほぼ同じで、違いは主に<mark>単語と発音</mark>ですわ。たとえば「車」はインドネシア語で " + D("mobil") + "、マレー語で " + M("kereta") + "。でもインドネシア語の " + D("kereta") + " は「列車」なので要注意ですの。")}
{rx("Selamat pagi.", "おはようございます。")}
{rx("Itu mobil.", "それは車です。", "マレー語の行の kereta に印。同じ綴りでも国で意味がずれますわ。")}
""")

sec("s1", "名詞文", "1　「AはBです」と人を指すことば", f"""
{core("名詞を並べるだけで「AはBです」。名詞の否定は " + D("bukan") + "。主語が長いときは " + D("adalah") + "（＝）をはさむ。説明する語は後ろに置く（" + D("rumah besar") + "＝大きい家）。")}
{align([("日本語", [("k1", "これは", ""), ("k1", "インドネシア語の", ""), ("k2", "本", ""), ("k3", "です", "")]),
        ("インドネシア語", [("k1", D("Ini"), "イニ"), ("k2", D("buku"), "ブク"), ("k1", D("bahasa Indonesia"), "バハサ インドネシア"), ("k3", "（言わない）", "")])], legend=False)}
<p>日本語と<mark>修飾の順番が逆</mark>なのが最大のポイントですの。{D("orang Jepang")}＝日本の人、{D("teh manis")}＝甘いお茶。「中心の名詞が先、説明が後」と唱えてくださいませ。</p>
<h3>人を指すことば</h3>
{tbl(["日本語", "インドネシア語", "使い方", "マレー語"], [
 ["私", D("saya"), "ていねい。いちばん安全", M("saya")],
 ["ぼく・わたし", D("aku"), "家族・友だちに", M("aku")],
 ["君", D("kamu"), "親しい相手に", M("awak") + "・" + M("kamu")],
 ["あなた", D("Anda"), "ていねい（書きことば・接客）", M("anda")],
 ["彼・彼女", D("dia"), "男女同じ", M("dia")],
 ["あの方", D("beliau"), "目上の人を敬って", M("beliau")],
 ["私たち", D("kami") + "・" + D("kita"), "kami は聞き手を含まない、kita は含む", M("kami") + "・" + M("kita")],
 ["彼ら", D("mereka"), "", M("mereka")],
])}
{decide("「私たち」はどちら？", [("k1", D("kami"), "聞き手は外。「私たち（社員）は〜です」"), ("k3", D("kita"), "聞き手も中。「（あなたも）私たち、友だちだね」")])}
<p>目上の相手には名前の代わりに {D("Bapak")}（男性）・{D("Ibu")}（女性）と呼びかけるのがいちばん自然ですわ。「〜ですか」は文頭に {D("apakah")} を置くか、文末を上げるだけ。</p>
{my("目上への呼びかけは " + M("Encik") + "（男性）・" + M("Puan") + "（女性）。「〜ですか」の " + D("apakah") + " は " + M("adakah") + "、「〜である」の " + D("adalah") + " は " + M("ialah") + " をよく使いますの。")}
{rx("Saya orang Jepang.", "私は日本人です。")}
{rx("Kita teman.", "私たちは友だちだ。", "聞き手を含むので kita ですわ。")}
""")

sec("s2", "動詞文", "2　持ち主の言い方と動詞の文", f"""
{core("持ち主は名詞の後ろ（" + D("buku saya") + "＝私の本）。短い形 -ku・-mu・-nya もある。動詞は変化しない：主語＋動詞＋目的語。人称でも時制でも形は同じ。")}
{tbl(["誰の", "名詞＋代名詞", "短い形", "ひとこと"], [
 ["私の", D("buku saya"), D("bukuku"), "-ku は親しい言い方"],
 ["君の", D("tas kamu"), D("tasmu"), "-mu も親しい言い方"],
 ["彼の・彼女の", D("rumah dia"), D("rumahnya"), "-nya はていねいでも使える"],
 ["あなたの", D("mobil Anda"), "（なし）", "Anda はいつも後ろに置く"],
])}
<p>-nya はとても働き者で、「彼の」だけでなく<mark>「その」</mark>の意味にもなりますの（{D("harganya")}＝その値段）。くわしくは第13課で。</p>
<h3>動詞は辞書の形のまま</h3>
{align([("日本語", [("k1", "私は", ""), ("k2", "ご飯を", ""), ("k3", "食べる", "")]),
        ("インドネシア語", [("k1", D("Saya"), "サヤ"), ("k3", D("makan"), "マカン"), ("k2", D("nasi"), "ナシ")])], legend=False)}
<p>語順は<mark>英語と同じ「主語・動詞・目的語」</mark>。{D("makan")} は「食べる・食べた・食べている」のどれにもなり、時は文脈か第6・7課の語で示しますわ。{D("bekerja")}（働く）・{D("memasak")}（料理する）のように ber-・me- で始まる動詞は、第9・10課までは<mark>1語として</mark>覚えれば大丈夫ですの。</p>
{my("「帰る」は " + D("pulang") + " より " + M("balik") + "、「かばん」は " + M("beg") + "、「妻」は " + M("isteri") + " と綴りますの。")}
{rx("Ini buku saya.", "これは私の本です。")}
{rx("Saya makan nasi.", "私はご飯を食べます。")}
""")

sec("s3", "否定・疑問", "3　否定（tidak と bukan）と疑問詞 apa・siapa・mana", f"""
{core("動詞・形容詞の否定は " + D("tidak") + "、名詞の否定は " + D("bukan") + "。疑問詞は聞きたい場所にそのまま置く。場所の「どこ」は前置詞といっしょに " + D("di mana") + "・" + D("ke mana") + "・" + D("dari mana") + "。")}
{decide("tidak か bukan か", [("k3", "動詞・形容詞を打ち消す", D("tidak") + "：" + D("Saya tidak makan") + "（食べない）・" + D("tidak mahal") + "（高くない）"), ("k2", "名詞を打ち消す", D("bukan") + "：" + D("Ini bukan teh") + "（お茶ではない）")])}
<p>検定でよく狙われるのがこの使い分け。<mark>後ろが名詞なら bukan</mark>と覚えれば迷いませんわ。</p>
{tbl(["疑問詞", "意味", "例"], [
 [D("apa"), "何", D("Ini apa?") + "／" + D("Apa ini?")],
 [D("siapa"), "誰", D("Siapa nama Anda?") + "（お名前は？）"],
 [D("mana"), "どこ・どの", D("Toko mana?") + "（どの店？）"],
 [D("di mana"), "どこで・どこに", D("Di mana toilet?")],
 [D("ke mana"), "どこへ", D("Ke mana Anda pergi?")],
 [D("dari mana"), "どこから", D("Dari mana Anda?") + "（ご出身は？）"],
])}
<p>名前を聞くときは {D("apa")} ではなく<mark>{D("siapa")}</mark>を使いますの。日本語の「何」に引っぱられないでくださいませ。</p>
{my("「〜がない」は " + D("tidak ada") + " の代わりに一語の " + M("tiada") + " もよく使いますわ。「トイレ」は " + M("tandas") + "。")}
{rx("Saya tidak tahu.", "知りません。")}
{rx("Di mana toilet?", "トイレはどこですか。")}
""")

sec("s4", "疑問詞・場所", "4　いつ・いくら・どう・なぜ と場所の前置詞", f"""
{core("いつ " + D("kapan") + "・いくつ " + D("berapa") + "・どう " + D("bagaimana") + "・なぜ " + D("mengapa") + "（話しことば " + D("kenapa") + "）。場所は " + D("di") + "（で・に）・" + D("ke") + "（へ）・" + D("dari") + "（から）の三つで足りる。")}
{tbl(["疑問詞", "意味", "例", "マレー語"], [
 [D("kapan"), "いつ", D("Kapan Anda datang?"), M("bila")],
 [D("berapa"), "いくつ・いくら", D("Berapa harganya?"), M("berapa")],
 [D("bagaimana"), "どう", D("Bagaimana rasanya?"), M("bagaimana")],
 [D("mengapa") + "・" + D("kenapa"), "なぜ", D("Kenapa dia tidak datang?"), M("mengapa") + "・" + M("kenapa")],
])}
{flow([("k1", D("di"), "いる場所：" + D("Saya di rumah") + "（家にいる）"), ("k2", D("ke"), "行き先：" + D("pergi ke pasar") + "（市場へ行く）"), ("k3", D("dari"), "出どころ：" + D("datang dari Bandung") + "（バンドンから来る）")])}
<p>「〜にいる」に動詞はいりません。{D("Saya di rumah")} だけで「私は家にいます」ですの。乗り物は {D("naik")}＋乗り物：{D("naik bus")}（バスで）・{D("naik taksi")}（タクシーで）。</p>
{my("「いつ」は " + M("bila") + "。インドネシア語の " + D("bila") + " はおもに「〜するとき・もし」の書きことばなので、取り違えに注意ですわ。「病院」は " + M("hospital") + "、「空港」は " + M("lapangan terbang") + "。")}
{rx("Kapan Anda datang?", "いつ来ましたか。")}
{rx("Saya pergi ke pasar.", "私は市場へ行きます。")}
""")

sec("s5", "ada・数", "5　ada（ある・いる）と数・値段", f"""
{core(D("ada") + "＝ある・いる。否定は " + D("tidak ada") + "。数は 11〜19 が -" + D("belas") + "、十の位が -" + D("puluh") + "、百 -" + D("ratus") + "、千 -" + D("ribu") + "。「1」は se- になる（" + D("seratus") + "・" + D("seribu") + "）。")}
{tbl(["位置", "インドネシア語", "マレー語"], [
 ["上", D("di atas"), M("di atas")], ["下", D("di bawah"), M("di bawah")],
 ["前", D("di depan"), M("di hadapan")], ["後ろ", D("di belakang"), M("di belakang")],
 ["隣", D("di samping"), M("di sebelah")], ["中・外", D("di dalam") + "・" + D("di luar"), M("di dalam") + "・" + M("di luar")],
])}
<p>{D("Ada kopi?")}（コーヒーある？）と聞かれたら、{D("Ada")}（あります）か {D("Tidak ada")}（ありません）。「持っている」は {D("punya")}：{D("Saya punya mobil")}。</p>
<h3>数の組み立て</h3>
{tbl(["数", "インドネシア語", "しくみ"], [
 ["1〜10", D("satu dua tiga empat lima enam tujuh delapan sembilan sepuluh"), "まる覚え"],
 ["15", D("lima belas"), "5＋-belas（10台）"],
 ["25", D("dua puluh lima"), "2×puluh（10）＋5"],
 ["100・1000", D("seratus") + "・" + D("seribu"), "se-（1）＋ratus・ribu"],
 ["25,000", D("dua puluh lima ribu"), "25×ribu"],
 ["100万", D("sejuta"), "se-＋juta"],
])}
<p>ルピアは桁が大きいので、値段は<mark>「〜千」の ribu</mark>で言うのがふつう。{D("Lima belas ribu")} なら15,000ルピアですわ。</p>
{my("8は " + M("lapan") + "、0は " + M("kosong") + "（インドネシア語でも電話番号では kosong と言う人がいますの）。「持っている」は " + D("punya") + " より " + M("ada") + " をよく使いますわ。")}
{rx("Ada kamar kosong?", "空いている部屋はありますか。")}
{rx("Dua puluh lima ribu rupiah.", "2万5千ルピアです。")}
""")

sec("s6", "時刻・時", "6　時刻・曜日と sudah・belum・sedang", f"""
{core("時刻は " + D("jam") + "＋数。「〜時半」は " + D("setengah") + "＋<mark>次の</mark>時（" + D("jam setengah delapan") + "＝7時半）。動詞は変わらないので、" + D("sudah") + "（もう）・" + D("belum") + "（まだ〜ない）・" + D("sedang") + "（〜しているところ）を前に置く。")}
{decide("「7時半」の言い方", [("k1", "インドネシア語", D("jam setengah delapan") + "：8時に向かって半分"), ("k3", "マレー語", M("pukul tujuh setengah") + "：7時と半分")])}
<p>二つの言語で<mark>いちばん危ない違い</mark>がここ。インドネシア語の {D("setengah delapan")} を「8時半」と取ると1時間遅れてしまいますの。</p>
{tbl(["曜日", "インドネシア語", "マレー語"], [
 ["月", D("Senin"), M("Isnin")], ["火", D("Selasa"), M("Selasa")], ["水", D("Rabu"), M("Rabu")],
 ["木", D("Kamis"), M("Khamis")], ["金", D("Jumat"), M("Jumaat")], ["土", D("Sabtu"), M("Sabtu")],
 ["日", D("Minggu"), M("Ahad")],
])}
<p>曜日の前には {D("hari")}（日）を付けますの：{D("hari Senin")}。{D("minggu")} は小文字なら「週」で、{D("minggu lalu")}＝先週ですわ。</p>
{tbl(["語", "意味", "例"], [
 [D("sudah"), "もう〜した", D("Saya sudah makan") + "（もう食べた）"],
 [D("belum"), "まだ〜していない", D("Dia belum datang") + "（まだ来ない）"],
 [D("sedang"), "〜しているところ", D("Dia sedang tidur") + "（寝ているところ）"],
])}
<p>{D("Sudah makan?")}（もう食べた？）はあいさつ代わり。「まだ」と答えるときは {D("tidak")} ではなく<mark>{D("Belum")}</mark>の一語ですの。</p>
{my("時刻は " + M("pukul") + "、明日は " + M("esok") + "、昨日は " + M("semalam") + "（インドネシア語の " + D("semalam") + " は「ひと晩・昨夜」）。")}
{rx("Jam setengah delapan.", "7時半です。", "マレー語の行は「7時と半分」の順ですわ。")}
{rx("Saya sudah makan.", "私はもう食べました。")}
""")

sec("s7", "時の語・形容詞", "7　akan・pernah・masih と形容詞・比べ方", f"""
{core(D("akan") + "（〜するつもり）・" + D("pernah") + "（〜したことがある）・" + D("masih") + "（まだ〜している）・" + D("baru") + "（〜したばかり）を動詞の前に。形容詞は名詞の後ろ、比べるときは " + D("lebih") + "…" + D("daripada") + "、いちばんは " + D("paling") + "。")}
{tbl(["語", "意味", "例"], [
 [D("akan"), "〜するつもり・〜だろう", D("Saya akan pergi ke Bali")],
 [D("pernah"), "〜したことがある", D("Saya pernah ke Indonesia")],
 [D("belum pernah"), "〜したことがない", D("Dia belum pernah ke Jepang")],
 [D("masih"), "まだ〜している", D("Saya masih belajar")],
 [D("baru"), "〜したばかり", D("Saya baru datang")],
])}
<p>{D("pernah ke")}＋場所は「〜へ行ったことがある」。動詞 {D("pergi")} を省くのが自然ですわ。</p>
<h3>形容詞と比べ方</h3>
{flow([("k1", "そのまま", D("Rumah ini besar") + "（この家は大きい）"), ("k2", "比べる", D("Jakarta lebih besar daripada Bandung") + "（〜より大きい）"), ("k3", "いちばん", D("Ini paling murah") + "（これがいちばん安い）")])}
<p>「とても」は前に {D("sangat")}、または後ろに {D("sekali")}（{D("enak sekali")}）。「〜すぎる」は {D("terlalu")}。</p>
<h3>よく使う副詞</h3>
<p>頻度の高い副詞をまとめておきますわ。どれも<mark>形が変わらない</mark>ので、意味だけ覚えれば使えますの。</p>
{tbl(["語", "意味", "マレー語で違うもの"], [
 [D("selalu"), "いつも", "—"],
 [D("sering"), "よく（何度も）", M("kerap") + "（" + M("selalu") + " も「よく」に使う）"],
 [D("hanya") + "・" + D("cuma"), "〜だけ（" + D("cuma") + " は話し言葉）", "—"],
 [D("sedikit") + "・" + D("cukup"), "少し・足りる", "—"],
 [D("mungkin") + "・" + D("pasti"), "たぶん・きっと", "—"],
 [D("tentu saja") + "・" + D("memang"), "もちろん・確かに", M("sudah tentu") + "（もちろん）"],
 [D("segera") + "・" + D("langsung"), "すぐに・まっすぐ", M("terus") + "（まっすぐ）"],
 [D("tepat waktu"), "時間どおり", M("tepat pada masanya")],
])}
{my("「おいしい」は " + M("sedap") + "、「うれしい」は " + M("gembira") + "、「疲れた」は " + M("penat") + "、「のどが渇いた」は " + M("dahaga") + "、「難しい」は " + M("susah") + "。マレー語の " + M("senang") + " は「易しい」なので、インドネシア語の " + D("senang") + "（うれしい）と取り違えないでくださいませ。「要る」の " + D("butuh") + " はマレーシアでは別の意味の語になるので、" + M("perlu") + " を使いますの。")}
{rx("Saya pernah ke Indonesia.", "私はインドネシアに行ったことがあります。")}
{rx("Jakarta lebih besar daripada Bandung.", "ジャカルタはバンドンより大きい。")}
""")

sec("s8", "したい・お願い", "8　〜したい・できる・しなければ と、お願い・誘い・禁止", f"""
{core(D("mau") + "・" + D("ingin") + "（したい）、" + D("bisa") + "（できる）、" + D("harus") + "（しなければ）、" + D("boleh") + "（してよい）を動詞の前に。お願いは " + D("tolong") + "＋動詞、すすめは " + D("silakan") + "、誘いは " + D("mari") + "・" + D("ayo") + "、禁止は " + D("jangan") + "。")}
{tbl(["意味", "インドネシア語", "マレー語"], [
 ["〜したい", D("mau") + "・" + D("ingin"), M("mahu") + "・" + M("ingin")],
 ["〜できる", D("bisa"), M("boleh") + "・" + M("dapat")],
 ["〜しなければ", D("harus"), M("mesti")],
 ["〜してよい", D("boleh"), M("boleh")],
 ["〜してください（頼む）", D("tolong"), M("tolong")],
 ["どうぞ〜（すすめる）", D("silakan"), M("sila") + "・" + M("jemput")],
 ["さあ〜しよう", D("mari") + "・" + D("ayo"), M("jom")],
 ["〜しないで", D("jangan"), M("jangan")],
])}
<p>{D("tolong")} は<mark>相手に何かをしてもらう</mark>とき、{D("silakan")} は<mark>相手の得になることをすすめる</mark>とき。{D("Silakan duduk")}（どうぞお座りください）を {D("tolong")} にすると「座ってくれ」と頼む感じになりますの。</p>
{my(M("boleh") + " は「してよい」と「できる」の両方。" + M("Saya boleh bercakap bahasa Indonesia") + " は「話せる」ですわ。「さあ行こう」の " + M("Jom") + " はマレーシアらしい一語ですの。")}
<div class="note"><b>ここまでが検定D級の範囲</b>：受験記によると、D級は旅行で使う基本表現が中心で、読解・語彙・文法・作文・聞き取りの四択。第0〜8課の文型と単語で戦えますわ。第9課からはC級の山場、接辞に入りますの。</div>
{rx("Tolong bicara pelan-pelan.", "ゆっくり話してください。")}
{rx("Boleh saya masuk?", "入ってもいいですか。")}
""")

sec("s9", "ber-", "9　ber- の動詞：自分でする・〜を持つ", f"""
{core("ber- は目的語をとらない動詞を作る。意味は「自分でする」（" + D("bekerja") + "＝働く）と「〜を持つ・身につける」（" + D("bernama") + "＝〜という名前だ）。形は ber-、r で始まる語と最初の音節に r がある語は be-、" + D("ajar") + " だけ bel-。")}
{paradigm(["語幹 → 意味", "ber- の形"], [
 (D("main") + "（遊び）→ 遊ぶ", "ber+main|"),
 (D("kerja") + "（仕事）→ 働く", "be+kerja|"),
 (D("renang") + "（泳ぎ）→ 泳ぐ", "be+renang|"),
 (D("ajar") + "（教え）→ 勉強する", "bel+ajar|"),
], hot=[(0, 1), (1, 1), (2, 1), (3, 1)])}
<p>カードの「変化」チップでは、<mark>接頭辞を紅</mark>、もとの語（語幹）を黒で示しますの。「形が変わる」印は be-・bel- のように接頭辞の形が動いた語ですわ。</p>
<h3>ber-＋名詞：「〜を持つ・〜である」</h3>
{tbl(["名詞", "ber- の形", "意味"], [
 [D("nama") + "（名前）", D("bernama"), "〜という名前だ"],
 [D("umur") + "（年齢）", D("berumur"), "〜歳だ"],
 [D("bahasa") + "（言語）", D("berbahasa"), "〜語を話す"],
 [D("sepeda") + "（自転車）", D("bersepeda"), "自転車で行く"],
 [D("dua") + "（2）", D("berdua"), "2人で"],
])}
<h3>ber-…-an：「互いに〜し合う」</h3>
<p>語幹を ber- と -an ではさむと、<mark>二人以上がし合う</mark>動作：{D("berpelukan")}（抱き合う）・{D("bersalaman")}（握手する）・{D("berkenalan")}（知り合う）。</p>
{my("ber- の働きは同じですわ。単語が違うだけで、「話す」" + M("bercakap") + "、「出発する」" + M("bertolak") + "、「会う」" + M("berjumpa") + "、「休暇を過ごす」" + M("bercuti") + "、「休む」" + M("berehat") + "。")}
{rx("Saya bekerja di bank.", "私は銀行で働いています。")}
{rx("Dia bernama Siti.", "彼女はシティという名前です。")}
""")

sec("s10", "meN-", "10　meN- の動詞と音の変化", f"""
{core("meN- は目的語をとる動詞を作る。N は後ろの音に合わせて m・n・ng・ny に変わり、語幹の最初の p・t・k・s は<mark>消えて鼻音に置き換わる</mark>。")}
{paradigm(["語幹（最初の音）", "meN- の形"], [
 (D("baca") + "（b）", "mem+baca|"),
 (D("pakai") + "（p は消える）", "me+makai|"),
 (D("dengar") + "（d）", "men+dengar|"),
 (D("tulis") + "（t は消える）", "me+nulis|"),
 (D("cari") + "（c）・" + D("jual") + "（j）", "men+cari| / men+jual|"),
 (D("sapu") + "（s は消える）", "me+nyapu|"),
 (D("ajar") + "（母音）・" + D("gambar") + "（g）", "meng+ajar| / meng+gambar|"),
 (D("kirim") + "（k は消える）", "me+ngirim|"),
 (D("lihat") + "（l・r・m・n・ny・w・y）", "me+lihat|"),
 (D("cat") + "（1音節）", "menge+cat|"),
], hot=[(r, 1) for r in range(10)])}
{flow([("k1", "語幹の最初の音を見る", "b・p なら m、d・t・c・j なら n、母音・g・k・h なら ng、s なら ny"), ("k2", "p・t・k・s なら消す", D("pakai") + " → " + D("memakai") + "、" + D("tulis") + " → " + D("menulis")), ("k3", "l・r・m・n・w・y はそのまま", D("lihat") + " → " + D("melihat"))])}
<p>辞書を引くときは<mark>逆算</mark>が必要ですの。{D("menulis")} の me+n… は「t か n」、{D("menyapu")} の me+ny… は「s」、{D("memakai")} の me+m… は「p か m」、{D("mengirim")} の meng+母音 は「k か母音」。検定でも辞書形を問う問題がよく出ますわ。</p>
<h3>よく使う meN- の動詞</h3>
{tbl(["語幹", "meN- の形", "意味", "マレー語で違うもの"], [
 [D("jadi"), D("menjadi"), "〜になる", "—"],
 [D("coba"), D("mencoba"), "試す", M("mencuba")],
 [D("rasa"), D("merasa"), "感じる", M("berasa")],
 [D("bawa"), D("membawa"), "持って行く", "—"],
 [D("ambil"), D("mengambil"), "取る・（写真を）撮る", "—"],
 [D("terima"), D("menerima"), "受け取る（" + D("terima kasih") + " の terima）", "—"],
 [D("jemput"), D("menjemput"), "迎えに行く", "—"],
 [D("pesan"), D("memesan"), "注文する・予約する", "—"],
])}
<p>meN- の付かない動詞もありますわ：{D("kembali")}（戻る、マレー語は {M("balik")} も）・{D("tiba")}（着く）・{D("percaya")}（信じる）・{D("lupa")}（忘れる）。</p>
{my("音の変わり方はまったく同じ。違うのは単語で、「送る」" + M("menghantar") + "、「運転する」" + M("memandu") + "、「洗う」" + M("membasuh") + "、「渡る」" + M("melintas") + "、「わかる」" + M("faham") + "。")}
{rx("Dia menulis surat.", "彼は手紙を書きます。", "tulis の t が消えて n に。")}
{rx("Saya mengajar bahasa Jepang.", "私は日本語を教えています。")}
""")

sec("s11", "-kan・-i", "11　-kan と -i：動詞の向きを変える", f"""
{core("-kan は「〜させる・〜してあげる」（目的語を動かす）、-i は「〜に対して」（相手や場所を目的語にする）。頼むときは meN- を外して語幹＋-kan（" + D("bukakan") + "＝開けて）。")}
{tbl(["語幹", "-kan", "意味"], [
 [D("mati") + "（死ぬ・止まる）", D("matikan"), "止まらせる → 消す"],
 [D("hidup") + "（生きている）", D("hidupkan"), "生かす → つける"],
 [D("beli") + "（買う）", D("membelikan"), "（人に）買ってあげる"],
 [D("jelas") + "（はっきりした）", D("menjelaskan"), "はっきりさせる → 説明する"],
 [D("bersih") + "（きれいな）", D("membersihkan"), "きれいにする → 掃除する"],
])}
{tbl(["語幹", "-i", "意味"], [
 [D("dekat") + "（近い）", D("mendekati"), "〜に近づく"],
 [D("suka") + "（好き）", D("menyukai"), "〜を好む"],
 [D("hadir") + "（出席している）", D("menghadiri"), "〜に出席する"],
 [D("teman") + "（友だち）", D("menemani"), "〜に付き添う"],
 [D("masuk") + "（入る）", D("memasuki"), "〜に入る"],
])}
{decide("「手紙を送る」の二つの言い方", [("k1", "物が目的語：-kan", D("mengirimkan surat") + "（手紙を送る）"), ("k3", "人が目的語：-i", D("mengirimi dia surat") + "（彼に手紙を送る）")])}
<p>-kan は<mark>動くもの</mark>、-i は<mark>動作の向かう先</mark>を目的語にする、と覚えると整理できますわ。{D("Tolong matikan lampu")}（電気を消して）のように、頼むときは meN- のない形を使いますの。</p>
{my("電気やテレビを「消す」は " + M("tutup") + "（閉める）、「つける」は " + M("pasang") + "。「名づける」は -i ではなく -kan で " + M("menamakan") + " と言いますわ。")}
{rx("Tolong matikan lampu.", "電気を消してください。")}
{rx("Dia mendekati pintu.", "彼はドアに近づきます。")}
""")

sec("s12", "受け身", "12　受け身：di- と「私が〜した」型、状態の ter-", f"""
{core("行為者が3人称・名詞なら di-＋語幹（行為者は " + D("oleh") + " で）。行為者が「私・あなた・私たち」なら「目的語＋（助動詞）＋" + D("saya") + "＋語幹」。ter- は「〜してある（状態）」「うっかり」「いちばん」。")}
{tbl(["能動", "受け身", "しくみ"], [
 [D("Ibu menulis surat ini"), D("Surat ini ditulis oleh ibu"), "meN- を di- に替える"],
 [D("Saya membaca buku itu"), D("Buku itu saya baca"), "saya＋語幹（meN- を外す）"],
 [D("Saya sudah membaca buku itu"), D("Buku itu sudah saya baca"), "助動詞は saya の前"],
])}
{flow([("k1", "行為者は誰？", "受け身の文を作るとき、まず確かめる"), ("k2", "彼・彼女・名詞なら", "di-＋語幹：" + D("dibaca oleh adik")), ("k3", "私・あなた・私たちなら", D("saya baca") + "・" + D("kami dengar") + "（di- は使わない）")])}
<p>インドネシア語は<mark>受け身がとても好きな言語</mark>。日本語なら能動で言う場面でも受け身が自然なことが多く、C級の読解にもたくさん出てきますわ。</p>
<h3>ter- の三つの顔</h3>
{tbl(["意味", "例", "訳"], [
 ["状態（〜してある）", D("terbuka") + "・" + D("tertutup") + "・" + D("tertulis"), "開いている・閉まっている・書いてある"],
 ["うっかり・思わず", D("tertinggal") + "・" + D("tertidur") + "・" + D("terjatuh"), "置き忘れる・眠ってしまう・転ぶ"],
 ["いちばん（形容詞に）", D("tertinggi") + "・" + D("terpandai"), "いちばん高い・いちばん賢い"],
])}
<h3>よく使う -kan・-i と ter- の語</h3>
{tbl(["語", "しくみ", "意味", "マレー語で違うもの"], [
 [D("memiliki"), "meN-＋milik＋-i", "持つ", M("mempunyai")],
 [D("melakukan"), "meN-＋laku＋-kan", "する・行う", M("buat") + "（話し言葉）"],
 [D("menggunakan"), "meN-＋guna＋-kan", "使う", "—"],
 [D("mendapatkan"), "meN-＋dapat＋-kan", "手に入れる・もらう", M("mendapat")],
 [D("mengatakan"), "meN-＋kata＋-kan", "言う", "—"],
 [D("menemukan"), "meN-＋temu＋-kan", "見つける", M("menjumpai") + "・" + M("terjumpa")],
 [D("mengunjungi"), "meN-＋kunjung＋-i", "訪れる", M("melawat")],
 [D("terjadi"), "ter-＋jadi", "起きる", M("berlaku")],
 [D("terlihat"), "ter-＋lihat", "見える", M("kelihatan")],
 [D("termasuk") + "・" + D("terakhir"), "ter-＋masuk・akhir", "含まれる・最後の", "—"],
 [D("tersebut"), "ter-＋sebut", "（書き言葉）先に述べた", "—"],
])}
<p>{D("menemukan")} の me+n… から語幹 {D("temu")}（t が消えた）を、{D("mengatakan")} の me+ng… から {D("kata")}（k が消えた）を逆算できれば、辞書が引けますわ。</p>
{my("受け身のしくみは同じですわ。「〜で作られた」は " + M("diperbuat daripada") + "、「聞こえる」は " + M("kedengaran") + "、「遅れる」は " + M("terlewat") + "。")}
{rx("Surat ini ditulis oleh ibu.", "この手紙は母が書きました。")}
{rx("Buku itu sudah saya baca.", "その本はもう読みました。", "私が行為者なので di- ではなく saya＋語幹ですの。")}
""")

sec("s13", "名詞を作る", "13　名詞を作る：peN-・-an・pe-…-an・ke-…-an と -nya", f"""
{core("peN- は「〜する人」、-an は「〜するもの」、pe(N)-…-an・per-…-an は「〜すること」、ke-…-an は「〜さ」と「困ったことが起きる」。ke-＋数は「〜番目」。")}
{tbl(["語幹", "動詞", "〜する人", "もの・こと"], [
 [D("tulis") + "（書く）", D("menulis"), D("penulis") + "（作家）", D("tulisan") + "（字）"],
 [D("jual") + "（売る）", D("menjual"), D("penjual") + "（売り手）", D("penjualan") + "（販売）"],
 [D("beli") + "（買う）", D("membeli"), D("pembeli") + "（買い手）", "—"],
 [D("ajar") + "（教え）", D("belajar") + "・" + D("mengajar"), D("pelajar") + "（学生）", D("pelajaran") + "（授業）"],
 [D("tanya") + "（たずねる）", D("bertanya"), "—", D("pertanyaan") + "（質問）"],
])}
<p>peN- の音の変わり方は<mark>meN- とまったく同じ</mark>（{D("menulis")}／{D("penulis")}、{D("membeli")}／{D("pembeli")}）。第10課の表がそのまま使えますの。</p>
<h3>ke-…-an の二つの顔</h3>
{tbl(["意味", "例", "訳"], [
 ["〜さ（抽象名詞）", D("kebersihan") + "・" + D("kesehatan") + "・" + D("keamanan"), "清潔さ・健康・治安"],
 ["困ったことが起きる", D("kehilangan") + "・" + D("kehujanan") + "・" + D("kesiangan"), "なくす・雨に降られる・寝坊する"],
])}
<h3>-nya のいろいろ</h3>
{tbl(["働き", "例", "訳"], [
 ["彼の・彼女の（第2課）", D("rumahnya"), "彼の家"],
 ["その（話に出ているもの）", D("harganya") + "・" + D("rasanya"), "その値段・その味"],
 ["なんて〜なんだ", D("Besarnya rumah itu!"), "その家の大きいこと！"],
 ["副詞にする", D("biasanya") + "・" + D("sebenarnya") + "・" + D("akhirnya"), "ふだん・実は・ついに"],
])}
<h3>「みんな・いくつか・ひとつ」</h3>
{tbl(["語", "意味", "例"], [
 [D("semua") + "・" + D("seluruh"), "すべての・〜じゅう", D("semua orang") + "（みんな）・" + D("seluruh dunia") + "（世界じゅう）"],
 [D("beberapa"), "いくつかの", D("beberapa teman") + "（何人かの友だち）"],
 [D("para"), "〜たち（人だけ）", D("para tamu") + "（お客さんたち）"],
 [D("seorang") + "・" + D("sebuah"), "1人の・1つの（se-＋数える語）", D("seorang kakak") + "・" + D("sebuah mobil")],
 [D("salah satu"), "〜のうちの一つ", D("salah satu kota") + "（町の一つ）"],
 [D("sesuatu") + "・" + D("seseorang"), "何か・誰か", D("Ada seseorang di luar")],
])}
<h3>社会のことば（C級の読解）</h3>
{tbl(["インドネシア語", "意味", "マレー語"], [
 [D("negara"), "国", M("negara")],
 [D("pemerintah"), "政府（peN-＋perintah）", M("kerajaan")],
 [D("masyarakat"), "社会・人々", M("masyarakat")],
 [D("daerah"), "地方", M("kawasan") + "（" + M("daerah") + " は行政区の「郡」）"],
 [D("perusahaan"), "会社（per-＋usaha＋-an）", M("syarikat")],
 [D("kepulauan"), "諸島（ke-＋pulau＋-an）", M("kepulauan")],
])}
<p>インドネシア語の {D("kerajaan")} は「王国」。マレーシアの新聞で {M("kerajaan")} を見たら「政府」と読みかえてくださいませ。</p>
{my("「健康」は " + M("kesihatan") + "、「答え」は " + M("jawapan") + "、「質問」は " + M("soalan") + "、「販売」は " + M("jualan") + "。マレー語の " + M("keselamatan") + " は「治安・安全」、インドネシア語の " + D("keselamatan") + " は「無事」と、少し意味がずれますわ。")}
{rx("Dia penulis terkenal.", "彼は有名な作家です。")}
{rx("Pemerintah membangun jalan baru.", "政府は新しい道路を造っています。")}
{rx("Saya kehilangan paspor.", "パスポートをなくしました。")}
""")

sec("s14", "yang・接続詞", "14　yang と文をつなぐことば", f"""
{core(D("yang") + " は名詞を後ろから説明する。後ろには形容詞・動詞・受け身・「saya＋語幹」が来る。" + D("yang") + " だけで「〜なもの・〜する人」。接続詞は文の前に置く。")}
{align([("日本語", [("k1", "帽子をかぶっている", ""), ("k2", "人", "")]),
        ("インドネシア語", [("k2", D("orang"), "オラン"), ("k1", D("yang memakai topi"), "ヤン ムマカイ トピ")])], legend=False)}
{tbl(["yang の後ろ", "例", "訳"], [
 ["形容詞", D("rumah yang besar"), "大きい家（大きいほうの家）"],
 ["動詞", D("teman yang tinggal di Bali"), "バリに住んでいる友だち"],
 ["受け身", D("mobil yang dijual"), "売りに出ている車"],
 ["saya＋語幹", D("buku yang saya baca"), "私が読んだ本"],
 ["（名詞なし）", D("yang merah"), "赤いの"],
])}
<p>{D("Siapa yang datang?")}（来たのは誰？）のように、<mark>疑問詞＋yang</mark>で「〜したのは誰・何」と焦点を当てられますわ。</p>
<h3>文をつなぐことば</h3>
{tbl(["意味", "インドネシア語", "マレー語"], [
 ["しかし", D("tetapi"), M("tetapi")],
 ["〜なので", D("karena"), M("kerana")],
 ["だから", D("jadi"), M("jadi")],
 ["もし〜なら", D("kalau"), M("kalau")],
 ["〜のとき", D("waktu") + "・" + D("ketika"), M("semasa") + "・" + M("ketika")],
 ["〜の前に・あとで", D("sebelum") + "・" + D("setelah"), M("sebelum") + "・" + M("selepas")],
 ["〜しながら", D("sambil"), M("sambil")],
 ["〜ても", D("walaupun") + "・" + D("meskipun"), M("walaupun") + "・" + M("meskipun")],
 ["〜ということ", D("bahwa"), M("bahawa")],
 ["〜するように", D("supaya"), M("supaya")],
 ["〜まで", D("sampai"), M("sehingga")],
])}
<h3>書き言葉のつなぎと前置詞</h3>
<p>C級の読解では<mark>書き言葉のつなぎ</mark>が増えますの。話し言葉の形と組にして覚えると楽ですわ。</p>
{tbl(["意味", "話し言葉", "書き言葉"], [
 ["しかし", D("tapi"), D("tetapi") + "・" + D("namun")],
 ["もし〜なら", D("kalau"), D("jika")],
 ["〜するように", D("supaya"), D("agar")],
 ["もう〜した", D("sudah"), D("telah")],
 ["彼・彼女", D("dia"), D("ia")],
 ["〜と（および）", D("dan"), D("serta")],
])}
{tbl(["語", "意味", "例"], [
 [D("sehingga"), "その結果", D("Dia sakit sehingga tidak masuk kerja")],
 [D("kemudian"), "それから", D("Kami makan, kemudian jalan-jalan")],
 [D("bahkan"), "〜さえ・それどころか", D("Dia bahkan tidak tahu nama saya")],
 [D("seperti") + "・" + D("tanpa"), "〜のような・〜なしで", D("kopi tanpa gula")],
 [D("hingga") + "・" + D("antara"), "〜まで・〜の間", D("hingga jam sepuluh")],
 [D("sekitar") + "・" + D("menurut"), "およそ・〜によると", D("menurut berita")],
 [D("tentang") + "・" + D("terhadap"), "〜について・〜に対して", D("buku tentang sejarah")],
 [D("melalui") + "・" + D("bagi"), "〜経由で・〜にとって", D("melalui Surabaya")],
 [D("saat"), "〜のとき", D("Saat saya tiba, …")],
])}
{my("つなぐことばはほぼ共通で、綴りが少し違うもの（" + M("kerana") + "・" + M("bahawa") + "）と、語が違うもの（" + M("selepas") + "・" + M("sehingga") + "）がありますの。「思う」は " + M("fikir") + "、「言う」は " + M("kata") + "。")}
{rx("Orang yang memakai topi itu guru saya.", "帽子をかぶっている人は私の先生です。")}
{rx("Dia sakit sehingga tidak masuk kerja.", "彼は病気で、仕事を休みました。", "マレー語の sehingga はふつう「〜まで」。結果はマレー語では jadi で言いますの。")}
{rx("Saya tidak masuk kerja karena sakit.", "具合が悪いので仕事を休みました。")}
""")

sec("s15", "掲示・まとめ", "15　掲示を読む・総まとめの会話", f"""
{core("掲示は短い。" + D("dilarang") + "＋動詞は禁止、" + D("harap") + "＋動詞はお願い、" + D("buka") + "・" + D("tutup") + " は営業中・閉店。会話は第0〜14課の組み合わせでできている。")}
{tbl(["掲示", "意味", "マレー語"], [
 [D("Dilarang masuk"), "立入禁止", M("Dilarang masuk")],
 [D("Dorong") + "・" + D("Tarik"), "押す・引く", M("Tolak") + "・" + M("Tarik")],
 [D("Buka") + "・" + D("Tutup"), "営業中・閉店", M("Buka") + "・" + M("Tutup")],
 [D("Keluar") + "・" + D("Pintu masuk"), "出口・入口", M("Keluar") + "・" + M("Masuk")],
 [D("Toilet pria") + "・" + D("Toilet wanita"), "男性用・女性用トイレ", M("Tandas lelaki") + "・" + M("Tandas wanita")],
 [D("Harap tenang"), "お静かに", M("Sila senyap")],
 [D("Antre di sini"), "ここに並んでください", M("Beratur di sini")],
])}
<p>マレーシアのドアの {M("Tolak")} は「押す」。インドネシア語の {D("tolak")} は「断る・押しのける」なので、<mark>同じ綴りで意味がずれる</mark>代表例ですわ。</p>
<h3>二つの言語の「同じ綴り・違う意味」</h3>
{tbl(["綴り", "インドネシア語", "マレー語"], [
 ["kereta", "列車", "車"],
 ["boleh", "〜してよい", "〜してよい・〜できる"],
 ["senang", "うれしい", "易しい"],
 ["setengah delapan", "7時半", "（7時半は tujuh setengah）"],
 ["semalam", "ひと晩・昨夜", "昨日"],
 ["jemput", "迎えに行く", "招く・どうぞ"],
])}
<div class="note"><b>検定C級に向けて</b>：受験記によると、C級は日常生活の文章と会話が中心で、受け身と接辞（第9〜13課）がよく出るうえ、語彙の量も大切だそうですの。語彙を広げるときは、新しい語を見たら<mark>語幹と接辞に分けて</mark>辞書を引く習慣をつけてくださいませ。</div>
{rx("Dilarang masuk.", "立入禁止。")}
{rx("Minum obat ini tiga kali sehari.", "この薬を1日3回飲んでください。", "マレー語では薬を「食べる」（makan ubat）と言いますの。")}
""")
