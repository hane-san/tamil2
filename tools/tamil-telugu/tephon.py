"""テルグ語の第2列（ローマ字）と第3列（カナ）を、テルグ文字から決定論的に作る。

規格は docs/languages/kana-te.md（暫定 v0.1。ネイティブ確認待ち）。
  roman(テルグ文字) -> ISO 15919 の翻字。ただし鼻音記号 ం は次の子音と同じ位置の鼻音で書く
                       （ఇంటికి iṇṭiki、మంచం mañcaṁ）。語末と y r l v ś ṣ s h の前は ṁ。
  kana(ローマ字)    -> カタカナ。想起の補助で、文字とローマ字が本体。
テルグ語の現代口語は綴りがほぼ発音どおりなので、カナも綴りから一意に決まる（例外登録なし）。
"""
import re
import unicodedata

VIRAMA = "్"
ANUSVARA = "ం"
VISARGA = "ః"
ZW = "‌‍"  # ゼロ幅非接合子・接合子（英語由来の語の後ろで格語尾を離して書くときに使う）。読みには関わらない

VOWEL = {
    "అ": "a", "ఆ": "ā", "ఇ": "i", "ఈ": "ī", "ఉ": "u", "ఊ": "ū", "ఋ": "r̥",
    "ఎ": "e", "ఏ": "ē", "ఐ": "ai", "ఒ": "o", "ఓ": "ō", "ఔ": "au",
}
SIGN = {
    "ా": "ā", "ి": "i", "ీ": "ī", "ు": "u", "ూ": "ū", "ృ": "r̥",
    "ె": "e", "ే": "ē", "ై": "ai", "ొ": "o", "ో": "ō", "ౌ": "au",
}
CONS = {
    "క": "k", "ఖ": "kh", "గ": "g", "ఘ": "gh", "ఙ": "ṅ",
    "చ": "c", "ఛ": "ch", "జ": "j", "ఝ": "jh", "ఞ": "ñ",
    "ట": "ṭ", "ఠ": "ṭh", "డ": "ḍ", "ఢ": "ḍh", "ణ": "ṇ",
    "త": "t", "థ": "th", "ద": "d", "ధ": "dh", "న": "n",
    "ప": "p", "ఫ": "ph", "బ": "b", "భ": "bh", "మ": "m",
    "య": "y", "ర": "r", "ఱ": "ṟ", "ల": "l", "ళ": "ḷ", "వ": "v",
    "శ": "ś", "ష": "ṣ", "స": "s", "హ": "h",
}
# 鼻音記号 ం の後ろの子音 → 同じ位置の鼻音
HOMORGANIC = {}
for n, group in (("ṅ", "క ఖ గ ఘ"), ("ñ", "చ ఛ జ ఝ"), ("ṇ", "ట ఠ డ ఢ"), ("n", "త థ ద ధ"), ("m", "ప ఫ బ భ")):
    for c in group.split():
        HOMORGANIC[c] = n


def roman(text):
    """テルグ文字の文 → ISO 15919 のローマ字。テルグ文字以外（空白・句読点）はそのまま。"""
    text = unicodedata.normalize("NFC", text)
    out = []
    chars = [ch for ch in text if ch not in ZW]
    i = 0
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in CONS:
            out.append(CONS[ch])
            if nxt == VIRAMA:
                i += 2
                continue
            if nxt in SIGN:
                out.append(SIGN[nxt])
                i += 2
                continue
            out.append("a")
        elif ch in VOWEL:
            out.append(VOWEL[ch])
        elif ch == ANUSVARA:
            out.append(HOMORGANIC.get(nxt, "ṁ"))
        elif ch == VISARGA:
            out.append("ḥ")
        elif ch in SIGN or ch == VIRAMA:
            raise ValueError(f"母音記号・ヴィラーマが子音の後ろにありません: {text}")
        elif "ఀ" <= ch <= "౿":
            raise ValueError(f"翻字の表にないテルグ文字 {ch!r} (U+{ord(ch):04X}): {text}")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


