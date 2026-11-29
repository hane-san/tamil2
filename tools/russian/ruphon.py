"""ロシア語の第2列（学術翻字）と第3列（暫定カナ規格 v0）を、強勢記号付きの綴りから決定論的に作る。

カナの規格は docs/languages/kana-ru.md（語学規格書04 v1.0）。本ファイルはその実装で、食い違えば規格書が正。
同じ綴り（強勢記号を含む）なら必ず同じローマ字・同じカナになる。規則で書けない語は OVERRIDE に登録する（例外登録制、規格書 §5-9）。
make_items.py --check が規格書 §8 の検証セットと照合する。
"""
import re, unicodedata

ACUTE = "́"
VOWELS = set("аяэеиыоёую")
IOTATED = set("яеёю")
CONS = set("бвгджзйклмнпрстфхцчшщ")

ROMAN = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "ë", "ж": "ž", "з": "z", "и": "i",
         "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
         "у": "u", "ф": "f", "х": "x", "ц": "c", "ч": "č", "ш": "š", "щ": "šč", "ъ": "ʺ", "ы": "y", "ь": "ʹ",
         "э": "è", "ю": "ju", "я": "ja"}

# 単音節で強勢を持たない機能語（S2）。
UNSTRESSED = {"в", "во", "на", "не", "ни", "и", "а", "но", "с", "со", "к", "ко", "о", "об", "обо", "у", "за",
              "из", "по", "от", "до", "без", "для", "же", "ли", "бы", "при", "про", "под", "над"}

# 規則で写せない発音（例外登録制）。キーは強勢記号付きの小文字。
OVERRIDE = {
    "что": "シトー", "что́бы": "シトーブィ", "коне́чно": "カニェーシナ", "ску́чно": "スクーシナ",
    "здра́вствуйте": "ズドラーストヴイチェ", "здра́вствуй": "ズドラーストヴイ", "пожа́луйста": "パジャールスタ",
    "сего́дня": "シヴォードニャ", "в": "ヴ", "с": "ス", "к": "ク", "сейча́с": "シチャース", "со́лнце": "ソーンツェ", "что-то": "シトータ",
}
# -ого／-его の г を в と読まない語。
NOT_GV = {"мно́го", "немно́го", "до́рого", "стро́го"}

# 子音のカナの段：硬（a y u e o）、軟（a i u e o）、単独の硬・軟。
ROWS = {
    "б": ("バ ブィ ブ ベ ボ", "ビャ ビ ビュ ビェ ビョ", "ブ", "ビ"),
    "в": ("ヴァ ヴィ ヴ ヴェ ヴォ", "ヴャ ヴィ ヴュ ヴィェ ヴョ", "ヴ", "ヴィ"),
    "г": ("ガ グィ グ ゲ ゴ", "ギャ ギ ギュ ギェ ギョ", "グ", "ギ"),
    "д": ("ダ ドゥィ ドゥ デ ド", "ジャ ジ ジュ ジェ ジョ", "ド", "ジ"),
    "ж": ("ジャ ジ ジュ ジェ ジョ", None, "ジュ", None),
    "з": ("ザ ズィ ズ ゼ ゾ", "ジャ ジ ジュ ジェ ジョ", "ズ", "ジ"),
    "к": ("カ クィ ク ケ コ", "キャ キ キュ キェ キョ", "ク", "キ"),
    "л": ("ラ ルィ ル レ ロ", "リャ リ リュ リェ リョ", "ル", "リ"),
    "м": ("マ ムィ ム メ モ", "ミャ ミ ミュ ミェ ミョ", "ム", "ミ"),
    "н": ("ナ ヌィ ヌ ネ ノ", "ニャ ニ ニュ ニェ ニョ", "ン", "ニ"),
    "п": ("パ プィ プ ペ ポ", "ピャ ピ ピュ ピェ ピョ", "プ", "ピ"),
    "р": ("ラ ルィ ル レ ロ", "リャ リ リュ リェ リョ", "ル", "リ"),
    "с": ("サ スィ ス セ ソ", "シャ シ シュ シェ ショ", "ス", "シ"),
    "т": ("タ トゥィ トゥ テ ト", "チャ チ チュ チェ チョ", "ト", "チ"),
    "ф": ("ファ フィ フ フェ フォ", "フャ フィ フュ フィェ フョ", "フ", "フィ"),
    "х": ("ハ フィ フ ヘ ホ", "ヒャ ヒ ヒュ ヒェ ヒョ", "フ", "ヒ"),
    "ц": ("ツァ ツィ ツ ツェ ツォ", None, "ツ", None),
    "ч": (None, "チャ チ チュ チェ チョ", None, "チ"),
    "ш": ("シャ シ シュ シェ ショ", None, "シ", None),
    "щ": (None, "シャ シ シュ シェ ショ", None, "シ"),
}
HARD_ONLY = set("жшц")
SOFT_ONLY = set("чщ")
VOICED = {"б": "п", "в": "ф", "г": "к", "д": "т", "ж": "ш", "з": "с"}
DEVOICE_TRIGGER = set("пфктшсхцчщ")
VOICE_TRIGGER = set("бгджз")
VOICELESS = {v: k for k, v in VOICED.items()}
IDX_HARD = {"a": 0, "y": 1, "i": 1, "u": 2, "e": 3, "o": 4}
IDX_SOFT = {"a": 0, "i": 1, "y": 1, "u": 2, "e": 3, "o": 4}
LONE = {"a": "ア", "i": "イ", "y": "ィ", "u": "ウ", "e": "エ", "o": "オ"}
IOT = {"a": "ヤ", "i": "イ", "u": "ユ", "e": "イェ", "o": "ヨ"}


