# -*- coding: utf-8 -*-
"""Deductive grammar layer for the song lessons ("形から聴く").

Rules are read top-down: rule -> decision steps -> the lyric words that obey the rule.
Every example word is an existing lyric form with an existing analysis row in the song
fragments (songs/NN-*.html). Nothing here invents a Tamil form: build_rules.py looks each
word up by its romanisation in that song's analysis tables and stops if it is missing.

Instance syntax (per kind): "SS roman roman ...; SS roman ..." where SS is the song number.
"roman#2" means the second lyric line whose analysis table lists that word.
Words with doubtful spelling in the source (marked as uncertain in the lesson) are left out.
"""

PARTS = [
    ("noun", "第1部　名詞の右端：格と取り立て",
     "名詞の最後の音で、その名詞が文の中で何をしているか（どこで・誰に・何を・何として）が決まる。まず名詞の右端を聞く。"),
    ("link", "第2部　動詞の右端：次へつなぐ形",
     "文の途中の動詞は、右隣に何が来るかで働きが決まる。右隣が動詞ならつなぐ形、名詞なら名詞を説明する形。"),
    ("end", "第3部　動詞の右端：文を終える形",
     "文を終える動詞は、右端に人称・否定・条件・命令などの印を持つ。歌の一行は一文とは限らないので、この形を探してから文を区切る。"),
]

