"""ネパール語コースの課の割り当て（文法項目の判定）。

source.json（公開済みの600文。語形・読み・訳・分解訳は変えない）の各文について、
ローマ字の語から文法項目（UNITS）を判定し、いちばん後ろの課の項目でその文の課を決める。
課 N の例文は、課 N までに解説する文法だけでできている（先取りしない）。

課の並びは「名詞と存在・持つ・比べる → 私（感じる・する・した・している・できる）→ あなた（頼む・なさった）→ 補助動詞 → 修飾 → 文の連鎖 → 自他・受け身」。
タミル語の16課（tools/tamil/grammar.py）と同じ考え方で、ネパール語に合わせて組み替えた。
"""
import re

# (unit, lesson, title)
UNITS = [
    ("W0", 0, "文字と音を見分ける語"),
    ("N1", 1, "名詞文 हो・होइन"), ("N2", 1, "「〜の」-को・मेरो"), ("N3", 1, "疑問詞 के・को・कहाँ・कति"),
    ("E1", 2, "いる・ある छु・छ"), ("E2", 2, "場所の -मा"),
    ("P1", 3, "持っている -सँग"), ("P2", 3, "複数 -हरू・छन्・हुन्"), ("P3", 3, "数える -वटा・-जना"),
    ("C1", 3, "比べる -भन्दा・सबैभन्दा"), ("C2", 3, "も・だけ पनि・मात्र"), ("C3", 3, "名詞の後ろの語 -बाट・-ले・-को लागि"),
    ("D1", 4, "感じる人は मलाई"),
    ("V1", 5, "私は〜する -छु"), ("V2", 5, "しない -दिनँ"), ("V3", 5, "何時に・いつ・なぜ"),
    ("T3", 6, "〜だった・いた थिएँ"), ("Q1", 6, "私は〜した -एँ"), ("Q2", 6, "しなかった -इनँ"),
    ("Q3", 6, "मैले：他動詞の過去の主語"), ("T5", 6, "以前は〜していた -थेँ"),
    ("T1", 7, "〜しているところ -दै छु"), ("T2", 7, "したことがある・した状態 -एको छु"),
    ("T4", 7, "これから・〜しよう・〜でしょう"),
    ("M5", 8, "〜しに行く -न"), ("M1", 8, "できる -न सक्छु"), ("M2", 8, "したい -न चाहन्छु"),
    ("M3", 8, "しなければ -नुपर्छ"), ("M4", 8, "してもいい -न हुन्छ"),
    ("Y1", 9, "あなたは〜です हुनुहुन्छ"), ("Y2", 9, "あなたは〜なさる -नुहुन्छ"),
    ("Y6", 10, "お願い・禁止 -नुहोस्"), ("Y3", 10, "親しいあなた तिमी"),
    ("Y4", 11, "あなたは〜なさった -नुभयो"), ("Y5", 11, "なさったことがある・なさっている"),
    ("A1", 12, "もう〜した -इसक्नु"), ("A2", 12, "〜し続ける -इरहेको"), ("A3", 12, "〜してあげる・していただく -इदिनु"),
    ("R1", 13, "〜する〇〇 -ने"), ("R2", 13, "〜した〇〇 -एको"), ("R3", 13, "〜する予定 -ने हो"),
    ("K1", 14, "〜するとき -दा"), ("K2", 14, "後で・前に・ながら"), ("K3", 14, "〜ので -एकोले・किनभने"),
    ("K4", 14, "〜なら・〜ても भने・-ए पनि"), ("K5", 14, "〜すること・〜という -नु・भन्ने"),
    ("X1", 15, "自分で動く・動かす・させる"), ("X2", 15, "受け身 -इन्छ・-इयो"), ("X3", 15, "受け身の分詞 -इने・-इएको"),
]
UNIT_LESSON = {u: l for u, l, _ in UNITS}
UNIT_TITLE = {u: t for u, _, t in UNITS}
UNIT_ORDER = {u: i for i, (u, _, _) in enumerate(UNITS)}

