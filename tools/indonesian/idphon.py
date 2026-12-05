"""インドネシア語のカナ（第3列）を綴りから決定論的に作る。規格は docs/languages/kana-id.md（語学規格書05）。

綴りの e には二つの音がある：ə（あいまい母音・ペペッ）と e（エ・タリン）。綴りからは決まらないので、
タリンを含む語だけを TALING に登録し（辞書の é 表記を写す）、それ以外の e はすべて ə として扱う。
カナは想起の補助で、綴り（第1列）が本体。長音符は使わない（インドネシア語に母音の長短はない）。
"""
import re

# タリン（e）を含む語：é がタリンの位置。ここにない語の e はすべてペペッ（ə）。
TALING = {
    "antre": "antré", "apotek": "apoték", "belok": "bélok", "besok": "bésok", "boleh": "boléh",
    "capek": "capék", "daerah": "daérah", "dompet": "dompét", "dosen": "dosén", "enak": "énak", "goreng": "goréng",
    "halte": "halté", "hotel": "hotél", "indonesia": "indonésia", "jendela": "jendéla", "kafe": "kafé",
    "ken": "kén", "kereta": "keréta", "kesehatan": "keséhatan", "kredit": "krédit", "kue": "kué",
    "macet": "macét", "meja": "méja", "menelepon": "menélépon", "menit": "ménit", "menyetir": "menyétir",
    "menyewa": "menyéwa", "merah": "mérah", "mereka": "meréka", "museum": "muséum", "nenek": "nénék",
    "oleh": "oléh", "paket": "pakét", "pensil": "pénsil", "pesta": "pésta", "ponsel": "ponsél",
    "restoran": "réstoran", "sate": "saté", "sehat": "séhat", "sepak": "sépak", "sepeda": "sepéda",
    "bersepeda": "bersepéda", "sewa": "séwa", "sore": "soré", "teh": "téh", "telepon": "télépon",
    "televisi": "télévisi", "tiket": "tikét", "toilet": "toilét",
}

COLS = {v: n for n, v in enumerate("aiuoéə")}
VOWELS = set(COLS)
# 子音（または二重字）× 母音 a i u o é ə
ROWS = {
    "":   "ア イ ウ オ エ ウ",
    "k":  "カ キ ク コ ケ ク", "g": "ガ ギ グ ゴ ゲ グ", "kh": "ハ ヒ フ ホ ヘ フ",
    "ng": "ンガ ンギ ング ンゴ ンゲ ング",
    "c":  "チャ チ チュ チョ チェ チュ", "j": "ジャ ジ ジュ ジョ ジェ ジュ",
    "s":  "サ シ ス ソ セ ス", "sy": "シャ シ シュ ショ シェ シュ", "z": "ザ ジ ズ ゾ ゼ ズ",
    "t":  "タ ティ トゥ ト テ トゥ", "d": "ダ ディ ドゥ ド デ ドゥ",
    "n":  "ナ ニ ヌ ノ ネ ヌ", "ny": "ニャ ニ ニュ ニョ ニェ ニュ",
    "h":  "ハ ヒ フ ホ ヘ フ", "b": "バ ビ ブ ボ ベ ブ", "p": "パ ピ プ ポ ペ プ",
    "f":  "ファ フィ フ フォ フェ フ", "v": "ファ フィ フ フォ フェ フ", "m": "マ ミ ム モ メ ム",
    "y":  "ヤ イ ユ ヨ イェ ユ", "r": "ラ リ ル ロ レ ル", "l": "ラ リ ル ロ レ ル",
    "w":  "ワ ウィ ウ ウォ ウェ ウ",
}
ROWS = {k: v.split() for k, v in ROWS.items()}
# 子音＋y＋母音（Tokyo など）：イ段＋小さいャュョ
PAL = {"k": "キャ キ キュ キョ キェ キュ"}
PAL = {k: v.split() for k, v in PAL.items()}
# 母音が後ろに来ない子音（音節末・子音連続）
CODA = {"p": "プ", "t": "ト", "k": "ク", "b": "ブ", "d": "ド", "g": "グ", "s": "ス", "l": "ル", "r": "ル",
        "m": "ム", "n": "ン", "ng": "ン", "h": "ㇵ", "f": "フ", "v": "フ", "y": "イ", "w": "ウ", "kh": "フ",
        "sy": "シュ", "c": "チ", "j": "ジ", "z": "ズ", "ny": "ニュ"}
STOPS = set("ptkbdg")
DIGRAPHS = ("ng", "ny", "sy", "kh")


def letters(word):
    """綴りを音の単位に分ける。e はペペッ ə、é はタリン。"""
    w = TALING.get(word, word).replace("e", "ə")
    out, i = [], 0
    while i < len(w):
        two = w[i:i + 2]
        if two in DIGRAPHS:
            out.append(two); i += 2
        else:
            out.append(w[i]); i += 1
    return out


def kana_part(word):
    ls = letters(word)
    out, i = [], 0
    while i < len(ls):
        c = ls[i]
        if c in VOWELS:
            out.append(ROWS[""][COLS[c]]); i += 1; continue
        if c not in ROWS:
            raise ValueError(f"カナの規則にない文字：{c}（{word}）")
        nxt = ls[i + 1] if i + 1 < len(ls) else None
        if nxt in VOWELS:
            out.append(ROWS[c][COLS[nxt]]); i += 2; continue
        if nxt == "y" and i + 2 < len(ls) and ls[i + 2] in VOWELS and c in PAL:
            out.append(PAL[c][COLS[ls[i + 2]]]); i += 3; continue
        # 母音が続かない子音
        prev_vowel = i > 0 and ls[i - 1] in VOWELS
        if nxt is None:
            # 語末の閉鎖音は息を止めるだけ（ッ）。子音の後（bank など）は音を出す
            out.append("ッ" if c in STOPS and prev_vowel else CODA[c])
        elif c in STOPS and (c == nxt or nxt == "ny"):
            out.append("ッ")                                     # 同じ閉鎖音が続く（kk）・語末の閉鎖音＋-nya
        elif c == "m" and nxt in ("b", "p", "m"):
            out.append("ン")                                     # 唇の音の前の m は日本語の「ン」と同じ
        else:
            out.append(CODA[c])
        i += 1
    return "".join(out)


def kana(word):
    """1語（ハイフンの重ね語は前後を続けて書く）。大文字・小文字は区別しない。"""
    return "".join(kana_part(p) for p in word.lower().split("-") if p)


WORD = re.compile(r"[A-Za-z][A-Za-z\-]*")
PUNCT_KANA = {".": "。", "?": "？", "!": "！", ",": "、"}


def sentence_kana(text):
    out = WORD.sub(lambda m: kana(m.group(0)), text)
    for a, b in PUNCT_KANA.items():
        out = out.replace(a, b)
    return out


if __name__ == "__main__":
    import sys
    for w in sys.argv[1:]:
        print(w, kana(w))
