#!/usr/bin/env python3
"""Build songs/rules-data.js (the deductive "形から聴く" layer) from the song fragments.

Usage:
  python3 tools/songs/build_rules.py            # write songs/rules-data.js
  python3 tools/songs/build_rules.py --check    # fail if songs/rules-data.js is stale
  python3 tools/songs/build_rules.py --report   # list where every example word was found

Every example word must be an existing lyric form with an analysis row in the same song;
the build stops otherwise. Line numbers follow the order the song page loads its parts
(title, a, b, c, d, summary), the same order study.js uses for #lyric-N anchors.
"""
import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SONGS_DIR = ROOT / "songs"
OUT = SONGS_DIR / "rules-data.js"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_spec as spec  # noqa: E402

PARTS = ["title", "a", "b", "c", "d", "summary"]
nfc = lambda s: unicodedata.normalize("NFC", re.sub(r"\s+", " ", s)).strip()


class Fragment(HTMLParser):
    """Collects lyric lines (.line) and analysis rows (table.lex-table tbody tr) in document order."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.events = []  # ("line", {...}) or ("row", {...})
        self.stack = []
        self.line = None
        self.field = None
        self.table = 0
        self.thead = False
        self.header = []
        self.row = None
        self.cell = None
        self.inline = None  # "t" / "r" inside the first cell
        self.strong = 0

    def handle_starttag(self, tag, attrs):
        cls = (dict(attrs).get("class") or "").split()
        if tag == "div" and "line" in cls:
            self.line = {"ta": "", "roman": "", "literal": "", "strongs": [], "depth": 0}
        if self.line is not None and tag == "div":
            self.line["depth"] += 1
            for name in ("ta", "roman", "literal"):
                if name in cls:
                    self.field = name
        if self.line is not None and tag == "strong" and self.field == "literal":
            self.strong += 1
            self.line["strongs"].append("")
        if tag == "br" and self.line is not None and self.field:
            self.line[self.field] += " / " if self.field in ("ta", "roman") else " "
        if tag == "table" and "lex-table" in cls:
            self.table += 1
            self.header = []
        if self.table:
            if tag == "thead":
                self.thead = True
            if tag == "tr" and not self.thead:
                self.row = []
            if tag in ("td", "th"):
                self.cell = {"text": "", "t": "", "r": ""}
            if tag in ("t", "r") and self.cell is not None:
                self.inline = tag

    def handle_endtag(self, tag):
        if self.line is not None and tag == "div":
            if self.field and self.line["depth"] == 2:
                self.field = None
            self.line["depth"] -= 1
            if self.line["depth"] == 0:
                line = {k: nfc(v) for k, v in self.line.items() if k in ("ta", "roman", "literal")}
                strongs = [nfc(x) for x in self.line["strongs"] if nfc(x)]
                line["ja"] = strongs[0] if strongs else line["literal"]
                self.events.append(("line", line))
                self.line = None
                self.field = None
        if tag == "strong" and self.strong:
            self.strong -= 1
        if self.table:
            if tag in ("t", "r"):
                self.inline = None
            if tag in ("td", "th") and self.cell is not None:
                c = {k: nfc(v) for k, v in self.cell.items()}
                if self.thead:
                    self.header.append(c["text"])
                elif self.row is not None:
                    self.row.append(c)
                self.cell = None
            if tag == "tr" and self.row is not None and not self.thead:
                if self.row:
                    self.events.append(("row", {"cells": self.row, "header": list(self.header)}))
                self.row = None
            if tag == "thead":
                self.thead = False
            if tag == "table":
                self.table -= 1

    def handle_data(self, data):
        if self.line is not None and self.field:
            self.line[self.field] += data
            if self.field == "literal" and self.strong:
                self.line["strongs"][-1] += data
        if self.cell is not None:
            self.cell["text"] += data
            if self.inline:
                self.cell[self.inline] += data + " "


def load_song(num, stem):
    lines, rows = [], []
    last_header = []
    for part in PARTS:
        path = SONGS_DIR / f"{num}-{part}.html"
        p = Fragment()
        p.feed(path.read_text(encoding="utf-8"))
        for kind, ev in p.events:
            if kind == "line":
                ev["rows"] = []
                lines.append(ev)
            else:
                cells = ev["cells"]
                header = ev["header"] or last_header
                if ev["header"]:
                    last_header = ev["header"]
                first = cells[0]
                ta, roman = nfc(first["t"]), nfc(first["r"])
                if not ta or not roman:
                    continue
                labels = header[1:len(cells)] if len(header) >= len(cells) else ["分解", "働き", "意味"][-(len(cells) - 1):] if len(cells) > 1 else []
                info = [[labels[i] if i < len(labels) else "", c["text"]] for i, c in enumerate(cells[1:])]
                row = {"ta": ta, "roman": roman, "info": info, "line": len(lines) - 1 if lines else None}
                rows.append(row)
                if lines:
                    lines[-1]["rows"].append(row)
    return lines, rows


def tokens(text):
    return [t for t in re.split(r"[\s/]+", text) if t]


def resolve(num, word, lines, rows):
    roman, nth = (word.split("#") + ["1"])[:2]
    roman = nfc(roman.replace("_", " "))
    nth = int(nth)
    attached = [r for r in rows if r["roman"] == roman and r["line"] is not None]
    pool = attached or [r for r in rows if r["roman"] == roman]
    if len(pool) < nth:
        raise SystemExit(f"[rules] song {num}: no analysis row for '{word}' (found {len(pool)})")
    row = pool[nth - 1]
    form = row["ta"]
    # A dictionary-style form ending in pulli (்) may surface with a vowel sign instead
    # (அசைவாய் → அசைவாயோ, எரிகிறேன் → எரிகிறேனே): the consonant is the same, so accept it.
    pat = re.compile(re.escape(form[:-1]) + "(?:்|[ா-ௌ])" if form.endswith("்") else re.escape(form))
    li = row["line"]
    if li is None or not pat.search(lines[li]["ta"]):
        li = next((i for i, l in enumerate(lines) if pat.search(l["ta"])), None)
    if li is None:
        raise SystemExit(f"[rules] song {num}: '{form}' ({roman}) is not in any lyric line")
    line = lines[li]["ta"]
    spans = [m.span() for m in re.finditer(r"[^\s/]+", line)]
    words = [line[a:b] for a, b in spans]
    n = len(tokens(form))
    idx = next((i for i in range(len(words)) if " ".join(words[i:i + n]) == form), None)
    if idx is None:
        idx = next((i for i, w in enumerate(words) if pat.match(w)), None)
    if idx is None:
        idx = next((i for i, w in enumerate(words) if pat.search(w)), None)
    if idx is None:
        raise SystemExit(f"[rules] song {num}: cannot place '{form}' in its line")
    a = spans[idx][0]
    m = pat.search(line, a)
    start, end = m.span()
    right = words[idx + n] if idx + n < len(words) else ""
    return {"line": li, "ta": form, "roman": roman, "info": row["info"], "right": right, "at": [start, end]}


def chapters(ch):
    """Grammar-course lessons (tamil/#lN) as a list (the first is the main one)."""
    out = [] if ch is None else [ch] if isinstance(ch, int) else list(ch)
    assert all(isinstance(c, int) and 0 <= c <= 18 for c in out), f"grammar lesson out of range: {ch}"
    return out


def build():
    songs = {num: load_song(num, stem) for num, stem, _ in spec.SONGS}
    kinds_in_rules = [k for r in spec.RULES for k in r["kinds"]]
    assert sorted(kinds_in_rules) == sorted(spec.KINDS), "every kind belongs to exactly one rule"
    assert sorted(spec.INSTANCES) == sorted(spec.KINDS), "every kind has examples"
    items, used, seen = [], {}, set()
    for kind in kinds_in_rules:
        for chunk in spec.INSTANCES[kind].split(";"):
            parts = chunk.split()
            if not parts:
                continue
            num, words = parts[0], parts[1:]
            lines, rows = songs[num]
            for word in words:
                it = resolve(num, word, lines, rows)
                key = (num, it["line"], it["ta"])
                if key in seen:
                    raise SystemExit(f"[rules] {num} {word}: the same lyric word is assigned twice")
                seen.add(key)
                used.setdefault(num, set()).add(it["line"])
                items.append([kind, num, it["line"], it["ta"], it["roman"], it["info"], it["right"], it["at"]])
    for fam in spec.FAMILIES:
        fid, label, kinds, match = fam
        for k in kinds:
            pool = [i for i in items if i[0] == k and (not match or re.search(match, i[4]))]
            if len(pool) < 1:
                raise SystemExit(f"[rules] drill family {fid}: no example of {k}")
    lines_out = {}
    for num, used_lines in used.items():
        lines = songs[num][0]
        for li in sorted(used_lines):
            l = lines[li]
            lines_out[f"{num}:{li}"] = [l["ta"], l["roman"], l["ja"]]
    data = {
        "songs": [[n, stem, title] for n, stem, title in spec.SONGS],
        "parts": [[i, t, lead] for i, t, lead in spec.PARTS],
        "rules": [[r["id"], r["part"], r["title"], r["core"], r["steps"], chapters(r["ch"]), r["kinds"]] for r in spec.RULES],
        "kinds": {k: list(v) for k, v in spec.KINDS.items()},
        "families": [list(f) for f in spec.FAMILIES],
        "lines": lines_out,
        "items": items,
    }
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return ("/* Generated by tools/songs/build_rules.py from songs/NN-*.html and tools/songs/rules_spec.py. Do not edit. */\n"
            f"window.SONG_RULES={body};\n"), items, songs


def main():
    text, items, songs = build()
    if "--report" in sys.argv:
        for kind, num, li, ta, roman, info, right, at in items:
            line = songs[num][0][li]["ta"]
            print(f"{kind:8} {num}:{li:<3} {roman:14} {line[:at[0]]}[{line[at[0]:at[1]]}]{line[at[1]:]}  | right: {right}")
    by_kind = {}
    for it in items:
        by_kind[it[0]] = by_kind.get(it[0], 0) + 1
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("[rules] songs/rules-data.js is stale: run python3 tools/songs/build_rules.py", file=sys.stderr)
            sys.exit(1)
        print(f"[rules] up to date: {len(items)} examples, {len(by_kind)} kinds")
        return
    OUT.write_text(text, encoding="utf-8")
    print(f"[rules] wrote {OUT.relative_to(ROOT)}: {len(items)} examples, {len(by_kind)} kinds, {len(text)} bytes")


if __name__ == "__main__":
    main()
