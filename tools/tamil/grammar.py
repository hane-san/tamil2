"""タミル語コースの文法項目と課の並び（2026-12-19 の改編。TAMIL_COURSE_AUDIT.md §10）。

make_items.py が読み込み、例文ごとに「使っている文法項目」を判定して、先取りのない課へ割り当てる。
- 項目の ID は、参照した市販の口語タミル語教科書の目次の番号（L8-2 なら第8課の2つ目）と対応づけるためのもの。
  教科書の文・説明はここに写さない。見出しはこの講座の言葉で書く。
- SUP-* は教科書の見出しにない補い、GAP-* は例文にあって教科書の目次に置き場のない形。
- PE-* は動詞の人称語尾の列（1人称単数の現在・過去・未来・否定、2人称、中性、3人称の人間）。

判定は構造ローマ字（形態素の境目つき）を語ごとに読む。決まった語の表（INF・CP など）にない形は、
WORDS_PLAIN（文法の印を持たない語）に載っていなければ止まる。新しい語形を足したら、ここで分類する。
"""
import re

# ---- 段とユニット（JSON の 22 ユニット＋教科書の目次にない形 X） ----------------------------------------
UNITS = [
    ("S0", 0, "文字と発音"),
    ("U1-1", 1, "名詞文と疑問"), ("U1-2", 1, "「〜の」と代名詞の形"), ("U1-3", 1, "与格・存在・否定"),
    ("U1-4", 1, "対格・所格・後置詞"), ("U1-5", 1, "と・から・で（道具）・複数"),
    ("U2-1", 2, "与格構文（人で形が変わらない述語）"), ("U2-2", 2, "不定詞とモーダル"),
    ("U2-3", 2, "動詞の現在（私）"), ("U2-4", 2, "過去（私）と動詞の型"), ("U2-5", 2, "未来（私）・しないつもり・私たち"),
    ("U3-1", 3, "あなたの語尾と命令"), ("U3-2", 3, "尋ねる・誘う・許可・禁止"),
    ("U4-1", 4, "モノが主語"), ("U4-2", 4, "形容・比較・最上"),
    ("U5-1", 5, "彼・彼女・その方"), ("U5-2", 5, "「〜して」でつなぐ"), ("U5-3", 5, "複合動詞"),
    ("U5-4", 5, "条件と譲歩"), ("U5-5", 5, "引用・連体形・とき"), ("U5-6", 5, "名詞化・目的・理由"),
    ("X", 6, "使役・自他・受け身・互いに"), ("U6", 6, "総合"),
]
UNIT_TITLE = {u: t for u, _, t in UNITS}

# ---- 課（16課）。各課はユニットの組。課の中の欄（part）はユニットの順 ---------------------------------
LESSONS = [
    ("s0", "文字と発音", ["S0"]),
    ("s1", "これは何・だれの", ["U1-1", "U1-2"]),
    ("s2", "ある・ない・〜に", ["U1-3"]),
    ("s3", "〜を・〜で・近くに", ["U1-4"]),
    ("s4", "私に〜がある", ["U2-1"]),
    ("s5", "したい・ねば・できる", ["U2-2"]),
    ("s6", "私は〜する", ["U2-3", "U1-5"]),
    ("s7", "私は〜した", ["U2-4"]),
    ("s8", "するつもり・私たち", ["U2-5"]),
    ("s9", "あなたに話す・頼む", ["U3-1", "U3-2"]),
    ("s10", "モノが主語・比べる", ["U4-1", "U4-2"]),
    ("s11", "彼・彼女と「〜して」", ["U5-1", "U5-2"]),
    ("s12", "複合動詞", ["U5-3"]),
    ("s13", "引用・連体形・とき", ["U5-5"]),
    ("s14", "条件・目的・理由", ["U5-4", "U5-6"]),
    ("s15", "使役・自他・総合", ["X", "U6"]),
]
UNIT_LESSON = {u: i for i, (_, _, us) in enumerate(LESSONS) for u in us}