# ---- カナ ----
V_ORDER = {"a": 0, "i": 1, "u": 2, "e": 3, "o": 4}
LONG = {"ā": "a", "ī": "i", "ū": "u", "ē": "e", "ō": "o"}
ROWS = {
    "":  "ア イ ウ エ オ",
    "k": "カ キ ク ケ コ", "g": "ガ ギ グ ゲ ゴ",
    "c": "チャ チ チュ チェ チョ", "j": "ジャ ジ ジュ ジェ ジョ",
    "t": "タ ティ トゥ テ ト", "d": "ダ ディ ドゥ デ ド",
    "n": "ナ ニ ヌ ネ ノ", "ñ": "ニャ ニ ニュ ニェ ニョ",
    "p": "パ ピ プ ペ ポ", "f": "ファ フィ フ フェ フォ", "b": "バ ビ ブ ベ ボ", "m": "マ ミ ム メ モ",
    "y": "ヤ イ ユ イェ ヨ", "r": "ラ リ ル レ ロ", "l": "ラ リ ル レ ロ", "v": "ヴァ ヴィ ヴ ヴェ ヴォ",
    "ś": "シャ シ シュ シェ ショ", "s": "サ シ ス セ ソ", "h": "ハ ヒ フ ヘ ホ",  # s のイ段はタミル語の規格と同じくシ
}
ROWS = {k: v.split() for k, v in ROWS.items()}
# 音素 → カナの段。有気音は無気音と同じ段（カナでは区別しない）、反り舌音は歯音と同じ段、ph はファ行。
ROW_OF = {
    "k": "k", "kh": "k", "g": "g", "gh": "g", "c": "c", "ch": "c", "j": "j", "jh": "j",
    "ṭ": "t", "ṭh": "t", "t": "t", "th": "t", "ḍ": "d", "ḍh": "d", "d": "d", "dh": "d",
    "ṇ": "n", "n": "n", "ñ": "ñ", "ṅ": "n", "p": "p", "ph": "f", "b": "b", "bh": "b", "m": "m",
    "y": "y", "r": "r", "ṟ": "r", "l": "l", "ḷ": "l", "v": "v", "ś": "ś", "ṣ": "ś", "s": "s", "h": "h",
}
# 母音が後ろに来ない子音（子音の連続・語末）
CODA = {
    "k": "ク", "g": "グ", "c": "チ", "j": "ジ", "t": "ト", "d": "ド", "p": "プ", "f": "フ", "b": "ブ",
    "m": "ム", "n": "ン", "ñ": "ン", "y": "イ", "r": "ル", "l": "ル", "v": "ヴ", "ś": "シュ", "s": "ス", "h": "フ",
}
NASAL = {"ṅ", "ñ", "ṇ", "n", "m", "ṁ"}
UNITS = sorted(list(ROW_OF) + ["ṁ", "ḥ", "r̥", "ai", "au", "a", "i", "u", "e", "o"] + list(LONG), key=len, reverse=True)
SMALL = {"ア": "ァ", "イ": "ィ", "ウ": "ゥ", "エ": "ェ", "オ": "ォ"}


def units(word):
    out, i = [], 0
    while i < len(word):
        for u in UNITS:
            if word.startswith(u, i):
                out.append(u)
                i += len(u)
                break
        else:
            raise ValueError(f"カナにできない字 {word[i]!r}: {word}")
    return out


def is_vowel(u):
    return u in V_ORDER or u in LONG or u in ("ai", "au", "r̥")


def vowel_kana(row, v):
    """子音の段 row（"" は母音だけ）に母音 v を付けたカナ。"""
    if v == "ai":
        return ROWS[row][0] + "イ"
    if v == "au":
        return ROWS[row][0] + "ウ"
    if v == "r̥":
        return (CODA.get(row, "") if row else "") + "リ"
    long = v in LONG
    base = LONG.get(v, v)
    return ROWS[row][V_ORDER[base]] + ("ー" if long else "")


def kana_word(word):
    us = units(word)
    out = []
    i = 0
    while i < len(us):
        u = us[i]
        nxt = us[i + 1] if i + 1 < len(us) else None
        if is_vowel(u):
            out.append(vowel_kana("", u))
            i += 1
            continue
        if u in ("ṁ", "ḥ"):
            # 鼻音記号は語末・y r l v ś ṣ s h の前ではム／ン、ヴィサルガはハ（現代口語ではまれ）
            out.append(("ム" if nxt is None else "ン") if u == "ṁ" else "ハ")
            i += 1
            continue
        row = ROW_OF[u]
        if nxt is not None and is_vowel(nxt):
            out.append(vowel_kana(row, nxt))
            i += 2
            continue
        if nxt is None:
            out.append(CODA[row] if u not in ("ṭ", "ṭh", "t", "th") else "ト")
            i += 1
            continue
        # 子音の連続
        if u in NASAL:
            out.append("ン")  # 鼻音＋子音（ఇంటి インティ、అమ్మ アンマ、నాన్న ナーンナ）
        elif u == "y" and nxt == "y":
            out.append("イ")  # yy：アイヤ（అయ్యా）
        elif ROW_OF.get(nxt) == row and u.rstrip("h") == nxt.rstrip("h"):
            out.append("ッ")  # 同じ子音の重なり（ట్ట ッタ、ళ్ళ ッル、చ్చ ッチャ）
        elif nxt == "y" and row != "y":
            out.append(vowel_kana(row, "i"))  # 子音＋y：イ段＋ヤ行（విద్యార్థి ヴィディヤールティ）
        else:
            out.append(CODA[row])  # そのほか（స్కూల్ スクール、వెళ్తాను ヴェルターヌ、ఇంట్లో イントロー）
        i += 1
    return "".join(out)


PUNCT = {".": "。", "?": "？", "!": "！", ",": "、"}


def kana(rom):
    """ローマ字の文 → カナの文。語は空白で区切ったまま、句読点は和文の句読点にする。"""
    words = []
    for w in rom.split():
        core = w.rstrip(".?!,")
        tail = "".join(PUNCT[c] for c in w[len(core):])
        words.append(kana_word(core.lower()) + tail)
    return " ".join(words)


if __name__ == "__main__":
    import sys
    for line in sys.argv[1:]:
        r = roman(line)
        print(line, "|", r, "|", kana(r))