# Each rule: id, part, title, core (one-sentence rule), steps (decision procedure),
# grammar-course lesson(s) in tamil/ (#lN, the 16-lesson order of 2026-12-19): an int, a list (first = main lesson) or None; kinds it groups.
RULES = [
    dict(id="loc", part="noun", title="場所格 -ல -la ／ -இல் -il と、内側の உள் uḷ",
         core="名詞の右端の -la（標準寄り -il）は「〜で・〜に・〜の中で」。場所だけでなく、気持ちや状況の「中」も表す。",
         steps=["左が名詞かを確かめる（分解表で「名詞＋-la」）。",
                "口語は -la（-ula・-tthula）、標準寄りや歌の文語は -il。強調の -ē が付くと -ilē。",
                "「〜の内側に」をはっきり言うときは உள் uḷ を付ける（enakkuḷ 私の中に、vidhaiyinuḷ 種の中に）。",
                "動詞の後ろの -la は場所ではなく否定（→ 否定の述語）。"],
         ch=3, kinds=["loc", "in"]),
    dict(id="dat", part="noun", title="与格 -க்கு -kku",
         core="名詞・代名詞の右端の -kku は「〜に・〜にとって・〜のために」。",
         steps=["-kku／-ku を聞いたら与格。",
                "述語が「要る・分かる・好き・聞こえる」なら、その人は感じる人（経験者）。日本語では「私は」と訳す（enakku … vēṇḍum 私は…が欲しい）。",
                "疑問語＋-kku は「何のために」＝「なぜ」（edhaṟku・edhukku）。"],
         ch=2, kinds=["dat"]),
    dict(id="acc", part="noun", title="目的格 -ஐ -ai（口語 -அ -a）",
         core="名詞の右端の -ai は「〜を」。口語では -a に縮む（unnai → unna、kaṇṇai → kaṇṇa）。",
         steps=["左が名詞・代名詞かを確かめる。",
                "-ai／-a なら目的語。後ろに、その名詞に働きかける動詞が来る。",
                "動詞語幹＋-a は不定形（solla 言うこと）。同じ -a でも、左が名詞か動詞かで分ける。"],
         ch=[3, 7], kinds=["acc"]),
    dict(id="soc", part="noun", title="共格 -ஓடு -ōḍu（口語 -ஓட -ōḍa）",
         core="名詞＋-ōḍu は「〜と一緒に・〜とともに」。",
         steps=["名詞＋-ōḍu／-ōḍa なら同伴・付随。",
                "歌では「決意とともに」「鼓動とともに」のように、気持ちや様子を伴う意味にもなる。",
                "代名詞＋口語の -ōḍa は所有「〜の」にもなる（nammōḍa 私たちの）。右に名詞が来たら所有を疑う。"],
         ch=6, kinds=["soc"]),
    dict(id="add", part="noun", title="名詞＋-உம் -um「〜も」",
         core="名詞・代名詞に付く -um は「〜も・〜でさえ」。疑問語＋-um は「何でも・どこでも・誰にとっても」。",
         steps=["左が名詞か代名詞かを確かめる（動詞なら別の -um。→ 名詞修飾・非過去）。",
                "名詞＋-um なら添加「〜も」。",
                "疑問語＋-um なら全部を指す（edhu 何 → edhuvum 何でも、yār 誰 → yārukkum 誰にとっても、eṅgum 至る所に）。"],
         ch=6, kinds=["add"]),
    dict(id="emph", part="noun", title="強調 -ஏ -ē・焦点 தான் thān・呼びかけの -ē",
         core="-ē と thān は直前の語を際立たせる（「〜こそ・まさに」）。文の骨組みは変えない。",
         steps=["文の途中の語末の -ē は強調。",
                "語りかける相手の名詞＋-ē は「〜よ」という呼びかけ（manasē 心よ、kādhalē 恋よ）。",
                "thān は直前の語に焦点を当てる（adhu thān それこそ）。訳すときは、焦点を外して文の骨組みを先に読む。"],
         ch=[3, 1], kinds=["emph", "voc"]),
    dict(id="q", part="noun", title="疑問 -ஆ -ā と、問いかけの -ஓ -ō",
         core="語・文の右端の -ā は「〜か？」（はい・いいえの問い）。-ō は「〜だろうか」と迷いや余韻を添える。",
         steps=["文末の -ā は問い（puriyudhā 分かる？）。",
                "A-ā B-ā と並べば「Aなのか、Bなのか」（adhuvā idhuvā）。",
                "-ā の右に動詞が続くなら、問いではなく様態や条件を疑う（→ 様態・条件）。"],
         ch=1, kinds=["q"]),
    dict(id="manner", part="noun", title="様態 -ஆய் -āy（口語 -ஆ -ā）",
         core="名詞＋-āy は「〜として・〜のように」。口語では -ā。後ろの動詞の「どのように」を表す。",
         steps=["左が名詞（「美しさ」「影」のような名詞）かを確かめる。",
                "右に動詞が続けば様態（niḻalāy pōnadhu 影となって去った）。",
                "āgu「なる」と組むと「〜になる」（muṭṭāḷā ānēn ばか者になった）。",
                "動詞＋-āy は二人称の述語（asaivāy 君は動くだろう）。左が動詞か名詞かで分ける。"],
         ch=6, kinds=["manner"]),
    dict(id="ena", part="noun", title="என ena「〜と・〜のように」",
         core="ena は「言う」の形から来て、「〜と（言って）」「〜のように」「〜として」を表す。歌や書き言葉に多い。",
         steps=["名詞＋ena なら「〜のように・〜として」（pagalena 昼のように）。",
                "音や様子を表す語＋ena なら「〜と」（sarasaravena さらさらと）。",
                "会話では -nnu（〜って）が引用を受け持つ（文法 第16課）。"],
         ch=13, kinds=["ena"]),
    dict(id="inf", part="link", title="不定形 -அ -a（-க -ga／-க்க -kka）",
         core="動詞語幹＋-a は人称を持たず、後ろの述語へ動作を渡す（「〜すること・〜するために」）。",
         steps=["左が動詞語幹で、人称語尾がないことを確かめる。",
                "右の述語を見る。「慣れる・分からない・要る」なら「〜すること」、目的を述べる文なら「〜するために」。",
                "名詞＋-a は口語の目的格（kaṇṇa 目を）。左の種類で分ける。"],
         ch=5, kinds=["inf"]),
    dict(id="conj", part="link", title="連結形（副動詞）-ந்து -ndhu／-த்து -ttu／-இ -i",
         core="動作を次の動詞へつなぐ形（「〜して」）。文を終えるのは右端の動詞。",
         steps=["動詞が -ndhu／-ttu／-i（口語 -nju・-cci など）で終わる。",
                "右に別の動詞が来れば「〜して、…する」（順序・手段）。",
                "右の動詞が pō・viḍu・koḷ・pār なら補助動詞（→ 補助動詞）。"],
         ch=11, kinds=["conj"]),
    dict(id="adn", part="link", title="名詞修飾（連体形）-ற -ṟa／-ந்த -ndha／-உம் -um＋名詞",
         core="動詞を後ろの名詞にかける形。現在 -ṟa（標準 -kiṟa）、過去 -ndha・-na、非過去 -um。",
         steps=["動詞の右端が -ṟa／-ndha／-um かを聞く。",
                "右隣が名詞なら、その名詞を説明する（varum nāṭkaḷ これから来る日々）。",
                "右隣が名詞でなく文が終わるなら述語（→ 非過去・人称語尾）。"],
         ch=13, kinds=["adn"]),
    dict(id="aux", part="link", title="補助動詞 pō・viḍu・koḷ・pār・vai",
         core="連結形の後ろの pō（行く）・viḍu（放す）・koḷ（持つ）・pār（見る）は本来の意味が薄れ、結果・完了・自分のため・試みを足す。不定形＋vai（置く）は「〜させる」。",
         steps=["連結形＋上の動詞かを確かめる。口語では縮む（āgi viṭṭōm → āyiṭṭōm、-kkiṭṭēn、-kkō）。",
                "意味の中心は左の動詞。",
                "pō＝変化して戻らない結果（maṟandhu pōccu 忘れてしまった）、viḍu＝完了、koḷ＝自分の側に保つ、pār＝〜してみる、vai＝〜させる。"],
         ch=12, kinds=["aux"]),
    dict(id="post", part="link", title="後置詞 போல pōla・போது pōdhu・கிட்ட kiṭṭa ほか",
         core="名詞や名詞修飾形の後ろに独立した語として置き、関係を足す。",
         steps=["名詞＋pōla なら「〜のように」。",
                "名詞修飾形＋pōdhu なら「〜するとき」（pākkum pōdhu 見るとき）。",
                "人＋kiṭṭa は「〜のところに・〜に」、varaikkum は「〜まで」、uḍan は「〜と一緒に」。"],
         ch=3, kinds=["post"]),
    dict(id="fin", part="end", title="人称語尾と時制（文を終える動詞）",
         core="文を終える動詞は、右端の人称語尾で主語が分かる。-ēn 私、-ōm 私たち、-āy 君、-ā(ḷ) 彼女、-udhu・-adhu それ。その手前に時制の印がある。",
         steps=["右端の人称語尾を聞く。主語が省かれていても誰の動作か分かる。",
                "その手前で時を決める。現在 -kiṟ-（口語 -ṟ-・-kku-）、過去 -nd-・-n-・-cc-、未来 -pp-・-v-。",
                "口語の三人称女性の過去は -ā で終わる（siriccā 彼女が笑った）。条件の -ccā と同じ音なので、右に結果の文が続くかで分ける。"],
         ch=[6, 11], kinds=["fin"]),
    dict(id="nonpast", part="end", title="非過去 -உம் -um（文を終える）",
         core="動詞＋-um で文が終わると、習慣・一般的な事実・これから起こること（「〜する（ものだ）・〜するだろう」）。人称語尾は付かない。",
         steps=["左が動詞語幹かを確かめる。",
                "右隣が名詞なら名詞修飾。文末・句末なら非過去の述語（kālam ōḍum 時は流れる）。",
                "名詞＋-um は「〜も」（→ 名詞＋-um）。"],
         ch=10, kinds=["nonpast"]),
    dict(id="neg", part="end", title="否定の述語 -ல -la・இல்ல illa・-ஆது -ādhu",
         core="口語の動詞の否定は不定形＋-la（標準 -villai）で、人称にも時制にもよらない（puriyala 分からない）。名詞の否定は illa（ない・〜ではない）。",
         steps=["動詞の後ろの -la は否定。名詞の後ろなら場所格。",
                "名詞や文の後ろの illa／illai は「ない・〜ではない」。",
                "動詞＋-ādhu は「〜しない（だろう）」（kēṭkādhu 聞かない）。"],
         ch=[6, 2], kinds=["neg"]),
    dict(id="negjoin", part="end", title="否定の続け方 -ஆமல் -āmal・-ஆத -ādha・-ஆதே -ādhē",
         core="動詞語幹＋ā で否定になり、その右の形で続け方が決まる。-mal は「〜せずに」、-dha は「〜しない（名詞）」、-dhē は「〜しないで」。",
         steps=["語幹の直後の ā を聞く（sāgāmal、theriyādha、pōgādhē）。",
                "右端を見る。-mal なら次の動詞へ、-dha なら次の名詞へ、-dhē なら相手への禁止。",
                "口語では -āmal が -āma に縮む（aḍangāma、sollāma）。"],
         ch=[11, 9, 13], kinds=["negamal", "negadha", "negadhe"]),
    dict(id="cond", part="end", title="条件 -ஆல் -āl（口語 -ஆ -ā）と譲歩 -ஆலும் -ālum",
         core="過去の語幹＋-āl は「〜したら・〜なら」。口語では -l が落ちて -ā（-ccā・-ṭṭā・-nnā）。-um が付くと「〜しても」。",
         steps=["過去の語幹（-nd-・-cc-・-ṭṭ-）＋-āl／-ā かを聞く。",
                "右に結果の文が続けば条件（kāttaḍiccā ilai āḍum 風が吹けば葉が揺れる）。-ē が付くと「〜しただけで」（siriccālē）。",
                "-ālum、または連結形＋-um は譲歩「〜しても」（pārttālum 見ても、koḍutthum 与えても）。"],
         ch=14, kinds=["cond", "conc"]),
    dict(id="imp", part="end", title="命令と、必要・可能・願望 vēṇḍum・-ṇum・-lām・-ṭṭum",
         core="動詞の語幹そのままが親しい命令（vā 来い、pō 行け、eḍu 取れ）。不定形＋vēṇḍum（口語 -ṇum）は必要・希望、-lām は可能・許可、-ṭṭum は願望。",
         steps=["語幹だけで終わり人称語尾がなければ親しい命令。-kkō・-kkaḍā は koḷ を含む命令（自分のために〜しておけ）。",
                "右端が -ṇum／vēṇḍum なら「〜しなければ・〜したい」、-lām なら「〜してもいい・〜できる」、-ṭṭum なら「〜しますように・〜させよ」。",
                "丁寧な依頼は -unga（文法 第12課）。歌の命令をそのまま初対面で使わない。"],
         ch=[9, 5], kinds=["imp", "modal"]),
]