# ---- 文法項目 → ユニット・見出し ----------------------------------------------------------------------------
TAGS = {
    # 第1段
    "L1-1": ("U1-1", "人称代名詞"), "L1-3": ("U1-1", "名詞文（AはB）"), "L1-4": ("U1-1", "はい・いいえの疑問 -ā"),
    "L3-4": ("U1-1", "焦点の தான்"), "SUP-deixis-wh": ("U1-1", "i・a・e の指示と疑問詞"),
    "L2-1": ("U1-2", "名詞のつなぎの形"), "L2-2": ("U1-2", "「〜の」-ōḍa"), "SUP-pron-case": ("U1-2", "代名詞の格の形"),
    "L4-1": ("U1-3", "「〜に・〜へ」与格"), "L4-3": ("U1-3", "ある・いる இருக்கு"), "L4-4": ("U1-3", "ない இல்லை"),
    "L6-4": ("U1-3", "人の所 -kiṭṭa"),
    "L3-3": ("U1-4", "「〜を」対格"), "L5-2": ("U1-4", "「〜で・〜に」場所"), "L7-2": ("U1-4", "後置詞"),
    "L15-4": ("U1-4", "強調の -ē"),
    "L6-2": ("U1-5", "「〜と一緒に」-ōḍa"), "L9-2": ("U1-5", "「〜から」起点"), "L11-3": ("U1-5", "「〜で」道具・原因"),
    "L11-4": ("U1-5", "複数 -kaḷ"), "L10-3": ("U1-5", "名詞＋名詞"), "L6-3": ("U1-5", "「〜も」-um"),
    "GAP-only": ("U1-5", "「〜だけ」மட்டும்"),
    # 第2段
    "L5-1": ("U2-1", "欲しい・要る வேணும்"), "L7-1": ("U2-1", "知っている தெரியும்"), "L14-1": ("U2-1", "分かる புரியும்"),
    "L17-1": ("U2-1", "好き பிடிக்கும்"), "L17-2": ("U2-1", "足りる போதும்"), "L10-2": ("U2-1", "気持ちの名詞"),
    "GAP-avail": ("U2-1", "手に入る கிடைக்கும்"),
    "L5-3": ("U2-2", "不定詞"), "L7-3": ("U2-2", "不定詞のつなぎ"), "L6-1": ("U2-2", "したい（不定詞＋ஆசை）"),
    "L5-4": ("U2-2", "-lām（しよう・してもよい）"), "L13-1": ("U2-2", "できる முடியும்"), "SUP-oblig": ("U2-2", "-ṇum（ねば・したい）"),
    "L3-1": ("U2-3", "動詞の基本"), "L8-1": ("U2-3", "動詞の組み立て"), "L8-2": ("U2-3", "人称語尾"),
    "L8-3": ("U2-3", "現在"), "L8-4": ("U2-3", "否定 -la"), "L4-2": ("U2-3", "様子の -ā（〜く・〜に）"),
    "PE1s-pres": ("U2-3", "私・現在"),
    "L9-1": ("U2-4", "過去"), "PE1s-past": ("U2-4", "私・過去"),
    "L11-1": ("U2-5", "未来"), "L11-2": ("U2-5", "しないつもり மாட்டேன்"), "PE1s-fut": ("U2-5", "私・未来"),
    "PE1s-neg": ("U2-5", "私・しないつもり"), "GAP-1pl": ("U2-5", "私たち -ōm"),
    # 第3段
    "L3-2": ("U3-1", "命令・依頼"), "L7-4": ("U3-1", "否定の命令"), "PE2": ("U3-1", "あなた・君"),
    "L16-3": ("U3-2", "誘い -lāmā"), "L18-3": ("U3-2", "誰か・何か -ō・-āvatu"), "L20-2": ("U3-2", "許可 -lāmā"),
    "L20-3": ("U3-2", "禁止 கூடாது"), "GAP-wh-um": ("U3-2", "誰も・何も＋否定"),
    "GAP-ttum": ("U3-2", "〜しましょうか -ṭṭumā"), "GAP-leave": ("U3-2", "行ってきます pōyiṭṭu varṟēṉ"),
    # 第4段
    "PE4": ("U4-1", "モノ（中性）"), "GAP-accu": ("U4-1", "もう〜した・なった -āccu"),
    "L9-3": ("U4-2", "名詞の前の形 -āṉa"), "L19-1": ("U4-2", "「〜もの」-tu"), "L19-2": ("U4-2", "比較 -viṭa"),
    "L19-3": ("U4-2", "最上"), "GAP-ordinal": ("U4-2", "〜番目 -āvatu"),
    # 第5段
    "PE5": ("U5-1", "彼・彼女・その方・人々"), "L12-5": ("U5-1", "みんな எல்லாரும்"),
    "L10-1": ("U5-2", "「〜して」連結形"),
    "L12-1": ("U5-3", "完了 -iṭu"), "L15-1": ("U5-3", "状態・経験 -irukku"), "L16-2": ("U5-3", "進行 -kiṭṭu iru"),
    "L12-4": ("U5-3", "するつもり（不定詞＋போறேன்）"), "GAP-kko": ("U5-3", "自分のために -kkō"),
    "GAP-vai": ("U5-3", "しておく -i vai"), "GAP-try": ("U5-3", "〜してみる pāru"),
    "L13-2": ("U5-4", "条件 -ā"), "L13-3": ("U5-4", "否定の条件"), "SUP-concess": ("U5-4", "譲歩 -ālum"),
    "L12-3": ("U5-5", "引用 -ṉṉu"), "L18-1": ("U5-5", "連体形"), "L18-2": ("U5-5", "否定の連体形"),
    "SUP-when": ("U5-5", "とき -ppō"),
    "L20-1": ("U5-6", "名詞化 -atu"), "L15-3": ("U5-6", "目的 -atukku"), "L17-3": ("U5-6", "「〜のために」-kkāka"),
    "L20-4": ("U5-6", "「〜ても」-um"), "SUP-because": ("U5-6", "理由 -atāla"),
    # 教科書の目次にない形
    "GAP-caus": ("X", "使役 vai"), "GAP-trans": ("X", "自動詞・他動詞の対"), "GAP-passive": ("X", "受け身"),
    "GAP-recip": ("X", "互いに"),
}
assert all(u in UNIT_TITLE for u, _ in TAGS.values())