LESSONS = [
    ("文字", "0　文字と発音：字は「子音＋母音のしるし」ですの"),
    ("これは", "1　これは何・だれの：हो と -को ですの"),
    ("いる・ある", "2　いる・ある・元気：छ と -मा ですの"),
    ("持つ・比べる", "3　持っている・数える・比べる：名詞の後ろの語ですの"),
    ("私に", "4　私に〜：感じる人は मलाई ですの"),
    ("する", "5　私は〜する：-छु と、物は無印・人は -लाई ですの"),
    ("した", "6　〜だった・〜した：過去の -एँ と मैले ですの"),
    ("している", "7　している・したことがある・これから：छु が助っ人になりますの"),
    ("できる", "8　したい・できる・しなければ：不定詞 -न に一語ですの"),
    ("あなた", "9　あなたは〜なさる：तपाईं と -नुहुन्छ ですの"),
    ("お願い", "10　お願いと、親しい तिमी：-नुहोस् ですの"),
    ("なさった", "11　なさった・なさったことがある：-नुभयो ですの"),
    ("補助動詞", "12　もう〜した・し続ける・してあげる：補助動詞ですの"),
    ("修飾", "13　名詞を飾る：-ने と -एको ですの"),
    ("つなぐ", "14　とき・ので・なら・ても：文をつなぎますの"),
    ("自他・受け身", "15　自他・させる・受け身と、全体の見渡しですの"),
]

def S(s): return set(s.split())

COP = S("hũ ho hoina hoinã")
GEN = S("mero bihānko deśko gharko jāpānko pasalko sāthīko tapāī̃ko āmāko")
QW = S("ke ko kahā̃ kasko kati kun kasto")
CHA = S("cha chu chainã chaina")
LOC = S("aphismā basmā ciyāmā dinmā gharmā hoṭalmā jāpānmā koṭhāmā kāṭhmāḍaũmā naksāmā nepālmā nepālīmā parivārmā pasalmā ṭebalmā yahā̃")
SANGA = S("kosãga masãga sāthīsãga tapāī̃sãga āmāsãga")
PLUR = S("gharharū kitābharū koṭhāharū momoharū sāthīharū chan hun haũ yī merā merī rāmrā mīṭhā ṭhūlā aglī hāmī")
COUNT = S("euṭā duiwaṭā tīnwaṭā katiwaṭā janā")
CMP = S("ciyābhandā dāibhandā hijobhandā hoṭalbhandā jāpānībhandā koṭhābhandā sabaibhandā")
ALSO = S("pani mātra")
POST = S("aphisbāṭa jāpānbāṭa kahā̃bāṭa sāthībāṭa yahā̃bāṭa lāgi agāḍi pasalsamma hātle kalamle")
DAT = S("baccālāī bahinīlāī kaslāī malāī sāthīlāī tapāī̃lāī uhā̃lāī yaslāī āmālāī thāhā man lāgyo cāhiyo sanco yād āũcha āũdaina bhayo parcha")
PRES = S("banāũchu baschu bolchu bujhchu cinchu dinchu garchu herchu hunchu jānchu khānchu kinchu lekhchu paḍhchu piũchu sikchu sutchu āũchu baschan thākcha")
PRESNEG = S("boldinã bujhdinã gardinã herdinã jā̃dinã khā̃dinã piũdinã")
QV = S("kahile kina kasarī baje")
PAST = S("basẽ bheṭẽ bujhẽ diẽ garẽ gaẽ herẽ khāẽ kinẽ lekhẽ paḍhẽ piẽ sikẽ sunẽ sutẽ thākẽ uṭhẽ āẽ āyo")
PASTNEG = S("bujhinã gainã khāinã kininã")
ERG = S("maile kasle āmāle tapāī̃le")
WAS = S("thiẽ thiyo thiena")
HABPAST = S("basthẽ paḍhthẽ piũthẽ")
FUT = S("jānechu garnechu holā parlā āulā jāũlā liũlā piũlā āũlā jāaũ khāaũ basaũ")
INF = S("basna bheṭna bolna garna herna jāna khicna khāna pakāuna paḍhna piuna sikna āuna")
CAN = S("sakchu sakdinã")
WANT = S("cāhanchu lāgcha")
MUST = S("garnuparcha jānuparcha siknuparcha tirnuparcha uṭhnuparcha jānupardaina")
HON = S("hunuhuncha hunuhunna")
HONV = S("basnuhuncha bolnuhuncha bujhnuhuncha cinnuhuncha cāhanuhuncha garnuhuncha hālnuhuncha jānuhuncha khānuhuncha "
         "paḍhnuhuncha piunuhuncha saknuhuncha sutnuhuncha uṭhnuhuncha āunuhuncha jānuhunna piunuhunna uhā̃ hunuholā āunuholā")
