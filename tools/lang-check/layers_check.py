#!/usr/bin/env python3
"""語学教材の層（現地文字／ローマ字／発音ローマ字／カナ）を機械検査する。どの言語にも使える。

共通の検査（全言語）
  1. NFC 正規化
  2. TTS に渡す文字列が、その言語の文字＋空白＋句読点だけか（ローマ字・カナ・日本語が混ざっていないか）
  3. カナ列がカタカナ（＋長音・区切り・句読点）だけか
  4. ローマ字・発音列に、現地文字・カナ・漢字が混ざっていないか
  5. 語を空白で区切る言語では、現地文字・ローマ字・発音・カナの語数が一致するか
  6. 一語形一読み：同じ語形に二つのカナ・発音・ローマ字（ハイフンを除く）が付いていないか
  7. --lexicon 指定時：監査済み語形の読みと一致するか（載っていない語形は INFO）

言語ごとの検査（規格があるものだけ。規格にない規則は作らない）
  ta：固定表の厳密転写と構造ローマ字の一致、発音層の ṅ ṉ ṟ、語末 -ai（対格だけ -e）
  ne：カナの長音符は「アー」だけ、シャ行・ツは既定では出ない（語学規格書02）
  kk：カナに長音符を使わない（借用語のみ。語学パック01 Part B）
  te：ローマ字は ISO 15919（長母音を aa・ee と重ねない、sh・zh を使わない）

入力：JSON（オブジェクトの配列）または TSV / CSV（1行目が見出し）。列名は次のどれでもよい。
  target | native | text | tamil | targetTamil     現地文字（必須）
  roman | structured | structuredRoman              第2列ローマ字（タミル語は構造ローマ字）
  orthographic | orthographicRoman                 厳密転写（任意）
  pronunciation | pronunciationRoman               発音ローマ字（任意）
  katakana | kana                                  第3列カナ
  tts | ttsText                                    読み上げ文字列（任意。無ければ target）
  id                                               （任意）

使い方
  python3 tools/lang-check/layers_check.py items.json --lang ta --lexicon <audited-forms.tsv>
  python3 layers_check.py items.tsv --lang ne
  python3 layers_check.py --lang ta --transliterate "வீட்டுக்கு போறேன்."
  python3 layers_check.py --selftest

終了コード：ERROR があれば 1、なければ 0。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from langs import LANGS, Lang, get  # noqa: E402

# ---------------------------------------------------------------- タミル語の固定表（アプリの transliterateTamil と同じ）

TA_INDEPENDENT = {
    "அ": "a", "ஆ": "ā", "இ": "i", "ஈ": "ī", "உ": "u", "ஊ": "ū",
    "எ": "e", "ஏ": "ē", "ஐ": "ai", "ஒ": "o", "ஓ": "ō", "ஔ": "au",
}
TA_DEPENDENT = {
    "ா": "ā", "ி": "i", "ீ": "ī", "ு": "u", "ூ": "ū",
    "ெ": "e", "ே": "ē", "ை": "ai", "ொ": "o", "ோ": "ō", "ௌ": "au",
}
TA_CONSONANTS = {
    "க": "k", "ங": "ṅ", "ச": "c", "ஞ": "ñ", "ட": "ṭ", "ண": "ṇ",
    "த": "t", "ந": "n", "ப": "p", "ம": "m", "ய": "y", "ர": "r",
    "ல": "l", "வ": "v", "ழ": "ḻ", "ள": "ḷ", "ற": "ṟ", "ன": "ṉ",
    "ஜ": "j", "ஶ": "ś", "ஷ": "ṣ", "ஸ": "s", "ஹ": "h",
}
TA_NUMERALS = {
    "௦": "0", "௧": "1", "௨": "2", "௩": "3", "௪": "4", "௫": "5",
    "௬": "6", "௭": "7", "௮": "8", "௯": "9", "௰": "10", "௱": "100", "௲": "1000",
}
TA_VIRAMA = "்"
TA_AYTHAM = "ஃ"


class TransliterationError(ValueError):
    pass


def transliterate_ta(value: str) -> str:
    chars = list(unicodedata.normalize("NFC", value or ""))
    out: list[str] = []
    i = 0
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in TA_INDEPENDENT:
            out.append(TA_INDEPENDENT[ch])
        elif ch == TA_AYTHAM:
            out.append("ḵ")
        elif ch in TA_CONSONANTS:
            if nxt == TA_VIRAMA:
                out.append(TA_CONSONANTS[ch])
                i += 1
            elif nxt in TA_DEPENDENT:
                out.append(TA_CONSONANTS[ch] + TA_DEPENDENT[nxt])
                i += 1
            else:
                out.append(TA_CONSONANTS[ch] + "a")
        elif ch in TA_DEPENDENT or ch == TA_VIRAMA:
            raise TransliterationError(f"孤立した母音記号またはプッリ: {ch}")
        elif ch in TA_NUMERALS:
            out.append(TA_NUMERALS[ch])
        elif "\u0B80" <= ch <= "\u0BFF":
            raise TransliterationError(f"固定表で未定義のタミル文字: U+{ord(ch):04X}")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


# ---------------------------------------------------------------- 入力

FIELD_ALIASES = {
    "target": ("target", "native", "text", "tamil", "targetTamil", "targetText", "現地文字"),
    # 構造ローマ字を持つ素材（タミル語）は、表示用の roman（発音ローマ字）より構造ローマ字を優先して検査する。
    "roman": ("structuredRoman", "structured", "roman", "romanization", "ローマ字"),
    "orthographic": ("orthographic", "orthographicRoman"),
    "pronunciation": ("pronunciation", "pronunciationRoman"),
    "katakana": ("katakana", "kana", "カナ"),
    "tts": ("tts", "ttsText"),
    "ja": ("ja", "meaningJa", "japanese", "translation", "日本語"),
    "no": ("no", "number", "番号"),
    "set": ("set", "セット"),
    "id": ("id",),
    "gloss": ("gloss",),
    "setTitle": ("setTitle",),
}


def normalise_item(raw: dict, index: int) -> dict:
    item = {}
    for key, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            if alias in raw and raw[alias] not in (None, ""):
                item[key] = str(raw[alias]).strip()
                break
    item.setdefault("id", f"row{index + 1}")
    return item


def load_items(path: str) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    if path.lower().endswith(".json"):
        rows = json.loads(text)
    else:
        dialect = "excel-tab" if path.lower().endswith((".tsv", ".txt")) else "excel"
        rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    return [normalise_item(row, i) for i, row in enumerate(rows)]


def load_lexicon(path: str) -> dict[str, dict]:
    """監査済み語形 TSV（form 列＋ katakana / pronunciation / roman のどれか）。"""
    lexicon = {}
    for row in csv.DictReader(Path(path).read_text(encoding="utf-8").splitlines(), dialect="excel-tab"):
        lexicon[row["form"]] = {
            "katakana": row.get("katakana") or None,
            "pronunciation": row.get("pronunciation") or None,
        }
    return lexicon


# ---------------------------------------------------------------- 共通の検査

EDGE_PUNCT = "\"'“”‘’()（）「」『』,，、.。?？!！…;；:：।॥។៕၊။،؛؟«»"
FINAL = re.compile(r"[.?!。？！।॥។៕။؟]+$")
KANA_OK = re.compile(r"^[\u30A0-\u30FF\u31F0-\u31FF\s0-9。、？！「」（）…‥〜～.,?!()'\"／/;；:：\-]+$")
JAPANESE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF]")
SPEC_KANA = {"ta", "ne", "kk", "ru", "id"}  # カナ規格がある言語（ru は語学規格書04 kana-ru.md、id は語学規格書05 kana-id.md）


def tokens(value: str | None, kana: bool = False) -> list[str]:
    text = FINAL.sub("", (value or "").strip())
    parts = re.split(r"[\s・]+", text) if kana else text.split()
    return [part.strip(EDGE_PUNCT) for part in parts if part.strip(EDGE_PUNCT)]


def foreign_chars(value: str, allowed: re.Pattern) -> str:
    return "".join(sorted({ch for ch in value if not allowed.match(ch)}))


def check(items: list[dict], lang: Lang, lexicon: dict | None = None) -> list[tuple[str, str, str]]:
    findings: list[tuple[str, str, str]] = []

    def add(level: str, item_id: str, message: str) -> None:
        findings.append((level, item_id, message))

    tts_char = re.compile(rf"[{lang.script}\s{re.escape(lang.punct)}0-9]")
    native_char = re.compile(rf"[{lang.script}]")
    readings = {key: defaultdict(lambda: defaultdict(list)) for key in ("katakana", "pronunciation", "roman")}
    unaudited: set[str] = set()
    seen_layers: set[str] = set()

    for item in items:
        iid = item["id"]
        target = item.get("target", "")
        if not target:
            add("ERROR", iid, "現地文字の列が空")
            continue
        for key in ("target", "roman", "orthographic", "pronunciation", "katakana", "tts"):
            value = item.get(key)
            if value:
                seen_layers.add(key)
                if value != unicodedata.normalize("NFC", value):
                    add("ERROR", iid, f"{key} が NFC ではない")

        tts = item.get("tts") or "".join(ch for ch in target if ch not in lang.strip_for_tts)
        bad = foreign_chars(unicodedata.normalize("NFC", tts), tts_char)
        if bad:
            add("ERROR", iid, f"TTS 文字列に{lang.name_ja}の文字以外（ローマ字・カナ・日本語・記号）が混ざっている：{bad}")
        if re.search(r"[0-9]", tts):
            add("WARN", iid, "数字は語で書くと、読み（ローマ字・カナ）を層として残せる")

        kana = item.get("katakana", "")
        if kana and not KANA_OK.match(kana):
            bad = "".join(sorted({ch for ch in kana if not KANA_OK.match(ch)}))
            add("ERROR", iid, f"カナ列にカタカナ以外（ひらがな・漢字・ローマ字など）がある：{bad}")
        for key in ("roman", "orthographic", "pronunciation"):
            value = item.get(key, "")
            if value and JAPANESE.search(value):
                add("ERROR", iid, f"{key} にカナ・漢字が混ざっている")
            if value and not lang.latin_script and native_char.search(value):
                add("ERROR", iid, f"{key} に現地文字が混ざっている")

        tw = tokens(target)
        rw = tokens(item.get("roman"))
        pw = tokens(item.get("pronunciation"))
        kw = tokens(kana, kana=True)
        if lang.spaced:
            counts = {"現地文字": len(tw)}
            if item.get("roman"):
                counts["ローマ字"] = len(rw)
            if item.get("pronunciation"):
                counts["発音"] = len(pw)
            if kana:
                counts["カナ"] = len(kw)
            if len(set(counts.values())) > 1:
                detail = "／".join(f"{name} {count}" for name, count in counts.items())
                add("ERROR", iid, f"語数が一致しない（{detail}）")
                continue
            for index, form in enumerate(tw):
                k = kw[index] if kana else None
                p = pw[index] if item.get("pronunciation") else None
                r = rw[index].replace("-", "") if item.get("roman") else None
                if k is not None:
                    readings["katakana"][form][k].append(iid)
                if p is not None:
                    readings["pronunciation"][form][p].append(iid)
                if r is not None:
                    readings["roman"][form][r].append(iid)
                if lexicon is not None and (k is not None or p is not None):
                    if form in lexicon:
                        expected = lexicon[form]
                        wrong_k = k is not None and expected["katakana"] and k != expected["katakana"]
                        wrong_p = p is not None and expected["pronunciation"] and p != expected["pronunciation"]
                        if wrong_k or wrong_p:
                            add("ERROR", iid, f"{form}：監査済みの読み {expected['pronunciation'] or '—'}／{expected['katakana'] or '—'} と違う（現在 {p or '—'}／{k or '—'}）")
                    else:
                        unaudited.add(form)

        language_check = LANGUAGE_CHECKS.get(lang.code)
        if language_check:
            language_check(item, add, tw, rw, pw, kw)

    labels = {"katakana": "カナ", "pronunciation": "発音", "roman": "ローマ字（ハイフン除く）"}
    for key, table in readings.items():
        for form, bucket in table.items():
            if len(bucket) > 1:
                detail = " vs ".join(f"「{reading}」({', '.join(ids[:3])})" for reading, ids in bucket.items())
                add("ERROR", "-", f"{form}：一語形に{labels[key]}が {len(bucket)} 通り — {detail}")

    for form in sorted(unaudited):
        add("INFO", "-", f"{form}：監査済み語形にない（規則派生なら根拠を記録し、それ以外は【要確認】）")
    for layer in lang.expects:
        if layer not in seen_layers:
            add("INFO", "-", f"{layer} の列がない（{lang.name_ja}の素材では通常この層を持つ）")
    if "katakana" in seen_layers and lang.code not in SPEC_KANA:
        add("INFO", "-", f"{lang.name_ja}のカナ規格は未整備。カナは暫定として【要確認】を付けるか、kana-transcription-spec で規格を作る")
    return findings


# ---------------------------------------------------------------- 言語ごとの検査


def check_ta(item: dict, add, tw, rw, pw, kw) -> None:
    iid = item["id"]
    try:
        computed = transliterate_ta(item["target"])
    except TransliterationError as error:
        add("ERROR", iid, str(error))
        return
    roman = item.get("roman")
    if roman is not None and roman.replace("-", "") != computed:
        add("ERROR", iid, f"構造ローマ字からハイフンを除くと厳密転写と一致しない: {roman} ≠ {computed}")
    orthographic = item.get("orthographic")
    if orthographic is not None and orthographic != computed:
        add("ERROR", iid, f"厳密転写が固定表と一致しない: {orthographic} ≠ {computed}")
    pronunciation = item.get("pronunciation", "")
    strays = sorted(set(re.findall(r"[ṅṉṟ]", pronunciation)))
    if strays:
        add("ERROR", iid, f"発音ローマ字に文字だけの区別 {' '.join(strays)} がある（n / r で書く）: {pronunciation}")
    if pronunciation and roman and len(tw) == len(rw) == len(pw):
        for index, form in enumerate(tw):
            if form.endswith("ை"):
                if rw[index].endswith("-ai") and not pw[index].endswith("e"):
                    add("ERROR", iid, f"{form}：対格の -ai は発音で -e（現在 {pw[index]}）")
                if not rw[index].endswith("-ai") and not pw[index].endswith("ai"):
                    add("WARN", iid, f"{form}：語彙末の -ai は発音でも -ai のまま（現在 {pw[index]}）。対格なら構造ローマ字を -ai で切る")
            if "-ai-viṭa" in rw[index] and "eviḍa" not in pw[index]:
                add("ERROR", iid, f"{form}：-ஐவிட の中の対格は発音で -eviḍa（現在 {pw[index]}）")


A_ROW = set("アカガサザタダナハバパマヤラワァャヮヵ")


def check_ne(item: dict, add, tw, rw, pw, kw) -> None:
    iid = item["id"]
    kana = item.get("katakana", "")
    for index, ch in enumerate(kana):
        if ch == "ー" and (index == 0 or kana[index - 1] not in A_ROW):
            add("ERROR", iid, f"長音符はアーだけ（イ・ウ・エ・オの長音は書かない。語学規格書02）：{kana}")
            break
    if re.search(r"シャ|シュ|ショ|シェ", kana):
        add("WARN", iid, f"श ष स は既定でサ行（定着語でなければシャ行は出ない）：{kana}")
    if "ツ" in kana:
        add("WARN", iid, f"च छ は既定でチャ行（音声忠実モードで一括反転した場合を除く）：{kana}")


def check_kk(item: dict, add, tw, rw, pw, kw) -> None:
    kana = item.get("katakana", "")
    if "ー" in kana:
        add("WARN", item["id"], f"カザフ語のカナは長音符を使わない（借用語のみ。語学パック01 Part B）：{kana}")


def check_te(item: dict, add, tw, rw, pw, kw) -> None:
    roman = (item.get("roman") or "").lower()
    if re.search(r"aa|ii|uu|ee|oo", roman):
        add("WARN", item["id"], f"長母音は ā ī ū ē ō で書く（ISO 15919）：{item.get('roman')}")
    if re.search(r"sh|zh", roman):
        add("WARN", item["id"], f"ś・ṣ などの ISO 15919 の字を使う（sh・zh は使わない）：{item.get('roman')}")


def check_id(item: dict, add, tw, rw, pw, kw) -> None:
    """語学規格書05（docs/languages/kana-id.md）：インドネシア語に母音の長短はなく、カナに長音符を使わない。"""
    kana = item.get("katakana", "")
    if "ー" in kana:
        add("ERROR", item["id"], f"インドネシア語のカナに長音符は使わない（語学規格書05 §0-4）：{kana}")


LANGUAGE_CHECKS = {"ta": check_ta, "ne": check_ne, "kk": check_kk, "te": check_te, "id": check_id}


# ---------------------------------------------------------------- 自己テスト


def selftest() -> int:
    ok = True

    def expect(condition: bool, label: str) -> None:
        nonlocal ok
        ok &= condition
        print(("OK   " if condition else "FAIL ") + label)

    for tamil, expected in (("வீட்டுக்கு", "vīṭṭukku"), ("சாப்பிடு", "cāppiṭu"), ("தமிழ்", "tamiḻ"), ("ஃப", "ḵpa"), ("ஸ்ரீ", "srī")):
        expect(transliterate_ta(tamil) == expected, f"ta 固定表：{tamil} → {transliterate_ta(tamil)}")

    def levels(items, code):
        return check([normalise_item(x, i) for i, x in enumerate(items)], LANGS[code])

    good = [{"target": "அந்த படத்தை பாத்தேன்.", "roman": "anta paṭatt-ai pātt-ēṉ.",
             "pronunciation": "anda paḍatte pāttēn.", "katakana": "アンダ パダッテ パーッテーン。"}]
    bad = [{"target": "அந்த படத்தை பாத்தேன்.", "roman": "anta paṭatt-ai pātt-ēṉ.",
            "pronunciation": "anda paḍattai pāttēṉ.", "katakana": "アンダ パダッタイ パーッテーン。"}]
    expect(not any(f[0] == "ERROR" for f in levels(good, "ta")), "ta：正しい例に ERROR が出ない")
    expect(any(f[0] == "ERROR" for f in levels(bad, "ta")), "ta：対格 -ai と ṉ の誤りを検出する")
    conflict = [{"target": "அது வீடு.", "roman": "atu vīṭu.", "katakana": "アドゥ ヴィードゥ。"},
                {"target": "அது.", "roman": "atu.", "katakana": "アトゥ。"}]
    expect(any("カナが 2 通り" in f[2] for f in levels(conflict, "ta")), "共通：同じ語形のカナの揺れを検出する")
    hira = [{"target": "அது.", "roman": "atu.", "katakana": "あどぅ。"}]
    expect(any("カタカナ以外" in f[2] for f in levels(hira, "ta")), "共通：カナ列のひらがなを検出する")
    mixed = [{"target": "அது adu.", "roman": "atu adu.", "katakana": "アドゥ アドゥ。"}]
    expect(any("TTS 文字列" in f[2] for f in levels(mixed, "ta")), "共通：TTS へのローマ字混入を検出する")
    ne = [{"target": "पानी", "roman": "pānī", "katakana": "パーニー"}]
    expect(any("長音符はアーだけ" in f[2] for f in levels(ne, "ne")), "ne：イーの長音符を検出する")
    ne_ok = [{"target": "नमस्ते", "roman": "namaste", "katakana": "ナマステ"},
             {"target": "खाना", "roman": "khānā", "katakana": "カーナー"}]
    expect(not any(f[0] == "ERROR" for f in levels(ne_ok, "ne")), "ne：規格どおりの例に ERROR が出ない")
    kk = [{"target": "Рақмет", "roman": "raqmet", "katakana": "ラクメート"}]
    expect(any("長音符を使わない" in f[2] for f in levels(kk, "kk")), "kk：長音符を検出する")
    te = [{"target": "నేను", "roman": "neenu", "katakana": "ネーヌ"}]
    expect(any("ISO 15919" in f[2] for f in levels(te, "te")), "te：aa・ee 型の長母音を検出する")
    th = [{"target": "สวัสดีครับ", "katakana": "サワッディー クラップ"}]
    expect(not any("語数" in f[2] for f in levels(th, "th")), "th：分かち書きしない言語で語数を比べない")
    ru = [{"target": "молоко\u0301", "katakana": "マラコー"}]
    expect(not any(f[0] == "ERROR" for f in levels(ru, "ru")), "ru：強勢記号は読み上げ前に落とす")
    fa = [{"target": "می\u200Cخواهم", "katakana": "ミーハーハム"}]
    expect(not any("TTS" in f[2] for f in levels(fa, "fa")), "fa：ZWNJ を含むペルシャ文字を通す")
    print("selftest passed" if ok else "selftest failed")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="語学教材の層の機械検査（多言語）")
    parser.add_argument("file", nargs="?", help="TSV / CSV / JSON")
    parser.add_argument("--lang", help="言語コード（ta, te, ne, kk, ky, uz, fa, tg, ru, th, km, my, lo, vi, id, ms, fil, en）")
    parser.add_argument("--lexicon", help="監査済み語形 TSV（例：ta-audited-forms.tsv）")
    parser.add_argument("--transliterate", metavar="TEXT", help="固定表で厳密転写して表示する（タミル語のみ）")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        return selftest()
    if args.transliterate is not None:
        if args.lang not in (None, "ta"):
            print("固定表による厳密転写があるのはタミル語（ta）だけ。ほかの言語は規格・辞書のローマ字をそのまま写す")
            return 2
        print(transliterate_ta(args.transliterate))
        return 0
    if not args.file or not args.lang:
        parser.error("ファイルと --lang を指定する")
    lang = get(args.lang)
    items = load_items(args.file)
    lexicon = load_lexicon(args.lexicon) if args.lexicon else None
    findings = check(items, lang, lexicon)
    for level, iid, message in findings:
        print(f"[{level}] {iid}: {message}")
    counts = {level: sum(1 for f in findings if f[0] == level) for level in ("ERROR", "WARN", "INFO")}
    print(f"{lang.name_ja}：{len(items)} 項目を検査：ERROR {counts['ERROR']} 件、WARN {counts['WARN']} 件、INFO {counts['INFO']} 件")
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