# label: shown on choices and chips; cue: the decisive evidence shown after an answer.
KINDS = {
    "loc": ("場所格 -la／-il", "左が名詞 → 場所格「〜で・〜の中で」"),
    "in": ("内側 uḷ「〜の中に」", "名詞（与格・-in-）＋uḷ → 「〜の中に」"),
    "dat": ("与格 -kku", "右端 -kku → 与格。述語が感覚・必要なら、その人が経験者"),
    "acc": ("目的格 -ai／-a", "左が名詞・代名詞 → 目的格「〜を」"),
    "soc": ("共格 -ōḍu", "名詞＋-ōḍu → 「〜とともに」"),
    "add": ("名詞＋-um「〜も」", "左が名詞・代名詞 → 添加「〜も」（疑問語なら「何でも」）"),
    "emph": ("強調 -ē／thān", "-ē・thān → 直前の語を強調（骨組みは変えない）"),
    "voc": ("呼びかけ -ē", "語りかける相手の名詞＋-ē → 呼びかけ「〜よ」"),
    "q": ("疑問 -ā／-ō", "文末・並列の -ā → 問い。-ō → 「〜だろうか」"),
    "manner": ("様態 -āy／-ā", "名詞＋-āy／-ā の右に動詞 → 様態「〜として・〜のように」"),
    "ena": ("ena「〜と・〜のように」", "語末の -ena → 「〜と・〜のように」"),
    "inf": ("不定形 -a", "動詞語幹＋-a、右に述語 → 不定形「〜すること・〜するために」"),
    "conj": ("連結形「〜して」", "-ndhu／-ttu／-i の右に動詞 → 連結形「〜して」"),
    "adn": ("名詞修飾", "動詞の右隣が名詞 → 名詞修飾"),
    "aux": ("補助動詞", "連結形（不定形）＋pō／viḍu／koḷ／pār／vai → 補助動詞"),
    "post": ("後置詞", "名詞（名詞修飾形）の後ろの独立した語 → 後置詞"),
    "fin": ("人称語尾のある述語", "右端に人称語尾 → 文を終える述語。手前の印で時制"),
    "nonpast": ("非過去 -um（文末）", "動詞＋-um で文が終わる → 非過去「〜する・〜するだろう」"),
    "neg": ("否定の述語", "動詞＋-la／-ādhu、名詞＋illa → 否定"),
    "negamal": ("否定連結 -āmal「〜せずに」", "否定の ā＋-mal、右に動詞 → 「〜せずに」"),
    "negadha": ("否定連体 -ādha", "否定の ā＋-dha、右に名詞 → 「〜しない（名詞）」"),
    "negadhe": ("否定命令 -ādhē", "相手への否定の ā＋-dhē → 「〜しないで」"),
    "cond": ("条件 -āl／-ā", "過去語幹＋-āl／-ā、右に結果 → 条件「〜したら」"),
    "conc": ("譲歩 -ālum「〜しても」", "条件＋-um（連結形＋-um）→ 譲歩「〜しても」"),
    "imp": ("命令", "語幹だけ・-kkō で終わる → 命令"),
    "modal": ("必要・可能・願望", "右端 -ṇum／vēṇḍum・-lām・-ṭṭum → 必要・可能・願望"),
}