TIMI = S("timī timīlāī timīsãga timīle chau hau baschau bolchau garchau khānchau khā̃dainau āū khāū nagara")
HONPAST = S("basnubhayo bheṭnubhayo bujhnubhayo dekhnubhayo garnubhayo hernubhayo jānubhayo khānubhayo kinnubhayo paḍhnubhayo "
            "piunubhayo rākhnubhayo siknubhayo sutnubhayo thāknubhayo uṭhnubhayo āunubhayo khānubhaena kinnubhaena āunubhaena "
            "gayau khāyau piyau āyau")
REQ = S("basnuhos bhannuhos bolnuhos dhunuhos dinuhos garnuhos hernuhos kholnuhos khānuhos laijānuhos lekhnuhos nabasnuhos "
        "nagarnuhos nahernuhos napiunuhos parkhanuhos sodhnuhos āunuhos")
DONE = S("bhaisakyo bhaisakẽ gaisakyo garisakẽ herisakẽ khāisakẽ kinisakẽ lekhisakẽ paḍhisakẽ piisakẽ pugisakẽ sikisakẽ paḍhisakchu "
         "herisaknubhayo khāisaknubhayo pugisaknubhayo āisaknubhayo khāisakepachi bhaisakekole")
KEEP = S("gariraheko pariraheko parkhiraheko sikiraheko suniraheko garirahanchu sikirahanchu")
FOR = S("bhanidinchu garidinchu kinidinchu pakāidiẽ paḍhidiẽ bhanidinuhos bolidinuhos dekhāidinuhos garidinuhos khicidinuhos "
        "kholidinuhos parkhidinuhos paḍhidinuhos")
NE = S("basne becne bolne garne hā̃sne jāne jānne khāne nakhāne pakāune piune sikne")
WHEN = S("chãdā hũdā jā̃dā khā̃dā pakāũdā āũdā belā")
SEQ = S("khāepachi khāisakepachi pugepachi sakiepachi uṭhepachi āepachi āipugepachi jānuaghi khānuaghi sutnuaghi")
BECAUSE = S("bhaekole bhaisakekole nabhaekole parekole thākekole kinabhane")
IF = S("bhane bhae thāke pare")
NOUNCL = S("siknu khicnu bhanne bhanẽ")
TRANS = S("pākyo pakāẽ banyo banāẽ khulyo kholẽ khulcha balyo bālẽ umliyo umālẽ uṭhāunubhayo hãsāẽ khuwāẽ garāẽ "
          "dekhāunuhos sunāunuhos sikāũchu sikāunuhuncha")
PASS = S("banāincha bhanincha bolincha kholincha khāincha kinincha lekhincha manāincha paḍhincha piincha pāincha sunincha banāiyo bheṭiyo sakiyo")
PASSP = S("banāieko diieko garieko kholieko lekhieko paḍhieko paṭhāieko sakieko banāine boline khāine manāine pāine sunine")
AUX_AFTER = S("chu cha chaina chan thiẽ")