# ---- 語の判定 ---------------------------------------------------------------------------------------------
PUNCT = ".,?!;:。、？！"
NOM_PRON = {"nāṉ", "nī", "nīṅka", "avar", "ivar", "avaṉ", "avaḷ", "avaṅka", "nāṅka", "nāma"}
OBL_PRON = re.compile(r"^(eṉ|eṉṉ|uṉ|uṉṉ|uṅkaḷ|uṅka|eṅkaḷ|nam|namm)(-|$)")
DEIXIS = {"itu", "atu", "inta", "anta", "iṅka", "iṅkē", "eṅka", "eṅkē", "eṉṉa", "evvaḷavu", "etu", "enta", "eppō",
          "eppaṭi", "ettaṉai", "ippō", "appō", "aṅka", "aṅkē", "yār", "ēṉ", "it-ai", "at-ai", "it-ai-viṭa"}
ADV_A = {"vēkamā", "nall-ā", "nallā", "nīḷam-ā", "maliv-ā", "peric-ā", "cuttam-ā", "vēkam-ā", "metuv-ā"}
COND_A = {"irunt-ā", "peyt-ā"}
INF = {"vāṅka", "pōka", "vara", "kuṭikka", "naṭakka", "paṭikka", "pēca", "cāppiṭa", "pākka", "ceyya", "eṭukka", "payaṉpaṭutta",
       "tiṟakka", "cirikka", "payaṉpaṭutta-k", "eṭukka-k", "vāṅka-p", "uṭkāra"}
CP = {"pōy", "cāppiṭṭu", "pāttu", "vāṅki", "kuṭiccu", "vantu", "ēṟi", "tiṟantu", "paṇṇi", "kāṇ-āma", "eḻuti"}
RP = {"pātta", "vanta", "vāṅkiṉa", "taṅkaṟa", "coṉṉa", "nikkaṟa", "varṟa", "tēṭaṟa", "cāppiṭṭa", "muṭiñca", "niṉṉa",
      "pōṟa"}
# vāṅka は「買う」の不定詞と「来てください」の二つ。文末なら命令（tag_sentence で判定）
IMPER = {"kūppiṭ-uṅka", "vaiṅka", "pōṅka", "collu-ṅka", "kāttiru-ṅka", "eḻutu-ṅka", "vā",
         "koṭu-ṅka", "pāru-ṅka", "pēcu-ṅka", "maṉṉicciṭu-ṅka"}