INSTANCES = {
    "loc": "01 pōkkula ulagilē vaḻiyilē manadhilē; 02 pakkathula vekkathula sokkalula sikkalula moththathula; "
           "03 kādhalla kādhula; 05 nenjil; 06 thavippil; 07 valiyil kaṇṇīril; 08 kaiyila pakkatthilē; "
           "09 arugil dhisaiyil isaiyil puḻudhiyil",
    "in": "03 nenjukkulla; 06 enakkuḷ; 09 vidhaiyinuḷ sollinuḷ maḻalaikkuḷ kallinuḷ aṇuvinuḷ enakkuḷḷē; 10 karuvukkuḷ",
    "dat": "01 manasukku edhaṟku; 02 enakku; 03 enakku; 05 enakku; 07 edhukku; 08 enakku uṇmaikku",
    "acc": "02 unnai nenja unnā; 03 unna pūva; 05 kaṇṇa kanava enna; 06 unnaip usira enna nenjai unai enaith; "
           "07 avaḷai; 08 aṟatthai vāḻkkaiya unna siṟaiya; 09 aruḷai adhai viḻigaḷai viralgaḷai unnai",
    "soc": "04 nētthōḍa; 07 unnōḍu kaṇṇōḍu; 08 muḍivōḍu; 10 thuḍippōḍu",
    "add": "01 nāḷum muḷḷum edhaiyum edhuvum; 02 nānum nānum#2; 06 nānum; 07 noḍiyum aḻagum pēccum; "
           "08 mūccaiyum yārukkum; 10 eṅgum",
    "emph": "01 karaiyē; 02 thān; 05 aḻagātthān ūrē thān; 06 pārttē; 07 thān; 08 thān thān#2",
    "voc": "06 kādhalē; 07 manasē kanavē",
    "q": "02 ivaḷā adhuvā idhuvā nijamā kanavā; 05 puriyudhā valikkudhā; 07 thavikkidhō vadhaikkidhō; "
         "08 uṇḍā; 09 thirumbāyō",
    "manner": "01 aḻagāy adhuvāy niḻalāy nijamāy; 02 aḻagā varamāy kuraṅgāy; 05 muṭṭāḷā oppāriyā; "
              "06 panjāy; 07 maḻaiyā niḻalā nilavā kaṇṇīrāy; 09 poruḷāy silaiyāy agilamāy isaiyāy",
    "ena": "01 pagalena namakkena; 09 siṟagena; 10 sarasaravena",
    "inf": "01 pōga vāḻa; 02 solla pēsa sēra vāzha kenja; 03 nerungiḍa; 04 nimira; "
           "06 kodhikka pārkka thākka vella solla; 07 maṟakka kaḍakka piḍikka; 08 nimira pōḍa; "
           "09 kāṇa virindhiḍa kaḻikka; 10 olikka",
    "conj": "01 vāḻndhu; 02 maraththu koṟañju muḍiñju sidhañjē tholainjē viṭṭu pāththu; "
            "03 solli konji minji mātti tuḷḷi sutti; 04 vandhu kuninji eṟangi; "
            "05 pārttu kaṇḍu kādhalicci sērndhu; 07 maṟandhu vāṭṭi vaḻinjē viṭṭu vandhu; "
            "08 thuṇinju mīṭṭu kēṭṭu ēndhi pōrāḍi; 09 kaṇḍu",
    "adn": "01 pōṟa varum māṟum pūkkum tāṅgum; 02 irundhiḍum; 03 irukkuṟa eṟanguṟa pākkum; 04 irundha koḷutthum; "
           "05 kaṇḍa; 06 sirikkum aṇindha; 07 irundha padhinja koṭṭuṟa; "
           "08 keḍaikkuṟa aḍaikkiṟa naḍakkum; 10 pūkkum",
    "aux": "01 paḻagikkō pāru#2 puḍiccikka nenaccukka; 02 pōccē pōnēn#2 vaikkiṟa; "
           "04 āyiṭṭōm māṭṭikkiṭṭōm pōccē; 05 vaccikkiṭṭēn",
    "post": "02 uḍan; 03 kiṭṭa pōdhu pōla; 06 uḍan; 07 maḻai_pōla; 08 varaikkum; 10 muṭṭum_pōdhu",
    "fin": "01 irukkudhu nīḷudhu irukku pōnadhu ānadhu; 02 siriccā; 03 maṇakkudhu naḍappēn viḻundhadhu; "
           "05 ānēn kēkkudhē; 06 erigiṟēn pōgiṟēn sāgiṟēn kuḍikkudhē thuḍikkudhē muḍikkudhē ēngudhē kūḍudhē; "
           "07 naḍandhēn ānāyē; 09 thiṟandhēn paṟandhēn asaivāy",
    "nonpast": "01 viḍindiḍum varum#2 pōgum tōnṟiḍum nīṅgiḍum ōḍum āṟum; 02 ēngum nāḍum eriyum; "
               "03 āḍum viḷaiyāḍum; 10 thoḍangum",
    "neg": "02 theriyala; 04 muḍiyala; 05 illa; 07 kēṭkādhu; 08 illa",
    "negamal": "02 imaikkāmal adhaṭṭāmal alaṭṭāmal; 06 sāgāmal aḍangāma; 07 kēṭkāmalē sollāma; 08 sērāma ōṭṭāma",
    "negadha": "07 theriyādha muḍiyādha vāṅgādha",
    "negadhe": "07 pōgādhē",
    "cond": "02 pōnāl; 03 kāttaḍiccā kādhaliccā; 05 siriccālē pēsunnālē sonnā; 08 nāmirundhā kēṭṭā",
    "conc": "06 pārttālum; 07 koḍutthum",
    "imp": "04 vā ottukkō kaṭṭikkō pettukkō; 07 pō; 08 eḍu eḻu muḻangiḍu kēṭṭukkaḍā oḍaccukkaḍā; 10 kēḷāy",
    "modal": "02 vēṇḍum; 08 vāṅgaṇum paṟakkalām oḷiraṭṭum",
}

