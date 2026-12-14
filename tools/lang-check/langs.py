"""言語の登録簿。layers_check.py と build_materials.py が共有する。

新しい言語を足すときは、ここに1項目を足し、docs/languages/languages.md の表にも1行足す。
ここに書くのは機械的な事実（文字の範囲、BCP-47、語の区切り、書字方向、フォント）だけ。
カナやローマ字の規則は、規格があるものだけ layers_check.py の言語別検査に入れる（規則を発明しない）。
"""

from __future__ import annotations

from dataclasses import dataclass

LATIN = "A-Za-z\u00C0-\u024F\u1E00-\u1EFF\u0300-\u036F\u02BB\u02BC\u2018\u2019'"
CYRILLIC = "\u0400-\u04FF\u0500-\u052F"
SANS = '-apple-system,BlinkMacSystemFont,"Noto Sans","Segoe UI",Arial,sans-serif'


@dataclass(frozen=True)
class Lang:
    code: str
    name_ja: str
    bcp47: str
    script: str                      # 正規表現の文字クラスの中身（現地文字の範囲）
    punct: str = ".,?!…;:()'’\"“”-"  # TTS 文字列に許す句読点
    spaced: bool = True              # 語を空白で区切るか（タイ語・クメール語などは False）
    rtl: bool = False
    fonts: str = SANS
    complex_script: bool = False     # DOCX で Complex Script として扱う文字か
    docx_font: str = "Arial"
    voice_name: str = ""             # 端末音声を名前で拾う正規表現
    alt_langs: tuple[str, ...] = ()  # 端末が使う別の言語コード（インドネシア語の in など）
    title_base: str = ""
    expects: tuple[str, ...] = ("roman", "katakana")
    strip_for_tts: str = ""          # 読み上げ前に取り除く文字（ロシア語の強勢記号）
    latin_script: bool = False


LANGS: dict[str, Lang] = {
    "ta": Lang("ta", "タミル語", "ta-IN", "\u0B80-\u0BFF", punct=".,?!…;:()'’",
               fonts='"Noto Sans Tamil","Tamil Sangam MN","Nirmala UI",Latha,sans-serif',
               complex_script=True, docx_font="Latha", voice_name="tamil", title_base="口語タミル語 読解",
               expects=("roman", "pronunciation", "katakana")),
    "te": Lang("te", "テルグ語", "te-IN", "\u0C00-\u0C7F\u200C",  # ZWNJ：英語由来の語の末の半子音を保つ（హోటల్‌కి）
               fonts='"Noto Sans Telugu","Telugu Sangam MN","Nirmala UI",Gautami,sans-serif',
               complex_script=True, docx_font="Gautami", voice_name="telugu", title_base="テルグ語 読解"),
    "ne": Lang("ne", "ネパール語", "ne-NP", "\u0900-\u097F\uA8E0-\uA8FF", punct=".,?!…;:()'’\"“”-\u0964\u0965",
               fonts='"Noto Sans Devanagari","Kohinoor Devanagari","Nirmala UI",Mangal,sans-serif',
               complex_script=True, docx_font="Mangal", voice_name="nepali", title_base="ネパール語 読解"),
    "kk": Lang("kk", "カザフ語", "kk-KZ", CYRILLIC, voice_name="kazakh", title_base="カザフ語 読解"),
    "ky": Lang("ky", "キルギス語", "ky-KG", CYRILLIC, voice_name="kyrgyz|kirghiz", title_base="キルギス語 読解"),
    "uz": Lang("uz", "ウズベク語", "uz-UZ", LATIN, voice_name="uzbek", title_base="ウズベク語 読解",
               expects=("katakana",), latin_script=True),
    "fa": Lang("fa", "ペルシャ語", "fa-IR", "\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\u200C", rtl=True,
               punct=".,?!…;:()'’\"“”-\u060C\u061B\u061F«»",
               fonts='"Noto Naskh Arabic","Vazirmatn","Geeza Pro","Segoe UI",Tahoma,sans-serif',
               complex_script=True, docx_font="Arial", voice_name="persian|farsi", title_base="ペルシャ語 読解"),
    "tg": Lang("tg", "タジク語", "tg-TJ", CYRILLIC, voice_name="tajik", title_base="タジク語 読解"),
    "ru": Lang("ru", "ロシア語", "ru-RU", CYRILLIC, voice_name="russian", title_base="ロシア語 読解",
               strip_for_tts="\u0301"),
    "th": Lang("th", "タイ語", "th-TH", "\u0E00-\u0E7F", spaced=False,
               fonts='"Noto Sans Thai","Thonburi","Leelawadee UI",Tahoma,sans-serif',
               complex_script=True, docx_font="Leelawadee UI", voice_name="thai", title_base="タイ語 読解"),
    "km": Lang("km", "クメール語", "km-KH", "\u1780-\u17FF\u19E0-\u19FF", spaced=False,
               fonts='"Noto Sans Khmer","Khmer Sangam MN","Leelawadee UI","Khmer UI",sans-serif',
               complex_script=True, docx_font="Khmer UI", voice_name="khmer", title_base="クメール語 読解"),
    "my": Lang("my", "ビルマ語", "my-MM", "\u1000-\u109F\uA9E0-\uA9FF\uAA60-\uAA7F", spaced=False,
               fonts='"Noto Sans Myanmar","Myanmar Sangam MN","Myanmar Text",sans-serif',
               complex_script=True, docx_font="Myanmar Text", voice_name="burmese|myanmar", title_base="ビルマ語 読解"),
    "lo": Lang("lo", "ラオ語", "lo-LA", "\u0E80-\u0EFF", spaced=False,
               fonts='"Noto Sans Lao","Lao Sangam MN","Leelawadee UI",sans-serif',
               complex_script=True, docx_font="Leelawadee UI", voice_name="lao", title_base="ラオ語 読解"),
    "vi": Lang("vi", "ベトナム語", "vi-VN", LATIN, voice_name="vietnam", title_base="ベトナム語 読解",
               expects=("katakana",), latin_script=True),
    "id": Lang("id", "インドネシア語", "id-ID", LATIN, voice_name="indonesia", alt_langs=("in",),
               title_base="インドネシア語 読解", expects=("katakana",), latin_script=True),
    "ms": Lang("ms", "マレー語", "ms-MY", LATIN, voice_name="malay", title_base="マレー語 読解",
               expects=("katakana",), latin_script=True),
    "fil": Lang("fil", "フィリピノ語", "fil-PH", LATIN, voice_name="filipino|tagalog", alt_langs=("tl",),
                title_base="フィリピノ語 読解", expects=("katakana",), latin_script=True),
    "en": Lang("en", "英語", "en-GB", LATIN, voice_name="english", title_base="英語 音読",
               expects=(), latin_script=True),
}


def get(code: str) -> Lang:
    try:
        return LANGS[code]
    except KeyError as error:
        known = ", ".join(sorted(LANGS))
        raise SystemExit(f"未登録の言語コード：{code}（登録済み：{known}）。tools/lang-check/langs.py に足す") from error