POSTP = {"pakkatt-ula", "paṟṟi", "tavira", "varai", "muṉṉāṭi", "mātiri", "appuṟam", "aḷav-ukku"}
NEG_LA = {"pākka-la", "kuṭikka-la", "pōka-la", "puriyala", "cāppiṭa-la"}
WORD_TAGS = {
    "vēṇum": ["L5-1"], "vēṇum-ā": ["L5-1", "L1-4"], "vēṇām": ["L5-1"],
    "teriyum": ["L7-1"], "teri-y-um-ā": ["L7-1", "L1-4"], "teriyātu": ["L7-1"],
    "puriyum": ["L14-1"], "puriyala": ["L14-1", "L8-4"],
    "piṭikkum": ["L17-1"], "piṭikkātu": ["L17-1"], "piṭikk-um-ā": ["L17-1", "L1-4"],
    "kiṭaikkum": ["GAP-avail"], "kiṭaikkātu": ["GAP-avail"], "kiṭaikk-um-ā": ["GAP-avail", "L1-4"],
    "pōyiṭṭu": ["GAP-leave"], "vara-ṭṭum-ā": ["GAP-ttum", "L1-4"],
    "āccu": ["GAP-accu"], "cāppiṭṭ-āccu": ["GAP-accu"], "cāppiṭṭ-ācc-ā": ["GAP-accu", "L1-4"],
    "pōtum": ["L17-2"],
    "kavalai": ["L10-2"], "cuvārasyam": ["L10-2"], "ācai": ["L6-1", "L10-2"],
    "muṭiyum": ["L13-1"], "muṭiyātu": ["L13-1"], "muṭiy-um-ā": ["L13-1", "L1-4"],
    "kūṭātu": ["L20-3"], "kūṭātu-ṉṉu": ["L20-3", "L12-3"],
    "irukku": ["L4-3"], "iru-kku": ["L4-3"], "irukk-ā": ["L4-3", "L1-4"], "illai": ["L4-4"], "illa": ["L4-4"],
    "tayār-ā": ["L1-4"], "ellārum": ["L12-5"], "tāṉ": ["L3-4"], "maṭṭum": ["GAP-only"],
    "nāṉ-um": ["L6-3", "L1-1"], "nāṉ-ē": ["L15-4", "L1-1"],
    "yār-ō": ["L18-3"], "ēt-ō": ["L18-3"], "yār-āvatu": ["L18-3"], "ēt-āvatu": ["L18-3"], "eṅkē-y-ō": ["L18-3"],
    "yār-um": ["GAP-wh-um"], "etuv-um": ["GAP-wh-um"],
    "pericu": ["L19-1"], "nallatu-ṉṉu": ["L19-1", "L12-3"], "cūṭ-āṉa": ["L9-3"], "reṇṭ-āvatu": ["GAP-ordinal"],
    "oruttar-ukku": ["GAP-recip"], "oruttar": ["GAP-recip"], "oruttar-ai": ["GAP-recip"],
    "evvaḷavu-ṉṉu": ["SUP-deixis-wh", "L12-3"], "vā-ṉṉu": ["L3-2", "L12-3"],
    "irukk-ā-ṉṉu": ["L4-3", "L1-4", "L12-3"], "iruntatu": ["PE4", "L4-3"],
    "kēḷvippaṭṭ-ēṉ": ["PE1s-past", "L9-1"],
}
# 文法の印を持たない語（名詞・数・時の語・副詞・名詞の前の形容詞）。新しい語はここか上の表で分類する。
WORDS_PLAIN = set("""
paṭam ṭikkeṭ kāpi nēttu iṉṉikku rūm taṇṇi tamiḻ hōṭṭal pas oru reṇṭu pai kōvil koñcam vēlai culapam naṇpar
puttakam rayil kaṭai vaḻi iṉṉum nēram maḻai vīṭu kārṭu katavu pōṉ ravi āṭṭō veḷiyē ōyvu cīkkiram ciṉṉa paṇam lēṭ
kaṭaṟkarai maṇi viṣayam uḷḷē nalla mutal rompa mūṇu pēr maṟupaṭiyum piraccaṉai ammā kuḻantai maram paṟavai tayār
kār vēṟa vaḻikāṭṭi aintu peyar patil putiya periya kaṭṭiṭam añcu cumār pattu nimiṣam nāḷ kāram kammi iṉṉaikku
uṭampu paḻaiya muṉpē cuttam pukkiṅ kēṉcal pēk puk utavi kaṭitam nāḷai-kku
vaṇakkam naṉṟi paravāyillai āmām cari ūr ceṉṉai nālu āṟu ēḻu eṭṭu oṇṇu
""".split())