def roman(word):
    out = []
    for ch in word:
        if ch == ACUTE:
            if out and out[-1] in ("è", "È"):
                continue  # э の強勢はローマ字に書かない（è́ は小さい字で ě と見分けにくい。強勢は第1列とカナの「ー」が持つ）
            out.append(ch); continue
        low = ch.lower()
        if low not in ROMAN:
            out.append(ch); continue
        r = ROMAN[low]
        out.append(r[0].upper() + r[1:] if ch != low else r)
    return unicodedata.normalize("NFC", "".join(out))  # á などは合成済みの文字に（è́ は結合のまま）


def vowel_count(word):
    return sum(1 for ch in word.lower() if ch in VOWELS)


def stress_problem(word):
    """強勢の約束（S1・S2）に反していれば理由を返す。"""
    w = word.lower().replace("-", "")
    n = vowel_count(w)
    acutes = w.count(ACUTE)
    yo = w.count("ё")
    if any(w[i] == ACUTE and (i == 0 or w[i - 1] not in VOWELS) for i in range(len(w))):
        return "強勢記号が母音の後にない"
    if n == 1 and acutes:
        return "単音節語に強勢記号（S1）"
    if not acutes and not yo and w in UNSTRESSED:
        return None  # 強勢のない機能語（обо など）
    if n > 1 and acutes + yo != 1:
        return f"多音節語の強勢がちょうど1つでない（記号{acutes}・ё{yo}）"
    return None


def _letters(word):
    """[(文字, 強勢)]。強勢は強勢記号・ё・単音節の内容語から決める。"""
    w = word.lower().replace("-", "")
    out = []
    for ch in w:
        if ch == ACUTE:
            if out:
                out[-1] = (out[-1][0], True)
            continue
        out.append((ch, ch == "ё"))
    if vowel_count(w) == 1 and w.replace(ACUTE, "") not in UNSTRESSED:
        out = [(c, True) if c in VOWELS else (c, s) for c, s in out]
    return out


