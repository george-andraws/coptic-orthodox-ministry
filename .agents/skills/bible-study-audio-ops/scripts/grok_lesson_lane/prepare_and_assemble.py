#!/usr/bin/env python3
"""Dual-voice Grok (xAI) dry series-lesson stage: freeze | prepare | assemble | verify.

Uses shared `common.py` + `orthodox_lexicon.json`. Narration = Ara (en); Scripture /
cited inline Scripture = Henry f15c6a6a (en-GB). Synthesis lives solely in
`xai_oauth_synth.py` (invoked under Hermes runtime with strict xai-oauth).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import glob as glob_mod
import json
import re
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from num2words import num2words

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grok_lesson_lane import common as c  # noqa: E402

MAX_CHARS = 1500
WORKERS = 4
TARGET_LUFS = -16.0
MIN_DURATION, MAX_DURATION = 90, 3600

P_HEADING, P_PARAGRAPH, P_LIST, P_REFLECT_LIST = 1.0, 0.5, 0.4, 1.2
P_SWITCH, P_REF, P_LEAD_IN, P_TAIL = 0.25, 0.25, 0.6, 0.6

S0, S1 = "\u0001", "\u0002"
GREEK_OR_COPTIC = r"[\u0370-\u03ff\u1f00-\u1fff\u2c80-\u2cff]+"
GREEK_RUN = r"(?:" + GREEK_OR_COPTIC + r"(?:[\s,]+|\s+and\s+))*" + GREEK_OR_COPTIC
NUMBERED_BOOKS = r"(?:Samuel|Kings|Chronicles|Corinthians|Thessalonians|Timothy|Peter|John|Maccabees|Esdras|Kingdoms)"
ORD = {"1": "First", "2": "Second", "3": "Third", "4": "Fourth", "I": "First", "II": "Second", "III": "Third", "IV": "Fourth"}
ROMAN_ORD = {
    "I": "the First",
    "II": "the Second",
    "III": "the Third",
    "IV": "the Fourth",
    "V": "the Fifth",
    "VI": "the Sixth",
    "VII": "the Seventh",
    "VIII": "the Eighth",
    "IX": "the Ninth",
    "XIV": "the Fourteenth",
}
BOOK_ABBR = {
    "Gen": "Genesis", "Exod": "Exodus", "Ex": "Exodus", "Lev": "Leviticus", "Num": "Numbers", "Deut": "Deuteronomy",
    "Josh": "Joshua", "Judg": "Judges", "Ps": "Psalm", "Prov": "Proverbs", "Eccl": "Ecclesiastes", "Isa": "Isaiah",
    "Jer": "Jeremiah", "Ezek": "Ezekiel", "Dan": "Daniel", "Hos": "Hosea", "Matt": "Matthew", "Mt": "Matthew", "Mk": "Mark",
    "Lk": "Luke", "Jn": "John", "Rom": "Romans", "Cor": "Corinthians", "Gal": "Galatians", "Eph": "Ephesians",
    "Phil": "Philippians", "Col": "Colossians", "Thess": "Thessalonians", "Tim": "Timothy", "Heb": "Hebrews",
    "Jas": "James", "Pet": "Peter", "Rev": "Revelation",
}
LEX = c.load_lexicon()
ACRONYMS: dict[str, str] = LEX["acronyms"]
ROMAN_TITLES: list[str] = LEX["roman_titles"]
ROMAN_TITLE_RE = r"(?:" + "|".join(re.escape(t) for t in sorted(ROMAN_TITLES, key=len, reverse=True)) + r")"

CIT = (
    r"\(\s*(?:see\s+)?(?:[123]\s+|I{1,3}\s+)?[A-Z][A-Za-z]+\.?(?:\s+of\s+[A-Z][a-z]+)?\s+\d+"
    r"(?::\d+(?:\s*[\u2013\-,]\s*\d+)*)?[^)]*\)"
)
ATTRIB_REF_RE = re.compile(
    r"^(?:(?:[123]|I{1,3})\s+)?[A-Z][a-z]+(?:\s+of\s+[A-Z][a-z]+)?\s+\d+"
    r"(?::\d+(?:\s*[\u2013\-]\s*\d+)?(?:\s*,\s*\d+(?:\s*[\u2013\-]\s*\d+)?)*)?$"
)
REF_PAREN_RE = re.compile(
    r"\s*\(\s*((?:(?:First|Second|Third)\s+)?[A-Z][A-Za-z]+(?:\s+(?:of\s+(?:the\s+)?)?[A-Z][A-Za-z]+){0,2}\s+\d[^()]*|verses?\s+\d[^()]*)\)"
)
REF_LINE_RE = re.compile(
    r"^(?:(?:[123]|I{1,3})\s+)?[A-Z][A-Za-z]+(?:\s+of\s+[A-Z][a-z]+)?\s+\d+:\d+(?:\s*[\u2013\-]\s*\d+)?"
    r"(?:\s+(?:NKJV|KJV|RSV|NIV|ESV))?$"
)
REFLECT_SECTION_RE = re.compile(r"(?i)reflection|practical|application|discussion|questions|learning outcomes")
EXCLUDE_HEADING_RE = re.compile(
    r"(?i)^(?:sources?|source notes|sources and further reading|keep reading|continue reading|"
    r"further reading|read more|references?|bibliography|works cited|teaching guide|teacher'?s notes?|"
    r"teaching notes|presentation|glossary|reference terms\s*/\s*glossary)\s*$"
)
CALLOUT_RE = re.compile(r"^\[!(\w+)\]\s*(.*)$")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
ITAL_Q = re.compile(r"([\"\u201c])\s*\*{1,2}\s*(.+?)\s*\*{1,2}\s*((?:\.{1,3}|\u2026)?[,;!?]?)['\u2019]?\s*([\"\u201d])", re.S)
PLAIN_Q = re.compile(r"([\"\u201c])([^\"\u201c\u201d\u0001\u0002]{15,}?)([\"\u201d])(\s*[.,;]?\s*)(" + CIT + ")")
REF_START_RE = re.compile(
    r"^((?:(?:First|Second|Third)\s+)?[A-Z][A-Za-z]+(?:\s+[A-Z][a-z]+)?\s+\d+"
    r"(?:\s+verses?\s+\d+(?:\s+(?:to|and)\s+\d+)?(?:\s+verses?\s+\d+)?)?)(?:,\s+|\s*$)"
)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


# --------------------------------------------------------------------------- text normalization
def fold_latin(text: str) -> str:
    text = text.replace("\u00e6", "ae").replace("\u00c6", "Ae").replace("\u0153", "oe").replace("\u0152", "Oe")
    text = re.sub(r"\b[Jj]essae\b", "Jesse", text)
    out = unicodedata.normalize("NFD", text)
    out = "".join(ch for ch in out if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", out)


def strip_markdown(text: str) -> str:
    text = re.sub(r"\[\^[^\]]+\]", "", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\[\]]+)\]", r"\1", text)
    text = re.sub(r"<sup>\s*\d+\s*</sup>\s*", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    for a in ("**", "__", "`"):
        text = text.replace(a, "")
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<![\w])_([^_\n]+)_(?![\w])", r"\1", text)
    return text.replace("*", "").replace("\\-", "-").replace("\\", "")


def drop_foreign_script(text: str) -> str:
    """Drop Greek/Coptic script spans, preserving parenthetical romanizations when supplied."""
    text = re.sub(r'["\u201c]\s*' + GREEK_RUN + r'\s*["\u201d]\s*\(([^()]*)\)', r"\1", text)
    text = re.sub(r"\(\s*(?:Greek|Hebrew|Coptic)\s*:\s*" + GREEK_RUN + r"\s*\)", "", text)
    text = re.sub(r"\(\s*" + GREEK_RUN + r"\s*\)", "", text)
    text = re.sub(r"\(\s*" + GREEK_RUN + r"\s*,\s*([^()]*)\)", r"(\1)", text)
    text = re.sub(GREEK_RUN + r"\s*\(([^()]*)\)", r"\1", text)
    return re.sub(GREEK_OR_COPTIC + r"\s*", "", text)


def spoken_refs(text: str) -> str:
    text = re.sub(r"\b(" + "|".join(sorted(BOOK_ABBR, key=len, reverse=True)) + r")\.?(?=\s+\d)", lambda m: BOOK_ABBR[m.group(1)], text)
    text = re.sub(r"\b(IV|I{1,3}|[1234])\s+(" + NUMBERED_BOOKS + r")\b", lambda m: f"{ORD[m.group(1)]} {m.group(2)}", text)
    text = re.sub(r"\(\s*vv\.\s*(\d+)\s*[\u2013\-]\s*(\d+)\s*\)", r"(verses \1 to \2)", text)
    text = re.sub(r"\(\s*v\.\s*(\d+)\s*\)", r"(verse \1)", text)
    text = re.sub(r"(?<=\d)\s*[\u2013\u2014]\s*(?=\d)", "-", text)
    text = re.sub(r"(?<!\d)(\d+):(\d+)-(\d+):(\d+)(?!\d)", r"\1 verse \2 to \3 verse \4", text)
    text = re.sub(r"(?<!\d)(\d+):(\d+)-(\d+)(?!\d)", r"\1 verses \2 to \3", text)
    text = re.sub(r"(?<!\d)(\d+):(\d+)\s*,\s*(\d+)(?!\d)", r"\1 verses \2 and \3", text)
    text = re.sub(r"(?<!\d)(\d+):(\d+)(?!\d)", r"\1 verse \2", text)
    text = re.sub(r"(?<=\d)-(?=\d)", " to ", text)
    return text


def cleanup_punct(text: str) -> str:
    text = re.sub(r"\s*--\s*", ", ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.;:?!])", r"\1", text)
    text = re.sub(r",([:;)])", r"\1", text)
    text = re.sub(r",\s*,+", ",", text)
    text = re.sub(r",\s*([.!?])", r"\1", text)
    text = re.sub(r"(?<!\.)\.\.(?!\.)", ".", text)
    text = re.sub(r",\s*$", ".", text)
    return text.strip()


def speak(text: str, warnings_out: set[str] | None = None) -> str:
    """Display typography -> speech. Written canon is never altered."""
    text = EMOJI_RE.sub("", text)
    text = strip_markdown(text)
    text = drop_foreign_script(text)
    text = fold_latin(text)
    text = re.sub(r"\bSts\.?\s+(?=[A-Z])", "Saints ", text)
    text = re.sub(r"\bSt\.?\s+(?=[A-Z])", "Saint ", text)
    text = re.sub(r"\bSt-(?=[A-Z])", "Saint ", text)
    text = re.sub(r"\bFr\.?\s+(?=[A-Z])", "Father ", text)
    text = re.sub(r"\b([A-Za-z][A-Za-z0-9]*(?:[ -][A-Z][A-Za-z0-9]*)?)\.(org|com|net|edu)\b", r"\1 dot \2", text)
    text = re.sub(r"\bvs\.", "versus", text)
    text = re.sub(r"\bcf\.", "compare", text)
    text = re.sub(r"\bc\.\s*(?=\d)", "circa ", text)
    text = re.sub(r"_{3,}", "blank", text)
    text = re.sub(r"\s*\u2192\s*", ", then ", text)
    text = re.sub(r"\s=\s", " is ", text)
    text = text.replace("&", " and ")
    text = re.sub(r"(?<=\w)\s*/\s*(?=\w)", " or ", text)
    text = spoken_refs(text)
    text = re.sub(r"\b(" + "|".join(re.escape(k) for k in ACRONYMS) + r")\b", lambda m: ACRONYMS[m.group(1)], text)
    text = text.replace("§", "section ")
    text = re.sub(
        r"\b([A-Z][a-z]+)\s+(II|III|IV|V|VI|VII|VIII|IX|XIV)\b(?!\s*[:.]?\s*\d)",
        lambda m: f"{m.group(1)} {ROMAN_ORD[m.group(2)]}",
        text,
    )
    text = re.sub(
        r"\b(" + ROMAN_TITLE_RE + r"(?:\s+[A-Z][a-z]+)?)\s+I\b(?!\s*[:.]?\s*\d)",
        r"\1 the First",
        text,
    )
    text = REF_PAREN_RE.sub(lambda m: f", {m.group(1).strip()},", text)
    text = re.sub(S1 + r"\s*[.,]?\s*\(([A-Z][^()\d]{2,50})\)\s*\.?\s*", lambda m: S1 + " " + m.group(1).strip() + ". ", text)
    text = re.sub(r"\s*\(([^()]{1,100})\)", r", \1,", text)
    text = re.sub(r"([?!])\.(?=\s|$)", r"\1", text)
    text = re.sub(r"([.!?])\s*,(?=\s|$)", r"\1", text)
    text = re.sub(r"\u2026", "...", text)
    text = re.sub(r"\s*[\u2014\u2013]\s*", ", ", text)

    def lower_caps(m: re.Match) -> str:
        tok = m.group(0)
        if tok == "LORD":
            return "Lord"
        if warnings_out is not None and tok not in ACRONYMS:
            warnings_out.add(f"unknown_all_caps:{tok}")
        return tok.lower()

    text = re.sub(r"\b[A-Z]{3,}\b", lower_caps, text)
    text = re.sub(r":\s+(?=[\u2018\u201c'\"" + S0 + "])", ", ", text)
    return cleanup_punct(text)


def numword(m: re.Match) -> str:
    return f"{m.group(1)} {num2words(int(m.group(2)))}"


def heading_speech(raw: str, warnings_out: set[str] | None = None) -> str:
    raw = re.sub(r"\s+[\u2014\u2013]\s+", ". ", raw)
    t = speak(raw, warnings_out)
    t = t.replace('"', "").replace("\u201c", "").replace("\u201d", "")
    t = re.sub(r"\s*\(([^()]*)\)", r", \1", t)
    m = re.match(r"^(\d+)\.\s+(.*)$", t)
    if m:
        t = f"{num2words(int(m.group(1))).capitalize()}. {m.group(2)}"
    t = re.sub(r"\b(Question|Story|Part|Step)\s+(\d+)\b", numword, t)
    t = re.sub(r"^((?:Question|Story|Part|Step) \w+),\s+", r"\1. ", t)
    t = re.sub(r":\s+(\S)", lambda mm: ". " + mm.group(1).upper(), t)
    t = re.sub(r",\s+(?=(?:(?:First|Second|Third)\s+)?[A-Z][a-z]+\s+\d)", ". ", t)
    t = re.sub(r"(\d),\s+(?=[A-Z])", r"\1. ", t)
    t = re.sub(r",\s+(verses?\s+\d)", lambda mm: ". " + mm.group(1).capitalize(), t)
    t = cleanup_punct(t)
    t = re.sub(r"([?!])\.(?=\s|$)", r"\1", t)
    return t if t and t[-1] in ".!?" else t + "."


def ensure_terminal(t: str) -> str:
    t = re.sub(r"[,;:\s]+$", "", t.strip())
    if not t:
        return t
    return t if re.search(r"[.!?][\"'\u201d\u2019]*$", t) else t + "."


def strip_outer_quotes(t: str) -> str:
    t = t.strip()
    while len(t) > 1 and t[0] in "\"\u201c'\u2018" and t[-1] in "\"\u201d'\u2019":
        inner = t[1:-1]
        if (t[0] == '"' and '"' in inner) or (t[0] == "\u201c" and ("\u201c" in inner or "\u201d" in inner)):
            break
        t = inner.strip()
    return t


def clean_narr(t: str) -> str:
    return re.sub(r"^[\s,;:.\"\u201c\u201d]+", "", t).strip()


def trim_ellipses(t: str) -> str:
    t = re.sub(r"^[\s.\u2026]+", "", t)
    t = re.sub(r"\s*(?:\.\.\.+|\u2026)\s*(?=['\"\u2019\u201d]*\s*$)", "", t)
    t = re.sub(r"(?<=[.!?])['\"\u2019\u201d]?\s*(?:\.\.\.+|\u2026)\s*", " ", t)
    t = re.sub(r"\s*(?:\.\.\.+|\u2026)\s*", ", ", t)
    return t.strip()


def narr_ellipsis(t: str) -> str:
    t = re.sub(r"\s*(?:\.\.\.+|\u2026)(?=[\"'\u201d\u2019]*\s*(?:$|[A-Z\u201c\"]))", ".", t)
    t = re.sub(r"([.!?])\s*,(?=\s|$)", r"\1", t)
    t = re.sub(r"\s*(?:\.\.\.+|\u2026)\s*", ", ", t)
    return re.sub(r"([.!?])\s*,\s+(?=[A-Z])", r"\1 ", t)


def words_n(t: str) -> int:
    return len(re.findall(r"[A-Za-z0-9\u2019'-]+", t))


def qualifies(core: str, tail_punct: str = "") -> bool:
    n = words_n(core)
    return n >= 6 or (n >= 4 and core[:1].isupper() and (core.rstrip("\"'\u201d\u2019").endswith((".", "!", "?")) or tail_punct in (".", "!", "?")))


def mark_scripture(raw: str, cfg: dict, stat: dict) -> str:
    text = raw
    for s in cfg.get("inline_raw", []):
        if s in text:
            text = text.replace(s, S0 + s + S1)
            stat["configured_inline"] = stat.get("configured_inline", 0) + text.count(S0 + s + S1)

    def ital(m: re.Match) -> str:
        inner, punct = m.group(2).strip(), m.group(3)
        if S0 in inner or S1 in inner:
            return m.group(0)
        if len(inner) > 1300 or re.search(CIT, inner):
            stat["runaway_italic_quote_skipped"] = stat.get("runaway_italic_quote_skipped", 0) + 1
            return m.group(0)
        core = trim_ellipses(inner)
        if re.match(r"^['\u2018].*['\u2019]$", core, re.S):
            core = core[1:-1].strip()
        if qualifies(core, punct):
            stat["italic_scripture"] = stat.get("italic_scripture", 0) + 1
            return S0 + core + (punct if punct in ".!?" else "") + S1
        return m.group(0)

    text = ITAL_Q.sub(ital, text)

    def plain(m: re.Match) -> str:
        core = trim_ellipses(m.group(2).strip())
        if qualifies(core):
            stat["cited_quote_scripture"] = stat.get("cited_quote_scripture", 0) + 1
            return S0 + core + S1 + m.group(4) + m.group(5)
        return m.group(0)

    if text.count('"') % 2 == 0 or "\u201c" in text:
        text = PLAIN_Q.sub(plain, text)
    return text


def split_marked(spoken: str, stat: dict, warnings_out: set[str] | None = None) -> list[tuple[str, str]]:
    parts: list[tuple[str, str]] = []
    pos = 0
    for m in re.finditer(S0 + r"(.*?)" + S1, spoken, re.S):
        pre = spoken[pos : m.start()]
        if clean_narr(pre) and re.search(r"[A-Za-z0-9]", pre):
            parts.append(("narration", clean_narr(pre)))
        parts.append(("scripture", m.group(1)))
        pos = m.end()
    tail = spoken[pos:]
    if clean_narr(tail) and re.search(r"[A-Za-z0-9]", tail):
        parts.append(("narration", clean_narr(tail)))
    out: list[tuple[str, str]] = []
    for k, (r, t) in enumerate(parts):
        if r == "scripture":
            t = ensure_terminal(re.sub(r"(?<=\w)-+(?=\W*$)", "", trim_ellipses(strip_outer_quotes(t))))
            if not re.search(r"[A-Za-z]", t):
                continue
        else:
            nxt = parts[k + 1][0] if k + 1 < len(parts) else None
            prv = parts[k - 1][0] if k else None
            if prv == "scripture" and t[:1] in "?!" and out and out[-1][0] == "scripture":
                out[-1] = ("scripture", re.sub(r"[.!?]+$", "", out[-1][1]) + t[0])
                t = clean_narr(t[1:])
                if not t:
                    continue
            ref_only = bool(
                re.fullmatch(
                    r"(?:(?:First|Second|Third)\s+)?[A-Z][A-Za-z]+(?:\s+[A-Z][a-z]+)?\s+\d+"
                    r"(?:\s+verses?\s+\d+(?:\s+(?:to|and)\s+\d+)?(?:\s+verses?\s+\d+)?)?[,.:;\s]*",
                    t,
                )
            )
            if ref_only:
                t = ensure_terminal(re.sub(r"[\s,:;]+$", "", t))
            else:
                if prv == "scripture":
                    t = re.sub(REF_START_RE.pattern.replace("(?:,\\s+|\\s*$)", r",\s+(?=[A-Z])"), lambda m: m.group(1) + ". ", t, count=1).strip()
                if nxt == "scripture":
                    t = re.sub(r"[\s.\"\u201c\u201d'\u2018\u2019]+$", "", t)
                    t = t if re.search(r"[,:;]$", t) else t + ","
                else:
                    t = re.sub(r",\s*$", ".", t)
                    t = re.sub(r":\s*$", ".", t)
                    t = ensure_terminal(t)
        out.append((r, t))
    return out


# --------------------------------------------------------------------------- source parsing
def split_frontmatter(src: str) -> tuple[dict, str]:
    if not src.startswith("---\n"):
        raise RuntimeError("no frontmatter")
    end = src.find("\n---\n", 4)
    if end < 0:
        raise RuntimeError("bad frontmatter")
    return yaml.safe_load(src[4:end]), src[end + 5 :]


def unescape_md(text: str) -> str:
    return re.sub(r"\\([\'\"\-.,:;!()\[\]])", r"\1", text)


def clean_body(body: str, cfg: dict) -> tuple[str, dict[str, Any]]:
    ex: dict[str, Any] = {
        "excluded_sections": [], "hr": 0, "image": 0, "caption": 0, "table_rows": 0,
        "presentation_link": 0, "footnote_definitions": 0, "skipped_lines": [],
    }
    skip = {s.strip() for s in cfg.get("skip_lines", [])}
    keep: list[str] = []
    skip_level = None
    for line in unescape_md(re.sub(r"^(\s*)\\-\s*", r"\1", body, flags=re.M)).splitlines():
        s = line.strip()
        h = re.match(r"^(#{1,6})\s+(.*?)\s*$", s)
        if h:
            lvl, title = len(h.group(1)), re.sub(r"[*_`]", "", h.group(2)).strip()
            if skip_level is not None and lvl <= skip_level:
                skip_level = None
            if skip_level is None and EXCLUDE_HEADING_RE.match(re.sub(r"\s*[\U0001F000-\U0001FAFF]+\s*$", "", title)):
                skip_level = lvl
                ex["excluded_sections"].append(title)
                continue
        if skip_level is not None:
            continue
        if s in skip:
            ex["skipped_lines"].append(s)
        elif s == "---":
            ex["hr"] += 1
        elif re.match(r"^!\[", s):
            ex["image"] += 1
        elif s.lower().startswith("<small"):
            ex["caption"] += 1
        elif s.startswith("|"):
            ex["table_rows"] += 1
            keep.append("\u0003TABLE")
        elif re.match(r"^>\s*\U0001F4CE", s):
            ex["presentation_link"] += 1
        elif re.match(r"^\[\^[^\]]+\]:", s):
            ex["footnote_definitions"] += 1
        else:
            keep.append(line)
    return "\n".join(keep), ex


def parse_elements(text: str) -> list[tuple]:
    elems: list[tuple] = []
    for raw in re.split(r"\n\s*\n", text):
        lines = [l for l in raw.splitlines() if l.strip()]
        i = 0
        while i < len(lines):
            s = lines[i].strip()
            h = re.match(r"^(#{1,6})\s+(.*)$", s)
            if s == "\u0003TABLE":
                elems.append(("table",))
                i += 1
            elif h:
                elems.append(("heading", len(h.group(1)), h.group(2)))
                i += 1
            elif s.startswith(">"):
                q = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    q.append(re.sub(r"^\s*>\s?", "", lines[i]).strip())
                    i += 1
                c_match = CALLOUT_RE.match(q[0]) if q else None
                if c_match:
                    elems.append(("callout", c_match.group(1), c_match.group(2).strip(), parse_elements("\n".join(x if x else "" for x in q[1:]))))
                else:
                    elems.append(("quote", [x for x in q if x]))
            elif LIST_RE.match(lines[i]):
                items: list[str] = []
                while i < len(lines) and (LIST_RE.match(lines[i]) or (items and not lines[i].strip().startswith((">", "#")))):
                    mm = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", lines[i])
                    if mm and LIST_RE.match(lines[i]):
                        items.append(mm.group(1).strip())
                    else:
                        items[-1] += " " + lines[i].strip()
                    i += 1
                elems.append(("list", items))
            else:
                para = []
                while i < len(lines):
                    s2 = lines[i].strip()
                    if s2 == "\u0003TABLE" or re.match(r"^#{1,6}\s+", s2) or s2.startswith(">") or LIST_RE.match(lines[i]):
                        break
                    para.append(s2)
                    i += 1
                elems.append(("para", para))
    return elems


def make_view(src: str, cfg: dict) -> str:
    fm, body = split_frontmatter(src)
    fm_end = src.find("\n---\n", 4) + 5
    head = src[:fm_end]
    fm_title_norm = re.sub(r"\W+", "", heading_speech(fm["title"]).lower())
    skip = {s.strip() for s in cfg.get("skip_lines", [])}
    keep: list[str] = []
    skip_level = None
    first_heading = True
    pending_heading: list[str] | None = None
    saw_table = False
    saw_body = False

    def flush_heading() -> None:
        nonlocal pending_heading, saw_table, saw_body
        if pending_heading is not None:
            if saw_body or not saw_table:
                keep.extend(pending_heading)
            pending_heading = None
        saw_table = False
        saw_body = False

    for line in body.splitlines():
        s = line.strip()
        h = re.match(r"^(#{1,6})\s+(.*?)\s*$", s)
        if h:
            lvl, title = len(h.group(1)), re.sub(r"[*_`]", "", h.group(2)).strip()
            if skip_level is not None and lvl <= skip_level:
                skip_level = None
            if skip_level is None and EXCLUDE_HEADING_RE.match(re.sub(r"\s*[\U0001F000-\U0001FAFF]+\s*$", "", title)):
                flush_heading()
                skip_level = lvl
                continue
        if skip_level is not None:
            continue
        if h:
            lvl, raw_title = len(h.group(1)), h.group(2)
            t_norm = re.sub(r"\W+", "", heading_speech(raw_title).lower())
            if lvl == 1 and first_heading and t_norm in fm_title_norm:
                first_heading = False
                continue
            first_heading = False
            flush_heading()
            pending_heading = [line]
            continue
        if re.match(r"^>\s*\U0001F4CE", s) or s.lower().startswith("<small") or s in skip:
            continue
        if s == "---" or re.match(r"^!\[", s) or re.fullmatch(r">\s*(?:\.\.\.|…)", s):
            continue
        if s.startswith("|"):
            saw_table = True
            continue
        if re.match(r"^\[\^[^\]]+\]:", s):
            continue
        line = re.sub(r"^(\s*>\s*)\[!\w+\]\s*", r"\1", line)
        line = re.sub(r"\(\s*\*?" + GREEK_RUN + r"\*?\s*\)", "", line)
        if s:
            saw_body = True
        if pending_heading is not None:
            pending_heading.append(line)
        else:
            keep.append(line)
    flush_heading()
    return head + "\n".join(keep) + "\n"


def lead_text(raw: str, warnings_out: set[str] | None = None) -> str:
    t = re.sub(r"[.:]+$", "", heading_speech(raw, warnings_out)).strip()
    return t if t[-1:] in "?!" else t + "."


def prepare_events(ctx: c.RunContext, stem: str, src: str, cfg: dict) -> tuple[list[dict], str, dict]:
    fm, body = split_frontmatter(src)
    body, excl = clean_body(body, cfg)
    meta = ctx.freeze[stem]
    warnings_out: set[str] = set()
    sblocks = [speak(x, warnings_out) for x in cfg.get("scripture_blocks", [])]
    ev: list[dict] = []
    st: dict[str, Any] = {
        "headings": 0, "paragraphs": 0, "scripture_blocks": 0, "patristic_or_commentary_blocks": 0,
        "inline_scripture": 0, "list_items": 0, "callouts": 0, "ref_verse_pairs": 0,
        "exclusions": excl, "dropped_empty_headings": [], "scripture_segments": [], "warnings": [],
    }
    title = heading_speech(fm["title"], warnings_out)
    ev.append({"kind": "silence", "seconds": P_LEAD_IN, "reason": "lead-in"})
    opening = f"{meta['series_spoken']}. {title}" if meta.get("series_spoken") else title
    ev.append({"kind": "speech", "role": "narration", "text": opening})

    def add_speech(role: str, text: str, ctx_txt: str = "") -> None:
        if role == "narration":
            text = narr_ellipsis(text)
            text = re.sub(r",\s*([.!?])", r"\1", text)
            text = re.sub(r"^([a-z])", lambda m: m.group(1).upper(), text)
        ev.append({"kind": "speech", "role": role, "text": text})
        if role == "scripture":
            st["scripture_segments"].append({"text": text[:160], "context": ctx_txt[-60:]})

    def add_split(raw: str) -> None:
        marked = mark_scripture(raw, cfg, st)
        for i, (role, txt) in enumerate(split_marked(speak(marked, warnings_out), st, warnings_out)):
            if i:
                ev.append({"kind": "silence", "seconds": P_SWITCH, "reason": "voice-switch"})
            if role == "scripture":
                st["inline_scripture"] += 1
            add_speech(role, txt, " ".join(e["text"] for e in ev[-3:] if e["kind"] == "speech"))

    section = ""
    first_heading = True
    heading_ev_start: int | None = None
    section_omitted = False

    def close_section() -> None:
        nonlocal heading_ev_start, section_omitted
        if heading_ev_start is not None and section_omitted and not any(e["kind"] == "speech" for e in ev[heading_ev_start + 1 :]):
            st["dropped_empty_headings"].append(ev[heading_ev_start + 1]["text"])
            del ev[heading_ev_start : heading_ev_start + 2]
            st["headings"] -= 1
        heading_ev_start, section_omitted = None, False

    def handle(elems: list[tuple]) -> None:
        nonlocal section, first_heading, heading_ev_start, section_omitted
        pending_ref: str | None = None
        for el in elems:
            kind = el[0]
            if kind == "table":
                section_omitted = True
                continue
            if kind == "heading":
                close_section()
                t = heading_speech(el[2], warnings_out)
                if el[1] == 1 and first_heading and re.sub(r"\W+", "", t.lower()) in re.sub(r"\W+", "", title.lower()):
                    first_heading = False
                    st["headings"] += 1
                    continue
                first_heading = False
                section = el[2]
                heading_ev_start = len(ev)
                ev.append({"kind": "silence", "seconds": P_HEADING, "reason": "heading"})
                add_speech("narration", t)
                st["headings"] += 1
            elif kind == "callout":
                st["callouts"] += 1
                ctitle = el[2]
                if ctitle and not re.search(r"(?i)^(gems|quote)", ctitle):
                    ev.append({"kind": "silence", "seconds": P_PARAGRAPH + 0.1, "reason": "callout-title"})
                    add_speech("narration", lead_text(ctitle, warnings_out))
                handle(el[3])
            elif kind == "quote":
                q = list(el[1])
                attrib = None
                m = re.match(r"^[\u2014\u2013-]\s*(.+)$", q[-1]) if q else None
                if m:
                    attrib = m.group(1).strip()
                    q = q[:-1]
                raw_q = re.sub(r"(?:\[\^[^\]]+\])+\s*$", "", " ".join(q)).strip()
                quote_cit = r"(?:" + CIT + r"|\(\s*(?:LXX\s+)?\d+[:\d\s\u2013\-,;A-Za-z]*\))"
                trailing = re.search(r"\s*(" + quote_cit + r")\s*$", raw_q)
                has_sup = bool(re.search(r"<sup>\s*\d+\s*</sup>", raw_q))
                ref_text = None
                if trailing and not attrib:
                    ref_text = trailing.group(1).strip("() ")
                    raw_q = raw_q[: trailing.start()]
                spoken = speak(raw_q, warnings_out)
                if not spoken:
                    continue
                is_ref = bool(attrib and ATTRIB_REF_RE.match(attrib))
                is_scripture = is_ref or bool(ref_text) or has_sup or (
                    attrib is None
                    and any(spoken.startswith(strip_outer_quotes(s)) or strip_outer_quotes(spoken).startswith(strip_outer_quotes(s)) for s in sblocks)
                )
                ev.append({"kind": "silence", "seconds": P_PARAGRAPH, "reason": "paragraph"})
                if is_scripture:
                    add_speech("scripture", ensure_terminal(trim_ellipses(strip_outer_quotes(spoken))), "blockquote")
                    st["scripture_blocks"] += 1
                    tail_ref = attrib or ref_text
                    if tail_ref:
                        ev.append({"kind": "silence", "seconds": P_REF, "reason": "reference"})
                        add_speech("narration", ensure_terminal(speak(tail_ref, warnings_out)))
                else:
                    if attrib is None and not has_sup and not ref_text:
                        warnings_out.add(f"unattributed_blockquote:{spoken[:45]}")
                    add_speech("narration", ensure_terminal(strip_outer_quotes(spoken)))
                    st["patristic_or_commentary_blocks"] += 1
                    if attrib:
                        ev.append({"kind": "silence", "seconds": P_REF, "reason": "attribution"})
                        add_speech("narration", ensure_terminal(speak(attrib, warnings_out)))
                st["paragraphs"] += 1
            elif kind == "list":
                pause = P_REFLECT_LIST if REFLECT_SECTION_RE.search(section) else P_LIST
                for it in el[1]:
                    if speak(it, warnings_out):
                        ev.append({"kind": "silence", "seconds": pause, "reason": "list-item"})
                        add_split(it)
                        st["list_items"] += 1
            else:
                lines = el[1]
                joined = " ".join(lines).strip()
                if cfg.get("ref_scripture") and REF_LINE_RE.match(re.sub(r"[*_]", "", joined).strip()):
                    pending_ref = re.sub(r"[*_]", "", joined).strip()
                    ev.append({"kind": "silence", "seconds": P_PARAGRAPH + 0.1, "reason": "reference-line"})
                    add_speech("narration", ensure_terminal(speak(pending_ref, warnings_out)))
                    continue
                if cfg.get("ref_scripture") and pending_ref:
                    ev.append({"kind": "silence", "seconds": P_REF, "reason": "reference"})
                    add_speech("scripture", ensure_terminal(trim_ellipses(speak(joined, warnings_out))), pending_ref)
                    st["ref_verse_pairs"] += 1
                    pending_ref = None
                    continue
                if len(lines) >= 2 and re.match(r"^\*\*[^*]+\*\*$", lines[0]):
                    ev.append({"kind": "silence", "seconds": P_PARAGRAPH + 0.1, "reason": "lead"})
                    add_speech("narration", lead_text(lines[0], warnings_out))
                    lines = lines[1:]
                raw = " ".join(lines)
                if not speak(raw, warnings_out):
                    continue
                ev.append({"kind": "silence", "seconds": P_PARAGRAPH, "reason": "paragraph"})
                add_split(raw)
                st["paragraphs"] += 1

    handle(parse_elements(body))
    close_section()
    ev.append({"kind": "silence", "seconds": P_TAIL, "reason": "tail"})

    out: list[dict] = []
    for e in ev:
        if e["kind"] == "speech" and len(e["text"]) > MAX_CHARS:
            sents = re.split(r"(?<=[.!?])\s+", e["text"])
            cur = ""
            for s in sents:
                if cur and len(cur) + 1 + len(s) > MAX_CHARS:
                    out.append({**e, "text": cur})
                    cur = s
                else:
                    cur = (cur + " " + s).strip()
            out.append({**e, "text": cur})
        else:
            out.append(e)
    ev = out
    for e in ev:
        if e["kind"] == "speech":
            t = e["text"]
            if len(t) > MAX_CHARS:
                raise RuntimeError(f"event too long: {len(t)}")
            if re.search(r"\d+:\d+", t):
                raise RuntimeError(f"unspoken scripture colon: {t[:80]}")
            if re.search(r"[*_#\[\]|<>\u2014\u2013\u0001\u0002\u0003\u2192]|" + GREEK_OR_COPTIC, t):
                raise RuntimeError(f"markup/dash/foreign script residue in spoken text: {t[:100]!r}")
            if re.search(r"\b[A-Z]{3,}\b", t):
                raise RuntimeError(f"all-caps word in spoken text: {t[:100]!r}")
            if re.search(r"(?i)https?:|www\.|\.com\b|\.org\b", t):
                raise RuntimeError(f"url residue: {t[:100]!r}")
            if re.search(r"\bvv?\.\s*\d", t):
                raise RuntimeError(f"abbreviated verse locator in spoken text: {t[:100]!r}")
            if EMOJI_RE.search(t):
                raise RuntimeError(f"decorative symbol residue in spoken text: {t[:100]!r}")
            if not re.search(r"[A-Za-z]", t):
                raise RuntimeError(f"empty spoken event: {t!r}")
            if re.search(r"\bshew(?:ed|ing|s)?\b", t, re.I):
                warnings_out.add("archaic_shew_form")
            bad_non_ascii = sorted({ch for ch in t if ord(ch) > 127 and ch not in "\u2018\u2019\u201c\u201d\u2026\u00a0"})
            if bad_non_ascii:
                warnings_out.add("non_ascii_spoken:" + "".join(bad_non_ascii))
    for idx, e in enumerate(ev):
        if e["kind"] == "speech":
            nxt_is_switch = idx + 1 < len(ev) and ev[idx + 1].get("reason") == "voice-switch"
            if e["role"] == "narration" and nxt_is_switch and re.search(r"[\"\u201c\u201d'\u2018\u2019]\s*$", e["text"]):
                raise RuntimeError(f"stray quote at narration voice-switch edge: {e['text'][-40:]!r}")
    routed = " ".join(e["text"] for e in ev if e.get("role") == "scripture")
    st["unused_inline_raw"] = [q for q in cfg.get("inline_raw", []) if q not in src.replace("\r\n", "\n")]
    st["unused_scripture_blocks"] = [q for q in sblocks if strip_outer_quotes(q) not in routed]
    st["warnings"] = sorted(warnings_out)
    lines_out = []
    for e in ev:
        if e["kind"] == "silence":
            if e["seconds"] >= 1:
                lines_out.append(f"[SILENCE {e['seconds']:.1f}s: {e['reason']}]")
            continue
        lab = "SCRIPTURE (Henry, en-GB)" if e["role"] == "scripture" else "NARRATOR (ara)"
        lines_out.append(f"[{lab}] {e['text']}")
    return ev, "\n\n".join(lines_out) + "\n", st


# --------------------------------------------------------------------------- freeze + prepare + assemble
def freeze_notes(
    ctx: c.RunContext,
    note_paths: list[Path],
    out_dir: Path | None = None,
    archive_run: str | None = None,
    series_override: str | None = None,
    series_spoken_override: str | None = None,
) -> dict[str, Any]:
    ctx.root.mkdir(parents=True, exist_ok=True)
    ctx.src_snap.mkdir(parents=True, exist_ok=True)
    if out_dir is not None:
        ctx.out_dir = out_dir
    if archive_run is not None:
        ctx.archive_run = archive_run
    if not ctx.routing_path.exists():
        ctx.routing_path.write_text("{}\n", encoding="utf-8")
    existing = ctx.freeze
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    for note in note_paths:
        raw = note.read_bytes()
        fm, _ = split_frontmatter(raw.decode("utf-8").replace("\r\n", "\n"))
        stem = note.stem
        (ctx.src_snap / f"{stem}.md").write_bytes(raw)
        is_standalone = (
            not series_override
            and not fm.get("series")
            and (str(fm.get("category") or "").lower() == "standalone" or note.parent.name.lower() == "standalone")
        )
        if is_standalone:
            ser = ""
            ser_spoken = ""
        else:
            ser = series_override or str(fm.get("series") or note.parent.name)
            ser_spoken = series_spoken_override if series_spoken_override is not None else str(fm.get("series_spoken") or ser.replace("-", " ").title())
        existing[stem] = {
            "stem": stem,
            "path": str(note.resolve()),
            "audio_dir": str((note.parent / "audio").resolve()),
            "series": ser,
            "series_spoken": ser_spoken,
            "series_order": str(fm.get("series_order") or ""),
            "sha256": c.sha_b(raw),
            "bytes": len(raw),
            "frozen_at": now,
        }
    ctx.freeze_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rc = {
        "out_dir": str(out_dir or ctx.out_dir),
        "archive_run": archive_run or ctx.archive_run,
        "expected_lessons": len(existing),
        "canonical_installed_in": ctx.canonical_installed_in,
    }
    ctx.run_config_path.write_text(json.dumps(rc, indent=2) + "\n", encoding="utf-8")
    return {"frozen": len(note_paths), "total": len(existing), "workspace": str(ctx.root), **rc}


def prepare(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    p = ctx.paths(stem)
    cfg = ctx.routing(stem)
    ctx.out_dir.mkdir(parents=True, exist_ok=True)
    p["work"].mkdir(parents=True, exist_ok=True)
    p["view"].parent.mkdir(parents=True, exist_ok=True)
    data = p["snap"].read_bytes()
    if c.sha_b(data) != ctx.freeze[stem]["sha256"]:
        raise RuntimeError(f"frozen snapshot hash mismatch for {stem}")
    src = data.decode("utf-8").replace("\r\n", "\n")
    ev, transcript, st = prepare_events(ctx, stem, src, cfg)
    applied: list[dict[str, Any]] = []
    for i, e in enumerate(ev):
        if e["kind"] != "speech":
            continue
        t = e["text"]
        for edit in cfg.get("synth_edits", []):
            hits = [{"offset": m.start(), "written": m.group(0)} for m in re.finditer(edit["find"], t)]
            if hits:
                applied.append({"event": i, "role": e["role"], "find": edit["find"], "replace": edit["replace"], "occurrences": hits})
                t = re.sub(edit["find"], edit["replace"], t)
        if t != e["text"]:
            e["synth_text"] = t
    words = len(re.findall(r"\b[\w\u2019'-]+\b", " ".join(e["text"] for e in ev if e["kind"] == "speech")))
    for marker in ("http://", "https://", "![", "[^", "[[", "Presentation:", "\U0001F4CE", "Teaching guide", "Source:"):
        if marker in transcript:
            raise RuntimeError(f"narration leakage: {marker}")
    view_txt = make_view(src, cfg)
    mnv = c.load_vtt_builder()
    units = mnv.extract_written_units(view_txt)
    p["transcript"].write_text(transcript, encoding="utf-8")
    p["view"].write_text(view_txt, encoding="utf-8")
    st["vtt_preview_units"] = len(units)
    st["vtt_preview_sentences"] = sum(len(u["sentences"]) for u in units)
    rc = {r: sum(len(e["text"]) for e in ev if e.get("role") == r) for r in ("narration", "scripture")}
    rs = {r: sum(1 for e in ev if e.get("role") == r) for r in ("narration", "scripture")}
    man = {
        "stem": stem,
        "series": ctx.freeze[stem]["series"],
        "source_snapshot": str(p["snap"]),
        "source_sha256": c.sha_b(data),
        "view": str(p["view"]),
        "view_sha256": c.sha_f(p["view"]),
        "transcript_sha256": c.sha_b(transcript.encode()),
        "events": ev,
        "narration_words": words,
        "speech_characters": sum(rc.values()),
        "role_characters": rc,
        "role_segments": rs,
        "narrator_voice": c.NARRATOR_VOICE,
        "scripture_voice": c.SCRIPTURE_VOICE,
        "routing_config": cfg,
        "synth_edits_applied": applied,
        **st,
    }
    p["manifest"].write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    return {k: v for k, v in man.items() if k not in ("events", "scripture_segments", "routing_config")}


# --------------------------------------------------------------------------- PCM assembly
def rms10(x: np.ndarray) -> np.ndarray:
    n = c.SR // 100
    k = len(x) // n
    return np.sqrt((x[: k * n].reshape(k, n).astype(np.float64) ** 2).mean(axis=1)) / 32768.0


def safe_debreath(x: np.ndarray) -> tuple[np.ndarray, dict]:
    r = rms10(x)
    on = next((i for i in range(0, len(r) - 2) if r[i : i + 3].min() >= 0.035), None)
    if on is None or on < 12:
        return x, {"changed": False, "reason": "no leading region"}
    lead = r[:on]
    first = next((i for i, v in enumerate(lead) if v >= 0.004), None)
    if first is None:
        return x, {"changed": False, "reason": "silent lead"}
    gap_end = None
    i = first
    while i < on:
        if lead[i] < 0.0025:
            j = i
            while j < on and lead[j] < 0.0025:
                j += 1
            if j - i >= 4 and i > first:
                gap_end = (i, j)
            i = j
        else:
            i += 1
    if gap_end is None:
        return x, {"changed": False, "reason": "no separating gap (ambiguous onset; untouched)", "first_ms": first * 10, "onset_ms": on * 10}
    breath = lead[first : gap_end[0]]
    if len(breath) < 10 or breath.max() >= 0.035:
        return x, {"changed": False, "reason": "region not breath-like", "first_ms": first * 10, "onset_ms": on * 10}
    y = x.copy()
    y[first * (c.SR // 100) : gap_end[0] * (c.SR // 100)] = 0
    return y, {"changed": True, "breath_ms": (gap_end[0] - first) * 10, "start_ms": first * 10, "end_ms": gap_end[0] * 10, "onset_ms": on * 10}


def wav_write(path: Path, x: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(c.SR)
        w.writeframes(x.astype(np.int16).tobytes())


def lufs_of(x: np.ndarray, tmp: Path) -> float:
    wav_write(tmp, x)
    return c.ebur128_summary(tmp)["integrated_lufs"]


def _loudnorm_pass(pre: Path, final_mp3: Path, target_tp: float) -> dict[str, float]:
    r = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(pre), "-af", f"loudnorm=I={TARGET_LUFS}:TP={target_tp}:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    js = json.loads(r.stderr[r.stderr.rfind("{") : r.stderr.rfind("}") + 1])
    af = (
        f"loudnorm=I={TARGET_LUFS}:TP={target_tp}:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
        f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(pre), "-af", af, "-ar", str(c.SR), "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "128k", str(final_mp3)])
    return c.ebur128_summary(final_mp3)


def assemble(ctx: c.RunContext, stem: str, debreath: str = "safe") -> dict[str, Any]:
    with c.stem_lock(ctx.root, f"assemble-{stem}"):
        p = ctx.paths(stem)
        man = json.loads(p["manifest"].read_text())
        if c.sha_f(p["snap"]) != man["source_sha256"]:
            raise RuntimeError("source snapshot changed after staging")
        work = p["work"]
        work.mkdir(exist_ok=True)
        frags: dict[int, np.ndarray] = {}
        deb_info: dict[int, dict] = {}
        for i, e in enumerate(man["events"]):
            if e["kind"] != "speech":
                continue
            _v, _l, raw = c.cache_path(ctx.root, e)
            x = c.read_pcm_i16(raw)
            if debreath == "safe":
                x, info = safe_debreath(x)
                deb_info[i] = info
            frags[i] = x
        by_role: dict[str, list[np.ndarray]] = {"narration": [], "scripture": []}
        for i, e in enumerate(man["events"]):
            if e["kind"] == "speech":
                by_role[e["role"]].append(frags[i])
        meas: dict[str, float] = {}
        tmp = work / "lufs-probe.wav"
        for role, fl in by_role.items():
            if fl:
                meas[role] = lufs_of(np.concatenate(fl), tmp)
        tmp.unlink(missing_ok=True)
        gain_db = {"narration": 0.0, "scripture": 0.0}
        if "scripture" in meas and "narration" in meas:
            gain_db["scripture"] = max(-6.0, min(6.0, meas["narration"] - meas["scripture"]))
        seq: list[np.ndarray] = []
        for i, e in enumerate(man["events"]):
            if e["kind"] == "silence":
                seq.append(np.zeros(int(round(float(e["seconds"]) * c.SR)), dtype=np.int16))
            else:
                gain = 10 ** (gain_db[e["role"]] / 20.0)
                seq.append(np.clip(frags[i].astype(np.float64) * gain, -32768, 32767).astype(np.int16))
        pre = work / "pre-master.wav"
        wav_write(pre, np.concatenate(seq))

        cfg = ctx.routing(stem)
        explicit_tp = "master_tp" in cfg
        tp_candidates = [float(cfg["master_tp"])] if explicit_tp else [-1.5, -2.5, -3.0]
        chosen_tp = tp_candidates[-1]
        eb: dict[str, float] = {}
        for idx_tp, tp_val in enumerate(tp_candidates):
            eb = _loudnorm_pass(pre, p["final"], tp_val)
            chosen_tp = tp_val
            if eb["peak_dbfs"] <= -1.0 or idx_tp == len(tp_candidates) - 1:
                break
        pre.unlink(missing_ok=True)

        fi = c.probe(p["final"])
        dur = float(fi["duration"])
        if not MIN_DURATION <= dur <= MAX_DURATION:
            raise RuntimeError(f"unexpected duration {dur}")
        if not c.decode_clean(p["final"]):
            raise RuntimeError(f"ffmpeg decode failed on {p['final']}")
        changed = [i for i, d in deb_info.items() if d.get("changed")]
        fz = ctx.freeze[stem]
        meta = {
            "provider": "xai-grok-tts",
            "credential_provider": "xai-oauth",
            "endpoint": "https://api.x.ai/v1/tts",
            "series": fz["series"],
            "series_order_frontmatter": fz["series_order"],
            "lesson_number_announced": False,
            "lesson_number_note": "lesson numbers are not spoken; the series order can be announced later only by re-assembling.",
            "source": fz["path"],
            "source_sha256": man["source_sha256"],
            "retained_written_view": str(p["view"]),
            "retained_written_view_sha256": man["view_sha256"],
            "transcript": str(p["transcript"]),
            "transcript_sha256": man["transcript_sha256"],
            "narrator_voice": c.NARRATOR_VOICE,
            "narrator_language": c.NARRATOR_LANG,
            "scripture_voice": c.SCRIPTURE_VOICE,
            "scripture_language": c.SCRIPTURE_LANG,
            "scripture_routing_policy": "Scripture blockquotes, source-marked complete Scripture quotations and listed quoted Scripture words use Henry en-GB; patristic quotations, commentary, headings and references use Ara.",
            "role_segments": man["role_segments"],
            "role_characters": man["role_characters"],
            "speech_characters": man["speech_characters"],
            "estimated_cost_usd": round(man["speech_characters"] * 15 / 1_000_000, 4),
            "pricing_basis": "input characters x $15 / 1M API-rate equivalent (route is xai-oauth subscription quota; no provider receipt)",
            "heading_pauses_seconds": P_HEADING,
            "paragraph_pauses_seconds": P_PARAGRAPH,
            "reflection_list_pause_seconds": P_REFLECT_LIST,
            "music": None,
            "mix_applied": False,
            "role_loudness_lufs_before": {k: round(v, 2) for k, v in meas.items()},
            "scripture_gain_db": round(gain_db["scripture"], 2),
            "master_loudness_target_lufs": TARGET_LUFS,
            "master_tp_target_db": chosen_tp,
            "measured_lufs": eb.get("integrated_lufs"),
            "measured_peak_dbfs": eb.get("peak_dbfs"),
            "debreath_mode": debreath,
            "debreath_fragments_changed": len(changed),
            "debreath_policy": "leading inhale silenced only when separated from the first word by a true gap; ambiguous onsets untouched",
            "spoken_refs_applied": True,
            "synth_edits_applied": man.get("synth_edits_applied", []),
            "written_text_preserved": True,
            "pcm_pipeline": "decode once, process in PCM, single MP3 encode",
            "final_path": str(p["final"]),
            "duration_seconds": round(dur, 3),
            "duration": f"{int(dur)//60}:{int(dur)%60:02d}",
            "bytes": int(fi["size"]),
            "sha256": c.sha_f(p["final"]),
            "manifest": str(p["manifest"]),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        p["meta"].write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        (work / "debreath-report.json").write_text(json.dumps({str(k): v for k, v in deb_info.items()}, indent=1))
        print(
            json.dumps(
                {
                    "ok": True,
                    "stem": stem,
                    "duration": meta["duration"],
                    "bytes": meta["bytes"],
                    "chars": meta["speech_characters"],
                    "debreath_changed": len(changed),
                    "gain_db": meta["scripture_gain_db"],
                    "tp_target": chosen_tp,
                    "peak_dbfs": meta["measured_peak_dbfs"],
                }
            ),
            flush=True,
        )
        return meta


def verify(ctx: c.RunContext, stem: str) -> bool:
    p = ctx.paths(stem)
    m = json.loads(p["meta"].read_text())
    man = json.loads(p["manifest"].read_text())
    checks = {
        "final_exists": p["final"].exists() and p["final"].stat().st_size > 0,
        "final_hash": c.sha_f(p["final"]) == m["sha256"],
        "source_snapshot_unchanged": c.sha_f(p["snap"]) == m["source_sha256"] == ctx.freeze[stem]["sha256"],
        "transcript_hash": c.sha_b(p["transcript"].read_bytes()) == m["transcript_sha256"],
        "no_music": m["music"] is None,
        "duration_ok": MIN_DURATION <= float(c.probe(p["final"])["duration"]) <= MAX_DURATION,
        "no_colon_refs": not re.search(r"\d+:\d+", p["transcript"].read_text()),
        "all_inline_routed": not man.get("unused_inline_raw") and not man.get("unused_scripture_blocks"),
    }
    print(json.dumps({"stem": stem, "checks": checks}), flush=True)
    return all(checks.values())


def main() -> None:
    ap = argparse.ArgumentParser()
    c.add_workspace_arg(ap)
    ap.add_argument("action", choices=["freeze", "prepare", "assemble", "verify"])
    ap.add_argument("--stem")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--debreath", default="safe", choices=["safe", "none"])
    ap.add_argument("--notes", nargs="*", help="Note paths for freeze")
    ap.add_argument("--glob", help="Glob pattern of notes for freeze")
    ap.add_argument("--out-dir", help="Output audio directory for run-config.json")
    ap.add_argument("--archive-run", help="Archive folder name for run-config.json")
    ap.add_argument("--series", help="Override series name in freeze")
    ap.add_argument("--series-spoken", help="Override series_spoken prefix in freeze")
    a = ap.parse_args()

    ctx = c.load_context(a.workspace)
    if a.action == "freeze":
        notes = [Path(x) for x in (a.notes or [])]
        if a.glob:
            notes.extend(Path(x) for x in sorted(glob_mod.glob(a.glob)))
        if not notes:
            raise SystemExit("freeze requires --notes or --glob")
        out_p = Path(a.out_dir).expanduser() if a.out_dir else None
        print(json.dumps(freeze_notes(ctx, notes, out_p, a.archive_run, a.series, a.series_spoken), ensure_ascii=False))
        return

    stems = list(ctx.freeze) if a.all else ([a.stem] if a.stem else [])
    if not stems:
        raise SystemExit("pass --all or --stem <stem>")

    if a.action == "assemble" and len(stems) > 1 and a.workers > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
            list(ex.map(lambda st: assemble(ctx, st, a.debreath), stems))
        return
    if a.action == "verify" and len(stems) > 1 and a.workers > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
            results = list(ex.map(lambda st: (st, verify(ctx, st)), stems))
        for st, ok in results:
            if not ok:
                raise SystemExit(f"verification failed: {st}")
        return

    for s in stems:
        if a.action == "prepare":
            print(json.dumps({"stem": s, **prepare(ctx, s)}, ensure_ascii=False))
        elif a.action == "assemble":
            assemble(ctx, s, a.debreath)
        else:
            if not verify(ctx, s):
                raise SystemExit(f"verification failed: {s}")


if __name__ == "__main__":
    main()