def tag_word(w):
    """構造ローマ字の一語（句読点なし）の文法項目。決められない形は None。"""
    tags = set(WORD_TAGS.get(w, ()))
    if w in NOM_PRON:
        tags.add("L1-1")
    if OBL_PRON.match(w) and w not in ("eṉṉa", "eṅka", "eṅkē", "eṅkē-y-ō"):
        tags.add("SUP-pron-case")
    if w in DEIXIS:
        tags.add("SUP-deixis-wh")
    # 名詞化（-atu）。格の規則より先に読む（-t-ukku を与格と取らない）
    if re.search(r"(aṟa|kkaṟa|ṟa|tta|ṉa|nta|ṭṭa|āta)-(tu|t-ai|t-ukku|t-ukkāka|t-āla)$", w) and w != "peyta-tu":
        tags.add("L20-1")
        tags.update({"t-ukku": ["L15-3"], "ukkāka": ["L17-3"], "t-āla": ["SUP-because"], "t-ai": ["L3-3"]}.get(
            next((k for k in ("t-ukku", "ukkāka", "t-āla", "t-ai") if w.endswith(k)), ""), []))
        if "āta-" in w:
            tags.add("L18-2")
        return tags
    # 名詞の格・後置詞
    if re.search(r"-(ukku|akku|kku)$", w) and w not in ("iru-kku", "aḷav-ukku"):
        tags.add("L4-1")
    if re.search(r"-(ukkāka|kkāka)$", w):
        tags.add("L17-3")
    if re.search(r"-ai(-viṭa|-t|-p)?$", w):
        tags.add("L3-3")
    if w.endswith("viṭa"):
        tags.add("L19-2")
    if re.search(r"-(ula|la|ila)$", w) and w not in NEG_LA:
        tags.add("L5-2")
    if w.endswith("-lē-yē"):
        tags.update({"L5-2", "L15-4"})
    if "lēruntu" in w:
        tags.add("L9-2")
    if w.endswith("kiṭṭa"):
        tags.add("L6-4")
    if w.endswith("-ōṭa"):
        tags.add("ōṭa")
    if w.endswith("-āla"):
        tags.add("L13-1" if w == "eṉṉ-āla" else "L11-3")
    if w.endswith("kaḷ") and not w.startswith("uṅkaḷ"):
        tags.add("L11-4")
    if re.search(r"(att|ṭṭ|at-t)-(ukku|ula|ai|āla|ōṭa|ulēruntu|ukkāka)", w):
        tags.add("L2-1")
    if w in POSTP:
        tags.add("L7-2")
    if w in ADV_A:
        tags.add("L4-2")
    if w in COND_A:
        tags.add("L13-2")
    if w == "vara-la-ṉā":
        tags.update({"L13-3", "L8-4"})
    if w == "peyt-ālum":
        tags.update({"SUP-concess", "L20-4"})
    if w.endswith("-ppō"):
        tags.update({"SUP-when", "L18-1"})
    if w.endswith("ṉṉu") or w.endswith("-ṉu"):
        tags.add("L12-3")
    # 動詞のつなぐ形
    if w in INF:
        tags.add("L5-3")
    if w.endswith("lām") or w.endswith("lām-ā"):
        tags.update({"L5-4", "L7-3"})
    if w.endswith("lām-ā"):
        tags.add("lāmā")
    if re.search(r"-(k|p|ṇum)$", w):
        tags.add("L7-3")
    if w.endswith("-ṇum"):
        tags.add("SUP-oblig")
    if w in NEG_LA:
        tags.add("L8-4")
    if w in CP:
        tags.add("L10-1")
    if w.endswith("-kkiṭṭu"):
        tags.update({"L16-2", "L10-1"})
    if w in RP:
        tags.add("L18-1")
    if w == "pākk-āta":
        tags.add("L18-2")
    if w in IMPER:
        tags.add("L3-2")
    if w.endswith("-kkōṅka"):
        tags.update({"L3-2", "GAP-kko"})
    if w.endswith("-kkiṭṭ-ēṉ"):
        tags.add("GAP-kko")
    if re.search(r"-āt(ē|īṅka)$", w):
        tags.add("L7-4")
    if re.search(r"p-?paṭṭ-atu", w):
        tags.update({"GAP-passive", "PE4"})
    if w in ("vai-kkaṟ-āṅka", "vaikk-utu"):
        tags.add("GAP-caus")
    if w in ("niṟuttiṉ-āru", "māttiṉ-āṅka", "eḻuppiṉ-āṅka", "ōṭṭu-ṟ-āru"):
        tags.add("GAP-trans")
    if re.search(r"uṭṭ-ēṉ$", w) or "iṭuccu" in w or "uṭuccu" in w:  # 完了 pāttuṭṭ-ēṉ。cāppiṭṭ-ēṉ（食べた）は過去
        tags.add("L12-1")
    if "irukk-ēṉ" in w and w != "irukk-ēṉ":
        tags.add("L15-1")
    if w in ("tiṟant-irukku", "vecc-irukku"):
        tags.update({"L15-1", "L4-3"})
    # 文を終える動詞の人称語尾
    core = re.sub(r"-(ṉṉu|ṉu)$", "", w)
    if core.endswith("-ā") and (w.endswith("-ā-ṉṉu")):
        core = core[:-2]
    if core.endswith("ēṉ") and core != "ēṉ" and "PE1s-past" not in tags:  # ēṉ だけなら「なぜ」
        if core.startswith("māṭṭ"):
            tags.update({"PE1s-neg", "L11-2"})
        elif re.search(r"(ṟ-ēṉ|irukk-ēṉ)$", core):
            tags.update({"PE1s-pres", "L8-3"})
        elif re.search(r"(pp-ēṉ|v-ēṉ)$", core):
            tags.update({"PE1s-fut", "L11-1"})
        else:
            tags.update({"PE1s-past", "L9-1"})
    if core.endswith("-ōm"):
        tags.update({"GAP-1pl", {"ṟ": "L8-3", "p": "L11-1", "v": "L11-1"}.get(core[-4], "L9-1")})
    if core.endswith("-īṅka"):
        tags.add("PE2")
    if re.search(r"-(āṉ|ār|āru|āṅka)$", core) or core == "pōṟ-ā":
        tags.add("PE5")
        if core.startswith("māṭṭ"):
            tags.add("L11-2")
    if re.search(r"-(tu|utu|atu)$", core) and "paṭṭ-atu" not in core:
        tags.add("PE4")
    if (core.endswith("-um") and core not in WORD_TAGS and w not in ("yār-um", "etuv-um", "nāṉ-um")) or core == "tiṟakkum":
        tags.add("PE4")
    if w.endswith("-um-ā") and w not in WORD_TAGS:
        tags.update({"PE4", "L1-4"})
    if "iṭuccu" in core or "uṭuccu" in core:
        tags.add("PE4")
    if w.endswith("-ā") and w not in ADV_A and w not in COND_A and w != "pōṟ-ā" and "L1-4" not in tags:
        tags.add("q?")
    if w == "pōṟ-a":
        tags.add("pōṟ-a")
    if w == "peyta-tu":
        tags.add("PE4")
    if not tags and w not in WORDS_PLAIN:
        return None
    return tags