# Listening drill: each family asks about words that sound alike or sit in the same slot.
# match: optional regex on the romanised word (so the family really is "same ending").
FAMILIES = [
    ("um", "-um で終わる語：「〜も」／名詞修飾／文末の非過去", ["add", "adn", "nonpast"], r"um$"),
    ("la", "-la で終わる語：場所か、否定か", ["loc", "neg"], r"la$"),
    ("a", "-a で終わる語：「〜を」か、「〜すること」か", ["acc", "inf"], r"a$"),
    ("aa", "-ā・-āy で終わる語：問い／様態／条件／述語", ["q", "manner", "cond", "fin"], r"ā(y|l)?$"),
    ("neg", "否定のかたち：述語／〜せずに／〜しない名詞／〜しないで", ["neg", "negamal", "negadha", "negadhe"], None),
    ("link", "動詞のつなぎ方：不定形／連結形／名詞修飾／補助動詞", ["inf", "conj", "adn", "aux"], None),
    ("case", "名詞の右端：場所／与格／目的格／共格", ["loc", "dat", "acc", "soc"], None),
]

SONGS = [
    ("01", "01-vaazhndhu-paaru", "வாழ்ந்து பாரு"),
    ("02", "02-marandhu-poche", "மறந்து போச்சே"),
    ("03", "03-innum-ethana-kaalam", "இன்னும் எத்தனை காலம்"),
    ("04", "04-eppadi-iruntha-naanga", "எப்புடி இருந்த நாங்க"),
    ("05", "05-morattu-muttal", "மொரட்டு முட்டாள்"),
    ("06", "06-aiyo-kadhaley", "ஐயோ காதலே"),
    ("07", "07-edhukku-dhan-indha-kaadhal", "எதுக்கு தான் இந்த காதல்"),
    ("08", "08-power", "பவர்"),
    ("09", "09-varalaama", "வரலாமா"),
    ("10", "10-sarvam-thaalamayam", "சர்வம் தாளமயம்"),
]