TABLE = [(COP, "N1"), (GEN, "N2"), (QW, "N3"), (CHA, "E1"), (LOC, "E2"), (SANGA, "P1"), (PLUR, "P2"), (COUNT, "P3"),
         (CMP, "C1"), (ALSO, "C2"), (POST, "C3"), (DAT, "D1"), (PRES, "V1"), (PRESNEG, "V2"), (QV, "V3"),
         (PAST, "Q1"), (PASTNEG, "Q2"), (ERG, "Q3"), (WAS, "T3"), (HABPAST, "T5"), (FUT, "T4"), (CAN, "M1"), (WANT, "M2"), (MUST, "M3"),
         (HON, "Y1"), (HONV, "Y2"), (TIMI, "Y3"), (HONPAST, "Y4"), (REQ, "Y6"), (DONE, "A1"), (KEEP, "A2"), (FOR, "A3"),
         (NE, "R1"), (WHEN, "K1"), (SEQ, "K2"), (BECAUSE, "K3"), (IF, "K4"), (NOUNCL, "K5"),
         (TRANS, "X1"), (PASS, "X2"), (PASSP, "X3")]

def words(roman):
    return [w.strip(".,?!") for w in roman.lower().split()]

def tag_sentence(roman):
    """ローマ字の文から文法項目（UNITS の id）の集合を返す。知らない語の変化形は止める（判定漏れを防ぐ）。"""
    ws = words(roman)
    tags = set()
    for i, w in enumerate(ws):
        nxt = ws[i + 1] if i + 1 < len(ws) else ""
        prv = ws[i - 1] if i else ""
        for group, unit in TABLE:
            if w in group:
                tags.add(unit)
        if w in INF:
            tags.add({"sakchu": "M1", "sakdinã": "M1", "saknuhuncha": "M1", "cāhanchu": "M2", "cāhanuhuncha": "M2",
                      "man": "M2", "huncha": "M4"}.get(nxt, "M5"))
        if w == "huncha" and prv not in INF:
            tags.add("X1" if prv == "band" else "V1")
        if w.endswith("dai"):
            tags.add("T1" if nxt in AUX_AFTER else "Y5" if nxt == "hunuhuncha" else "K2")
        if w.endswith("eko") and w not in PASSP and w not in KEEP:
            if w.endswith("nubhaeko"):
                tags.add("Y5")
            if nxt in AUX_AFTER:
                tags.add("T2")
            elif nxt == "belā":
                tags.add("K1")
            else:
                tags.add("R2")
        if w in NE and nxt in COP:
            tags.add("R3")
        if w in PASSP and w.endswith("eko") and nxt in AUX_AFTER:
            tags.add("X3")
    return tags

def lesson_of(tags):
    """いちばん後ろの課の項目でその文の課を決める。同じ課なら UNITS で後ろに並ぶ項目を、その文の見出しにする。"""
    if not tags:
        return 1, "N1"
    u = max(tags, key=lambda t: (UNIT_LESSON[t], UNIT_ORDER[t]))
    return UNIT_LESSON[u], u

# 判定から漏れた変化形を見つけるための語尾（どれかに当たる語は、上の表のどこかに載っていなければならない）
VERBISH = re.compile(r"(chu|cha|chan|chau|ẽ|inã|dinã|yo|yau|nuhos|nuhuncha|nuhunna|nubhayo|nubhaena|nubhaeko|eko|ieko|ine|"
                     r"ne|dai|dā|pachi|aghi|lā|aũ|na|nu|ū|thẽ)$")
PLAIN = S("ke bhāṣā kohī mānche nau ko kāṭhmāḍaũ khānā kina belā pachi aṅgrejī ṭhāũ arko yo ṭhūlā rāmrā mīṭhā "
          "chu cha chainã chaina hoina hoinã chan thiẽ thiyo thiena hunuhuncha hunuhunna tayār umer chiṭṭai bistārai "
          "kehī nayā̃ sasto mahãgo prasiddha manā bhitra ciso hajur najik ṭāḍhā sahī sajilo ramāilo deśko")