VERBISH = {"L4-3", "L4-4", "L5-1", "L7-1", "L14-1", "L17-1", "L17-2", "L10-2", "L6-1", "L13-1", "L20-3", "L5-3",
           "L5-4", "SUP-oblig", "L3-2", "L7-4", "L8-4", "L10-1", "L18-1", "L20-1", "PE1s-pres", "PE1s-past",
           "PE1s-fut", "PE1s-neg", "GAP-1pl", "PE2", "PE4", "PE5", "L12-1", "L15-1", "L16-2", "pōṟ-a",
           "GAP-avail", "GAP-leave", "GAP-ttum", "GAP-accu"}


def tag_sentence(target, sr, ja):
    """例文の文法項目の集合。分類できない語があれば ValueError。"""
    ws = [w.strip(PUNCT) for w in sr.split()]
    tags = set()
    for i, w in enumerate(ws):
        t = tag_word(w)
        if t is None:
            raise ValueError(f"unclassified word {w!r} in {target} — add it to grammar.py")
        if w == "vāṅka" and i == len(ws) - 1:
            t = {"L3-2"}  # 文末の வாங்க は「来てください」
        tags |= t
    if "ōṭa" in tags:
        tags.discard("ōṭa")
        tags.add("L6-2" if "一緒" in ja or "と話" in ja else "L2-2")
    if "lāmā" in tags:
        tags.discard("lāmā")
        tags.add("L20-2" if "てもよい" in ja or "てもいい" in ja else "L16-3")
    if "q?" in tags:
        tags.discard("q?")
        if "?" in target:
            tags.add("L1-4")
    if "pōṟ-a" in tags:
        tags.discard("pōṟ-a")
        tags.add("PE2" if "nī" in ws else "L18-1")
    for a, b in zip(ws, ws[1:]):
        if a in INF and b.startswith("pōṟ-") and ("つもり" in ja or "これから" in ja):
            tags.add("L12-4")
        if a in CP and b.startswith("vecc"):
            tags.add("GAP-vai")
        if a in CP and b.startswith("pāru-"):
            tags.add("GAP-try")
    if any(w.endswith("lē-yē") for w in ws) and "tāṉ" in ws:
        tags.add("L19-3")
    if re.search(r"kāpi kaṭai|tamiḻ paṭam|rayil nēram|kāram kammi", sr):
        tags.add("L10-3")
    if not tags & VERBISH or (tags & VERBISH) == {"L4-4"}:
        tags.add("L1-3")
    if "PE1s-pres" in tags:
        tags.update({"L3-1", "L8-1", "L8-2"})
    unknown = tags - set(TAGS)
    assert not unknown, (unknown, target)
    return tags