def kana(word):
    key = word.lower()
    if key in OVERRIDE:
        return OVERRIDE[key]
    letters = _letters(word)
    for j in range(len(letters) - 1):
        if letters[j][0] in "сз" and letters[j + 1][0] == "ч":
            letters[j:j + 2] = [("щ", letters[j + 1][1])]  # сч・зч は щ と読む
            break
    for j in range(len(letters) - 1):
        if letters[j][0] in "тд" and letters[j + 1][0] == "ц":
            del letters[j]  # тц・дц は ц と読む
            break
    plain = "".join(c for c, _ in letters)
    tail = ""
    for end in ("ться", "тся"):
        if plain.endswith(end) and len(plain) > len(end):
            letters = letters[:-len(end)]; tail = "ツァ"; break
    plain = "".join(c for c, _ in letters)
    if re.search(r"[ое]го$", plain) and key not in NOT_GV:
        i = len(letters) - 2
        letters[i] = ("в", letters[i][1])
    # 有声・無声の同化（右から左へ）と語末の無声化。
    cs = [c for c, _ in letters]
    nxt = None  # 右隣の阻害音（ь・ъ は飛ばす）
    for i in range(len(cs) - 1, -1, -1):
        c = cs[i]
        if c in "ьъ":
            continue
        if c in VOWELS or c in "йлмнр":
            nxt = "V" if c in VOWELS else "S"
            continue
        if nxt is None and not tail and c in VOICED:
            cs[i] = VOICED[c]
        elif nxt in DEVOICE_TRIGGER and c in VOICED:
            cs[i] = VOICED[c]
        elif nxt in VOICE_TRIGGER and c in VOICELESS:
            cs[i] = VOICELESS[c]
        nxt = cs[i]
    letters = [(cs[i], letters[i][1]) for i in range(len(letters))]
    out = []
    n = len(letters)
    i = 0
    while i < n:
        c, st = letters[i]
        nx = letters[i + 1][0] if i + 1 < n else ""
        if c in "ьъ":
            i += 1; continue
        if c in VOWELS:
            prev = letters[i - 1][0] if i else ""
            q = _quality(c, st, prev, i == n - 1)
            if c in IOTATED or (c == "и" and prev == "ь"):
                out.append(IOT[q] if (c in IOTATED or q == "i") else LONE[q])
            else:
                out.append(LONE[q])
            if st:
                out.append("ー")
            i += 1; continue
        if c == "й":
            out.append("イ"); i += 1; continue
        if c == nx and c != "н":
            i += 1; continue  # 重子音は一つに（нн だけはンを残す）
        hard, soft, ah, asoft = ROWS[c]
        soft_ctx = c in SOFT_ONLY or (c not in HARD_ONLY and nx != "" and nx in "яеиёюь")
        if nx in VOWELS:
            st2 = letters[i + 1][1]
            q = _quality(nx, st2, c, i + 1 == n - 1)
            row = (soft if soft_ctx else hard).split()
            out.append(row[(IDX_SOFT if soft_ctx else IDX_HARD)[q]])
            if st2:
                out.append("ー")
            i += 2; continue
        lone = asoft if soft_ctx else ah
        if c == "н" and not soft_ctx and not (i and letters[i - 1][0] in VOWELS):
            lone = "ヌ"  # 語頭・子音の後の н は「ン」にしない
        out.append(lone)
        i += 1
    return "".join(out) + tail


def _quality(v, stressed, prev, final):
    if v == "а":
        return "i" if (not stressed and prev in SOFT_ONLY) else "a"
    if v == "о":
        return "o" if stressed else "a"
    if v == "у":
        return "u"
    if v == "ы":
        return "y"
    if v == "и":
        return "y" if prev in HARD_ONLY else "i"
    if v == "э":
        return "e"
    if v == "е":
        if stressed:
            return "e"
        return "y" if prev in HARD_ONLY else "i"
    if v == "ё":
        return "o"
    if v == "я":
        if stressed or final:
            return "a"
        return "i"
    if v == "ю":
        return "u"
    raise ValueError(v)


PUNCT_KANA = {".": "。", "?": "？", "!": "！", ",": "、"}
WORD = re.compile("[Ѐ-ӿ][Ѐ-ӿ́-]*")


def sentence_roman(text):
    return WORD.sub(lambda m: roman(m.group(0)), text)


def sentence_kana(text):
    out = WORD.sub(lambda m: kana(m.group(0)), text)
    for a, b in PUNCT_KANA.items():
        out = out.replace(a, b)
    return out