def unlock_lesson(tags):
    """先取りなしで置ける最初の課（項目の課のうち一番後ろ）。"""
    return max((UNIT_LESSON[TAGS[t][0]] for t in tags), default=1)


# ---- 課の中の欄（例文カードの見出し「練習N」）-----------------------------------------------------------------
# 欄は解説（content.py）の見出しと同じ順に並べる。文は、当てはまる欄のうち一番後ろの欄へ置く。
# だから、欄の中の文は「その欄までに解説した形」だけでできている。最初の欄は、ほかに当てはまらない文の置き場。
# 判定は (文法項目の集合 t, 構造ローマ字 s) を取る。課をまたぐ割り当て（unlock_lesson・UNITS）には使わない。
def _has(*names):
    return lambda t, s: any(n in t for n in names)


def _re(pattern):
    rx = re.compile(pattern)
    return lambda t, s: bool(rx.search(s))


BLOCKS = {
    1: [("これは〜です（名詞文）", None),
        ("「〜ですか」と「何・どこ・いくら」", lambda t, s: "L1-4" in t or bool(re.search(r"\b(eṉṉa|eṅkē|evvaḷavu|yār|ēṉ)(?!\w)", s))),
        ("「〜の」：私の・あなたの・ラヴィの", lambda t, s: bool({"SUP-pron-case", "L2-2"} & set(t)) or "yār vīṭu" in s),
        ("あいさつと自己紹介：名前・出身", _re(r"^(vaṇakkam|rompa naṉṟi|paravāyillai)|\bpeyar\b|\būr\b"))],
    2: [("ある・ない", None),
        ("〜ではない", lambda t, s: "itu " in s and "L4-4" in t),
        ("ありますか・どこにありますか", lambda t, s: "L1-4" in t or "eṅkē" in s or "eṉṉa" in s),
        ("持っている（手元にある）", _has("L6-4"))],
    3: [("〜に・〜で（場所の -la）", None),
        ("近くに・〜以外", _has("L7-2"))],
    4: [("欲しい・要る", None),
        ("好き・分かる・知らない", _has("L17-1", "L14-1", "L7-1")),
        ("手に入る・足りる", _has("GAP-avail", "L17-2")),
        ("人を替える：君に・あなたに・その方に", _re(r"^(uṉ-akku|uṅkaḷ-ukku|avar-ukku)")),
        ("いくつ・どれくらい", _re(r"^(ettaṉai|evvaḷavu)"))],
    5: [("できる・できない", None),
        ("〜したい", _has("L6-1")),
        ("〜しなければ（-ṇum）", _has("SUP-oblig")),
        ("〜しましょう（-lām）", _has("L5-4"))],
    6: [("行く・来る・いる（私・現在）", None),
        ("見る・飲む・買う・食べる", _re(r"(pākkaṟ|kuṭikkaṟ|vāṅkaṟ|cāppiṭu-ṟ)-ēṉ")),
        ("〜しに行く（不定詞＋行き先）", lambda t, s: "L5-3" in t and "PE1s-pres" in t),
        ("〜しない・していない（-la）、様子の「〜く」", lambda t, s: "L8-4" in t or "L4-2" in t),
        ("も・だけ・こそ", _has("L6-3", "GAP-only", "L3-4", "L15-4")),
        ("〜と一緒に・〜から", _has("L6-2", "L9-2")),
        ("「で」：道具・原因・乗り物", lambda t, s: "L11-3" in t or bool(re.search(r"\b(pas|āṭṭō)-la\b", s))),
        ("名詞＋名詞（タミル映画・コーヒー店）", _has("L10-3"))],
    7: [("見た・食べた・尋ねた（tt・ṭṭ の型）", None),
        ("飲んだ・置いた（cc の型）", _re(r"(kuṭicc|vecc)-ēṉ")),
        ("来た・行った・買った・話した（nd・n の型）", _re(r"(vant|pōṉ|vāṅkiṉ|pēciṉ)-ēṉ")),
        ("「〜を」が付く・付かない", lambda t, s: "L3-3" in t or s.startswith("oru paṭam"))],
    8: [("〜するつもり（私・未来）", None),
        ("〜しません（意志）", _has("L11-2")),
        ("私たち", _has("GAP-1pl"))],
    9: [("あなたは〜", None),
        ("〜してください", _has("L3-2")),
        ("〜しないでください", _has("L7-4")),
        ("〜しましょうか・してもいいですか", _has("L16-3", "L20-2")),
        ("〜してはいけません", _has("L20-3")),
        ("誰か・何か・誰も", _has("L18-3", "GAP-wh-um")),
        ("別れのあいさつ：行ってきます・また明日", lambda t, s: bool({"GAP-leave", "GAP-ttum"} & set(t)) or "pākka-lām" in s)],
    10: [("モノの今・これから", None),
         ("モノの過去", _re(r"(niṉṉ|tiṟant|eḻunt)-atu")),
         ("もう〜した・〜になった（āccu）", _has("GAP-accu")),
         ("良い・大きい・熱い（形容）", _has("L4-3", "L19-1", "L9-3", "GAP-ordinal")),
         ("比べる：より・くらい・ように", lambda t, s: "L19-2" in t or bool(re.search(r"aḷav-ukku|mātiri", s))),
         ("この中でいちばん", _has("L15-4"))],
    11: [("彼・彼女・その方", None),
         ("その人たち・みんな・誰か", _re(r"-āṅka\?|-āṅka\.")),
         ("昨日・明日の三人称", _re(r"(pōṉ|pōv|tiṟant)-(ār|āṅka)")),
         ("〜して、〜する", _has("L10-1"))],
    12: [("いま〜しているところ", None),
         ("もう〜してしまった（私）", lambda t, s: "L12-1" in t and "PE1s-past" in t),
         ("〜しておいた", _has("GAP-vai")),
         ("〜したことがある・〜してある", _has("L15-1")),
         ("変わってしまった（モノ）", lambda t, s: "L12-1" in t and "PE4" in t),
         ("これから〜する", _has("L12-4")),
         ("自分のために", _has("GAP-kko")),
         ("ためしに〜してみる", _has("GAP-try"))],
    13: [("〜する〇〇（今・これから）", None),
         ("〜した〇〇・していない〇〇", _re(r"\b(pātta|pākk-āta|vanta|vāṅkiṉa|coṉṉa|cāppiṭṭa)\b")),
         ("「〜」と言った・来るように言った", _re(r"coṉṉ-")),
         ("〜と思う・か尋ねた・と聞いた", lambda t, s: "L12-3" in t and not re.search(r"coṉṉ-", s)),
         ("〜するとき・した後で・するまで", lambda t, s: "SUP-when" in t or bool(re.search(r"appuṟam| varai ", s)))],
    14: [("もし〜なら・〜ても", None),
         ("〜すること・〜したもの", _has("L20-1")),
         ("人のために", lambda t, s: "L17-3" in t and "L20-1" not in t),
         ("〜するために・する前に・ので", lambda t, s: "L20-1" in t and bool({"L15-3", "L17-3", "SUP-because"} & t))],
    15: [("〜させる", None),
         ("止まる／止める（何かを動かす）", _has("GAP-trans")),
         ("互いに・〜される", _has("GAP-recip", "GAP-passive"))],
}


def block(lesson, tags, sr):
    """課の中の欄の番号（0から）と見出し。"""
    hit = [i for i, (_, test) in enumerate(BLOCKS[lesson]) if test and test(set(tags), sr)]
    i = max(hit) if hit else 0
    return i, BLOCKS[lesson][i][0]
