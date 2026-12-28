#!/usr/bin/env python3
"""Build a sentence-timed WebVTT for a finished Bible-study narration.

The recognizer supplies times only. Cue text is the written sentence, with
Markdown, links, HTML, and footnote markers removed, and with Greek script
the staging does not speak left out. Spoken rewrites (Saint, "verse", colons
turned into periods) stay out of the cue text.

Assembly record (JSON):

{
  "narration_offset_seconds": 0.0,
  "paragraphs": [
    {
      "pause_after_seconds": 1.0,
      "fragments": [
        {"path": "/abs/chunk.mp3", "pause_after_seconds": 0.0, "tempo": 1.0}
      ]
    }
  ]
}

`tempo` is an ffmpeg atempo factor applied after the probed file. Leave it at
1.0 when TTS speed is already baked into the saved fragment. A pause on a
fragment sits inside a multi-chunk paragraph window. A pause on the paragraph
sits between windows. The timeline is checked against the final MP3. If the
planned pauses are not in the audio, they are dropped and reported. If no
reconstruction lands within 0.5 s, the whole final MP3 is one window.
"""
from __future__ import annotations

import argparse
import bisect
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

GREEK_RE = r"[\u0370-\u03ff\u1f00-\u1fff]+"
TERMINAL_HEADING_RE = re.compile(
    r"(?i)^#{1,6}\s*(?:"
    r"sources|source notes|sources and further reading|references|bibliography|"
    r"works cited|further reading|teaching notes|teacher's notes|reference terms / glossary|"
    r"translation and source notes"
    r")\s*$"
)
ABBREVIATIONS = {
    "st", "sts", "cf", "v", "vv", "e.g", "i.e", "dr", "mr", "mrs", "ms", "fr", "vs",
    "etc", "vol", "no", "pp", "fig", "sr", "jr",
}
EQUIVALENT = {frozenset(("st", "saint")), frozenset(("sts", "saints")), frozenset(("2", "second")), frozenset(("2", "two")), frozenset(("2", "2nd"))}
ALIGN_MIN = 0.85  # Retained source/staging coverage; do not lower for timing tolerance.
TIMING_ALIGNMENT_MIN = 0.70  # Partial word anchors survive proper-name/transliteration variants.
SPOT_MIN = 0.70
TIMELINE_TOLERANCE = 0.5
LAST_CUE_TOLERANCE = 1.5
MAX_VTT_BYTES = 5 * 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "json", str(path),
        ],
        text=True,
    )
    return float(json.loads(out)["format"]["duration"])


def tokens(text: str) -> list[str]:
    """Alignable tokens. Apostrophes stay inside the word so Letter's matches spoken letters."""
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    folded = folded.replace("'", "").replace("\u2019", "").replace("\u2018", "")
    return re.findall(r"[a-z0-9]+", folded.lower())


def equivalent(left: str, right: str) -> bool:
    return left == right or frozenset((left, right)) in EQUIVALENT


def alignment_rate(written: list[str], spoken: list[str]) -> float:
    rate, _pairs = align_tokens(written, spoken)
    return rate


def align_tokens(written: list[str], spoken: list[str]) -> tuple[float, list[tuple[int | None, int | None, bool]]]:
    """Token sequence alignment. Insertions and deletions are allowed.

    A written token counts as aligned only when it pairs with an equivalent
    spoken token. That absorbs "verse"/"Saint" insertions and dropped Greek
    once the cue text no longer contains the unspoken script.
    """
    rows, cols = len(written), len(spoken)
    scores = [[0] * (cols + 1) for _ in range(rows + 1)]
    pointers = [[None] * (cols + 1) for _ in range(rows + 1)]
    for index in range(1, rows + 1):
        scores[index][0] = -index
        pointers[index][0] = "up"
    for index in range(1, cols + 1):
        scores[0][index] = -index
        pointers[0][index] = "left"
    for i in range(1, rows + 1):
        for j in range(1, cols + 1):
            gain = 2 if equivalent(written[i - 1], spoken[j - 1]) else -1
            best = scores[i - 1][j - 1] + gain
            choice = "diag"
            up = scores[i - 1][j] - 1
            left = scores[i][j - 1] - 1
            if up > best:
                best, choice = up, "up"
            if left > best:
                best, choice = left, "left"
            scores[i][j] = best
            pointers[i][j] = choice
    pairs: list[tuple[int | None, int | None, bool]] = []
    i, j = rows, cols
    while i or j:
        move = pointers[i][j]
        if move == "diag":
            matched = equivalent(written[i - 1], spoken[j - 1])
            pairs.append((i - 1, j - 1, matched))
            i, j = i - 1, j - 1
        elif move == "up":
            pairs.append((i - 1, None, False))
            i -= 1
        elif move == "left":
            pairs.append((None, j - 1, False))
            j -= 1
        else:
            break
    pairs.reverse()
    matched = sum(1 for written_index, _spoken_index, ok in pairs if written_index is not None and ok)
    rate = 1.0 if not written else matched / len(written)
    return rate, pairs


def is_abbreviation_period(text: str, index: int) -> bool:
    if text[index] != ".":
        return False
    start = index
    while start > 0 and (text[start - 1].isalpha() or text[start - 1] == "."):
        start -= 1
    return text[start:index].lower() in ABBREVIATIONS


def split_sentences(text: str) -> list[str]:
    """Split on sentence ends. Keep St., cf., v., vv., e.g., i.e., verse refs, and quotations intact."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sentences: list[str] = []
    start = 0
    index = 0
    paren = 0
    while index < len(text):
        char = text[index]
        if char == "(":
            paren += 1
        elif char == ")" and paren:
            paren -= 1
        list_marker = char == "." and re.search(r"(?:^|[.!?][\"'”’]*\s+)\d+$", text[:index]) and re.match(r"\s+[A-Z\"“‘']", text[index + 1:])
        if char in ".!?" and paren == 0 and not list_marker and not is_abbreviation_period(text, index):
            cursor = index + 1
            while cursor < len(text) and text[cursor] in "\"'”’":
                cursor += 1
            if cursor >= len(text) or text[cursor].isspace():
                look = cursor
                while look < len(text) and text[look].isspace():
                    look += 1
                next_list_marker = re.match(r"\d+\.\s+[A-Z\"“‘']", text[look:])
                if look >= len(text) or text[look].isupper() or text[look] in "\"“‘'" or next_list_marker:
                    piece = text[start:cursor].strip()
                    if piece and (not re.search(r"\w", piece)
                                  or re.search(r"(?:^|[\s(\[])[\"\u201c\u2018']\s*(?:\.{3}|\u2026)$", piece)):
                        # An opening ellipsis ("... Noah was...", or `says "... Noah`) is not a sentence end: a piece with no
                        # letters has no tokens to align and aborts the build. Keep it with the sentence that follows.
                        index += 1
                        continue
                    if piece:
                        sentences.append(piece)
                    start = look
                    index = look
                    continue
        index += 1
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def drop_unspoken_greek(text: str) -> str:
    """Drop Greek script the staging does not speak. Keep the romanized wording."""
    previous = None
    while previous != text:
        previous = text
        text = re.sub(GREEK_RE + r"(?:\s+and\s+" + GREEK_RE + r")?\s*\(([^()]*)\)", r"\1", text)
        text = re.sub(GREEK_RE + r"(?:\s+and\s+" + GREEK_RE + r")?\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def strip_written(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[\^[^\]]+\]", "", text)
    text = re.sub(r"<sup>\s*\d+\s*</sup>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "")
    text = text.replace("*", "")
    return drop_unspoken_greek(text)


def extract_written_units(markdown: str) -> list[dict]:
    """Paragraphs and headings that staging would speak, in order, as written."""
    body = markdown
    if body.startswith("---\n") and "\n---\n" in body:
        body = body.split("\n---\n", 1)[1]
    kept: list[str] = []
    for line in body.splitlines():
        if TERMINAL_HEADING_RE.match(line.strip()):
            break
        kept.append(line)
    units: list[dict] = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            text = strip_written(" ".join(paragraph))
            if text:
                units.append({"kind": "paragraph", "text": text, "sentences": split_sentences(text)})
            paragraph.clear()

    for line in kept:
        stripped = line.strip()
        if (stripped.lower().startswith("<small") and "source:" in stripped.lower()):
            flush()
            continue
        if not stripped or stripped == "---" or stripped.startswith("|") or re.match(r"^\[\^[^\]]+\]:", stripped):
            flush()
            continue
        if stripped.startswith("#"):
            flush()
            text = strip_written(re.sub(r"^#+\s*", "", stripped))
            if text:
                units.append({"kind": "heading", "text": text, "sentences": [text]})
            continue
        if stripped.startswith(">"):
            flush()
            verse = re.sub(r"^>\s*", "", stripped)
            text = strip_written(verse)
            if text:
                units.append({"kind": "scripture", "text": text, "sentences": split_sentences(text)})
            continue
        if stripped.startswith("- "):
            flush()
            text = strip_written(stripped[2:])
            if text:
                units.append({"kind": "paragraph", "text": text, "sentences": split_sentences(text)})
            continue
        paragraph.append(stripped)
    flush()
    return units


def escape_cue(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")


def format_timestamp(seconds: float) -> str:
    millis = max(0, int(round(seconds * 1000)))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


@dataclass
class Fragment:
    path: str
    pause_after_seconds: float = 0.0
    tempo: float = 1.0


@dataclass
class ParagraphPlan:
    fragments: list[Fragment]
    pause_after_seconds: float = 0.0


@dataclass
class Window:
    index: int
    start: float
    end: float
    audio_pieces: list[tuple[str, float]] = field(default_factory=list)


def load_assembly(path: Path) -> tuple[float, list[ParagraphPlan]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    offset = float(data.get("narration_offset_seconds") or 0.0)
    paragraphs = []
    for raw in data["paragraphs"]:
        fragments = [
            Fragment(
                path=item["path"],
                pause_after_seconds=float(item.get("pause_after_seconds") or 0.0),
                tempo=float(item.get("tempo") or 1.0),
            )
            for item in raw["fragments"]
        ]
        if not fragments:
            raise ValueError("assembly paragraph has no fragments")
        if any(fragment.tempo <= 0 for fragment in fragments):
            raise ValueError("fragment tempo must be positive")
        paragraphs.append(ParagraphPlan(fragments, float(raw.get("pause_after_seconds") or 0.0)))
    if not paragraphs:
        raise ValueError("assembly has no paragraphs")
    return offset, paragraphs


def fragment_duration(fragment: Fragment, probe) -> float:
    return probe(Path(fragment.path)) / fragment.tempo


def build_windows(offset: float, paragraphs: list[ParagraphPlan], probe, use_pauses: bool) -> tuple[list[Window], float]:
    cursor = offset
    windows: list[Window] = []
    for index, paragraph in enumerate(paragraphs):
        start = cursor
        pieces: list[tuple[str, float]] = []
        for frag_index, fragment in enumerate(paragraph.fragments):
            duration = fragment_duration(fragment, probe)
            pieces.append((fragment.path, duration))
            cursor += duration
            intra = fragment.pause_after_seconds if use_pauses and frag_index < len(paragraph.fragments) - 1 else 0.0
            if intra:
                pieces.append(("", intra))
                cursor += intra
        windows.append(Window(index, start, cursor, pieces))
        if use_pauses:
            cursor += paragraph.pause_after_seconds
    return windows, cursor


def diagnose_timeline(offset: float, paragraphs: list[ParagraphPlan], final_duration: float, probe) -> dict:
    planned_windows, planned_end = build_windows(offset, paragraphs, probe, True)
    planned_delta = planned_end - final_duration
    if abs(planned_delta) <= TIMELINE_TOLERANCE:
        return {
            "diagnosis": "assembly_as_recorded",
            "windows": planned_windows,
            "timeline_end": planned_end,
            "planned_end": planned_end,
            "delta_seconds": planned_delta,
            "whole_file": False,
        }
    bare_windows, bare_end = build_windows(offset, paragraphs, probe, False)
    bare_delta = bare_end - final_duration
    if abs(bare_delta) <= TIMELINE_TOLERANCE:
        return {
            "diagnosis": "planned_pauses_not_in_audio",
            "windows": bare_windows,
            "timeline_end": bare_end,
            "planned_end": planned_end,
            "delta_seconds": bare_delta,
            "whole_file": False,
            "dropped_pause_seconds": planned_end - bare_end,
        }
    return {
        "diagnosis": "whole_file_fallback",
        "windows": [Window(0, 0.0, final_duration, [("", final_duration)])],
        "timeline_end": final_duration,
        "planned_end": planned_end,
        "delta_seconds": planned_delta,
        "bare_delta_seconds": bare_delta,
        "whole_file": True,
        "reason": (
            f"planned timeline {planned_end:.3f}s and pause-free timeline {bare_end:.3f}s "
            f"both miss final duration {final_duration:.3f}s by more than {TIMELINE_TOLERANCE}s"
        ),
    }


def character_slices(sentences: list[str], start: float, end: float) -> list[tuple[float, float]]:
    weights = [max(len(sentence), 1) for sentence in sentences]
    total = sum(weights) or 1
    span = max(0.0, end - start)
    cursor = start
    slices = []
    for index, weight in enumerate(weights):
        if index == len(weights) - 1:
            cue_end = end
        else:
            cue_end = cursor + span * weight / total
        if cue_end <= cursor:
            cue_end = min(end, cursor + 0.001)
        slices.append((cursor, cue_end))
        cursor = cue_end
    return slices


def explode_words(words: list[dict]) -> list[dict]:
    exploded = []
    for word in words:
        parts = tokens(word.get("word", ""))
        if not parts:
            continue
        start = float(word["start"])
        end = float(word["end"])
        span = max(0.0, end - start)
        for index, part in enumerate(parts):
            exploded.append({
                "token": part,
                "start": start + span * index / len(parts),
                "end": start + span * (index + 1) / len(parts),
            })
    return exploded


def similar_spelling(written: str, spoken: str, minimum: float) -> bool:
    """True when two alignment tokens of four or more letters are spelled alike (a name, transliteration or loanword the recognizer wrote
    differently, e.g. hagiastheto / hagiaesthetou)."""
    return len(written) >= 4 and len(spoken) >= 4 and difflib.SequenceMatcher(None, written, spoken).ratio() >= minimum


def times_from_alignment(sentences: list[str], words: list[dict], start: float, end: float, *,
                         fuzzy_min: float | None = None) -> tuple[list[tuple[float, float]], float, bool]:
    written: list[str] = []
    spans = []
    for sentence in sentences:
        sentence_tokens = tokens(sentence)
        spans.append((len(written), len(written) + len(sentence_tokens)))
        written.extend(sentence_tokens)
    spoken_words = explode_words(words)
    spoken = [item["token"] for item in spoken_words]
    rate, pairs = align_tokens(written, spoken)
    if rate < TIMING_ALIGNMENT_MIN or not spoken_words:
        return character_slices(sentences, start, end), rate, True
    matched_at: dict[int, int] = {}
    fuzzy_at: dict[int, int] = {}
    for written_index, spoken_index, ok in pairs:
        if written_index is None or spoken_index is None:
            continue
        if ok:
            matched_at[written_index] = spoken_index
            fuzzy_at[written_index] = spoken_index
        elif fuzzy_min is not None and similar_spelling(written[written_index], spoken[spoken_index], fuzzy_min):
            # Opt-in, sentence ENDS only: a trailing name or transliteration the recognizer spelled differently (hagiastheto / hagiaesthetou)
            # was still spoken where the aligner paired it, so its end time keeps the cue from stopping before the word does. Starts are not
            # anchored this way (a written word heard as two words would anchor on the wrong half), and the alignment rate and every
            # acceptance floor still count exact matches alone.
            fuzzy_at[written_index] = spoken_index
    slices = []
    for token_start, token_end in spans:
        hits = [matched_at[index] for index in range(token_start, token_end) if index in matched_at]
        if hits:
            tail_hits = [fuzzy_at[index] for index in range(token_start, token_end) if index in fuzzy_at]
            cue_start = start + spoken_words[min(hits)]["start"]
            cue_end = start + spoken_words[max(hits + tail_hits)]["end"]
            slices.append((cue_start, cue_end))
        else:
            slices.append((None, None))
    filled = _fill_unmatched(slices, sentences, start, end)
    return filled, rate, False


def _fill_unmatched(slices, sentences, start, end):
    known = [(index, pair) for index, pair in enumerate(slices) if pair[0] is not None]
    if not known:
        return character_slices(sentences, start, end)
    filled = list(slices)
    for index, pair in enumerate(slices):
        if pair[0] is not None:
            continue
        previous = max((item for item in known if item[0] < index), default=None)
        following = min((item for item in known if item[0] > index), default=None)
        gap_start = previous[1][1] if previous else start
        gap_end = following[1][0] if following else end
        group = [index]
        cursor = index + 1
        while cursor < len(slices) and slices[cursor][0] is None and (following is None or cursor < following[0]):
            group.append(cursor)
            cursor += 1
        if index != group[0]:
            continue
        group_sentences = [sentences[item] for item in group]
        for item, cue in zip(group, character_slices(group_sentences, gap_start, gap_end)):
            filled[item] = cue
    return filled


def manifest_session_plan(manifest: dict, generation_status: dict, session: int) -> list[dict]:
    """Return a complete ordered staging plan, or reject incomplete evidence."""
    if generation_status.get("status") != "ready":
        raise ValueError("generation status is not ready")
    if not any(item.get("session") == session for item in manifest.get("sessions", [])):
        raise ValueError(f"session {session} is absent from the manifest session list")
    segments = sorted(
        (item for item in manifest.get("segments", []) if item.get("session") == session),
        key=lambda item: item.get("order", -1),
    )
    if not segments or any(not isinstance(item.get("text"), str) or not item["text"].strip() for item in segments):
        raise ValueError(f"manifest has no complete text segments for session {session}")
    orders = [item.get("order") for item in segments]
    if len(orders) != len(set(orders)):
        raise ValueError(f"manifest has duplicate orders for session {session}")
    results = [item for item in generation_status.get("results", []) if item.get("session") == session]
    by_order = {item.get("order"): item for item in results}
    if set(by_order) != set(orders) or len(results) != len(by_order):
        raise ValueError(f"generation status orders do not exactly cover manifest session {session}")
    for segment in segments:
        result = by_order[segment["order"]]
        audio = result.get("audio") or {}
        if audio.get("status") not in {"generated", "cached"}:
            raise ValueError(f"generation status order {segment['order']} is not generated or cached")
        if not re.fullmatch(r"[0-9a-f]{64}", str(audio.get("sha256", ""))):
            raise ValueError(f"generation status order {segment['order']} has no valid audio sha256")
    return segments


def _token_spans(sentences: list[str]) -> tuple[list[str], list[tuple[int, int]]]:
    all_tokens: list[str] = []
    spans = []
    for sentence in sentences:
        sentence_tokens = tokens(sentence)
        if not sentence_tokens:
            raise ValueError(f"written sentence has no alignable tokens: {sentence!r}")
        spans.append((len(all_tokens), len(all_tokens) + len(sentence_tokens)))
        all_tokens.extend(sentence_tokens)
    return all_tokens, spans


def map_sentence_tokens_to_word_times(source_sentences: list[str], staged_segments: list[str], words: list[dict]) -> tuple[list[dict], dict]:
    """Map canonical sentence tokens through staged text to final-MP3 ASR words.

    Both dynamic-programming alignments are global and monotonic. Unlike assembly
    mode this intentionally has no character-count fallback: a production staging
    drift must not create a plausible but ungrounded transcript.
    """
    source_tokens, source_spans = _token_spans(source_sentences)
    staged_tokens, _staged_spans = _token_spans(staged_segments)
    asr_words = explode_words(words)
    asr_tokens = [item["token"] for item in asr_words]
    source_rate, source_pairs = align_tokens(source_tokens, staged_tokens)
    asr_rate, asr_pairs = align_tokens(staged_tokens, asr_tokens)
    if source_rate < ALIGN_MIN:
        raise ValueError(f"source-to-manifest alignment {source_rate:.3f} < {ALIGN_MIN:.2f}")
    if asr_rate < ALIGN_MIN or not asr_words:
        raise ValueError(f"manifest-to-ASR alignment {asr_rate:.3f} < {ALIGN_MIN:.2f}")
    source_to_staged = {
        left: right for left, right, matched in source_pairs
        if left is not None and right is not None and matched
    }
    staged_to_asr = {
        left: right for left, right, matched in asr_pairs
        if left is not None and right is not None and matched
    }
    cues = []
    last_end = -1.0
    for index, (sentence, (start, end)) in enumerate(zip(source_sentences, source_spans), 1):
        staged_hits = [source_to_staged[token] for token in range(start, end) if token in source_to_staged]
        asr_hits = [staged_to_asr[token] for token in staged_hits if token in staged_to_asr]
        coverage = len(asr_hits) / (end - start)
        if coverage < SPOT_MIN:
            raise ValueError(f"source sentence {index} ASR coverage {coverage:.3f} < {SPOT_MIN:.2f}")
        cue_start = asr_words[min(asr_hits)]["start"]
        cue_end = asr_words[max(asr_hits)]["end"]
        if cue_start < last_end or cue_end <= cue_start:
            raise ValueError(f"source sentence {index} does not map monotonically to final audio")
        cues.append({"index": index, "text": sentence, "start": cue_start, "end": cue_end,
                     "window_start": 0.0, "window_end": float("inf")})
        last_end = cue_end
    return cues, {
        "source_to_manifest_alignment": round(source_rate, 4),
        "manifest_to_asr_alignment": round(asr_rate, 4),
        "source_tokens": len(source_tokens),
        "manifest_tokens": len(staged_tokens),
        "asr_tokens": len(asr_tokens),
    }


def clamp_cues(cues: list[dict]) -> list[dict]:
    """Quantize to milliseconds so formatted cues cannot overlap or run backward."""
    previous_end_ms = -1
    clamped = []
    for cue in cues:
        window_start_ms = int(round(cue["window_start"] * 1000))
        window_end_ms = int(round(cue["window_end"] * 1000))
        start_ms = max(window_start_ms, int(round(cue["start"] * 1000)), previous_end_ms)
        end_ms = min(window_end_ms, int(round(cue["end"] * 1000)))
        if end_ms <= start_ms:
            end_ms = min(window_end_ms, start_ms + 20)
        if end_ms <= start_ms:
            raise RuntimeError(f"cue {cue['index']} cannot fit inside its paragraph window")
        updated = dict(cue)
        updated["start"] = start_ms / 1000
        updated["end"] = end_ms / 1000
        clamped.append(updated)
        previous_end_ms = end_ms
    return clamped


ONSET_THRESHOLD_DB = -52.0


def audio_levels(audio: Path, hop: float = 0.01) -> list[float]:
    """Read-only per-10-ms RMS level (dBFS) of the decoded audio. Digital silence reads -180."""
    if abs(hop - 0.01) > 1e-9:
        raise ValueError("audio_levels supports a 10 ms hop only")
    chain = "aresample=16000,aformat=channel_layouts=mono,asetnsamples=n=160:p=0,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-"
    out = subprocess.run(["ffmpeg", "-v", "error", "-nostats", "-i", str(audio), "-vn", "-af", chain, "-f", "null", "-"], capture_output=True, text=True, check=True).stdout
    levels = []
    for line in out.splitlines():
        if line.startswith("lavfi.astats.Overall.RMS_level="):
            raw = line.split("=", 1)[1].strip()
            levels.append(-180.0 if raw in ("-inf", "nan", "inf") else max(-180.0, float(raw)))
    if not levels:
        raise RuntimeError("no audio levels decoded")
    return levels


def _voiced_runs(levels: list[float], hop: float, threshold_db: float, bridge: float) -> list[tuple[int, int]]:
    """Speech bursts as [start_frame, end_frame) runs; unvoiced gaps shorter than `bridge` seconds stay inside a burst."""
    voiced = [level > threshold_db for level in levels]
    gap = max(1, int(round(bridge / hop)))
    runs: list[tuple[int, int]] = []
    count = len(voiced)
    i = 0
    while i < count:
        if not voiced[i]:
            i += 1
            continue
        j = i
        while j < count:
            if voiced[j]:
                j += 1
                continue
            k = j
            while k < count and not voiced[k] and k - j <= gap:
                k += 1
            if k < count and voiced[k] and k - j <= gap:
                j = k
            else:
                break
        runs.append((i, j))
        i = j
    return runs


def clip_words_to_speech(words: list[dict], levels: list[float], *, hop: float = 0.01, threshold_db: float = ONSET_THRESHOLD_DB,
                         min_silence: float = 0.25, min_word: float = 0.30, min_spoken: float = 0.20, min_spoken_short: float = 0.10,
                         tail: float = 0.04, pad: float = 0.04, bridge: float = 0.12) -> tuple[list[dict], list[dict]]:
    """Opt-in: a recognized word cannot contain a pause, measured from the audio.

    Whisper sometimes stretches a word across a pause (and across words it dropped there), so the sentence that ends on that word overhangs
    into silence or into the next sentence's speech, or the sentence that starts with it opens inside the previous sentence's decay. For
    a word of at least `min_word` s that spans at least `min_silence` s of silence, decide where it was spoken from the audio:
    * end-stretched: it starts in a burst that still has at least `min_spoken` s of voiced sound left (`min_spoken_short` for words of one or
      two letters) -> its end moves back to the burst end + `tail`. A start-stretched word has only the previous word's decay left (the
      recognizer starts it where the previous word ended), which is far shorter than any spoken word.
    * start-stretched: it starts in silence, or in the last instants of a burst (too little left to hold it), and it reaches the next burst ->
      its start moves forward to that burst's onset - `pad`.
    Only one edge of a word moves; text and order are untouched and the input is not mutated. Returns (words, changes).
    """
    runs = _voiced_runs(levels, hop, threshold_db, bridge)
    run_starts = [run[0] for run in runs]
    count = len(levels)
    settled: list[dict] = []
    changes: list[dict] = []
    for word in words:
        start, end = float(word["start"]), float(word["end"])
        new_start, new_end, kind = start, end, None
        if end - start >= min_word and count:
            frame = min(count - 1, int(round(start / hop)))
            ri = bisect.bisect_right(run_starts, frame) - 1
            letters = sum(ch.isalnum() for ch in str(word.get("word", "")))
            minimum = min_spoken_short if letters <= 2 else min_spoken
            if ri >= 0 and runs[ri][0] <= frame < runs[ri][1]:
                run_end = runs[ri][1] * hop
                next_start = runs[ri + 1][0] * hop if ri + 1 < len(runs) else None
                silence = (min(end, next_start) if next_start is not None else end) - run_end
                if silence >= min_silence - 1e-9:
                    if run_end - start >= minimum - 1e-9:
                        new_end, kind = max(start + 0.05, run_end + tail), "end"
                    elif next_start is not None and end >= next_start + 0.05:
                        new_start, kind = min(end - 0.05, next_start - pad), "start"
            elif ri + 1 < len(runs):
                next_start = runs[ri + 1][0] * hop
                if next_start - start >= min_silence - 1e-9 and end >= next_start + 0.05:
                    new_start, kind = min(end - 0.05, next_start - pad), "start"
        updated = dict(word)
        if kind == "end" and new_end < end - 1e-9:
            updated["end"] = round(new_end, 3)
        elif kind == "start" and new_start > start + 1e-9:
            updated["start"] = round(new_start, 3)
        else:
            kind = None
        if kind:
            changes.append({"word": str(word.get("word", "")).strip(), "edge": kind, "start_before": round(start, 3), "end_before": round(end, 3),
                            "start_after": updated["start"], "end_after": updated["end"]})
        settled.append(updated)
    return settled, changes


def refine_starts_to_onsets(cues: list[dict], levels: list[float], *, hop: float = 0.01, first_anchor_offsets: list | None = None,
                            words: list[dict] | None = None, threshold_db: float = ONSET_THRESHOLD_DB, pad: float = 0.04, max_forward: float = 2.5,
                            max_back: float = 1.0, tail: float = 0.40, min_pause: float = 0.12, bridge: float = 0.12, back_per_token: float = 0.45,
                            max_back_cap: float = 2.5, claim_pause: float = 0.40, claim_min_burst: float = 0.25,
                            max_claim: float = 2.5) -> tuple[list[dict], list[dict]]:
    """Opt-in refinement: move a cue START to the onset of its own speech burst, measured from the audio.

    Recognizer word starts after a pause are often stretched back into the silence (or into the previous sentence's decay), so a cue
    can open well before anyone speaks. Only starts move; ends, text, order and non-overlap are untouched.
    * forward: the start sits in silence, or inside a voiced run that began before the previous cue ended and stops within `tail` s of
      that end (the previous sentence's decay) -> move to the next burst (at most `max_forward` s, after a pause of >= `min_pause`).
    * backward: only when `first_anchor_offsets[i]` says the cue's leading written tokens were not recognized (None or >= 1) and its own
      burst began after the previous cue ended -> start at that burst (at most `max_back` s earlier, or 0.4 + `back_per_token` x the number of
      unrecognized leading tokens when that is larger, capped at `max_back_cap`). Without offsets nothing moves backward.
    * Unvoiced gaps shorter than `bridge` (default = `min_pause`) are inter-word dips, not pauses, so they stay inside a burst.
    * claim (only when `words`, the recognizer's absolute-time words, are given): a speech burst of at least `claim_min_burst` s that lies
      wholly between the previous cue's end and this cue's start, follows a pause of at least `claim_pause` s, and contains no recognized word is
      speech the recognizer dropped; it belongs to this cue, whose start moves to it (at most `max_claim` s earlier). A burst that contains
      recognized words is unwritten speech and is never claimed.
    Continuous speech (a burst that began before the previous cue ended and runs on) is never touched. Returns (cues, moves).
    """
    runs = _voiced_runs(levels, hop, threshold_db, bridge)
    run_starts = [run[0] for run in runs]
    count = len(levels)
    midpoints = sorted((float(w["start"]) + float(w["end"])) / 2 for w in words) if words is not None else None
    refined: list[dict] = []
    moves: list[dict] = []
    prev_end = 0.0
    for index, cue in enumerate(cues):
        start = float(cue["start"])
        frame = min(count - 1, int(round(start / hop)))
        new = start
        reason = None
        ri = bisect.bisect_right(run_starts, frame) - 1
        inside = ri >= 0 and runs[ri][0] <= frame < runs[ri][1]
        seek_after = None
        lead = first_anchor_offsets[index] if first_anchor_offsets is not None else None
        back_limit = min(max_back_cap, max(max_back, 0.4 + back_per_token * lead)) if lead else max_back
        claimed = None
        if midpoints is not None and index > 0:
            lo = bisect.bisect_left(run_starts, int(round((start - max_claim) / hop)))
            hi = bisect.bisect_right(run_starts, frame)
            for k in range(lo, hi):
                onset, offset = runs[k][0] * hop, runs[k][1] * hop
                gap_before = onset - (runs[k - 1][1] * hop if k else 0.0)
                if onset >= prev_end + 0.10 and offset <= start - 0.10 and offset - onset >= claim_min_burst and gap_before >= claim_pause:
                    heard = bisect.bisect_left(midpoints, onset)
                    if heard < len(midpoints) and midpoints[heard] <= offset:
                        continue                                          # recognized words: unwritten speech, not a dropped sentence
                    claimed = onset
                    break
        if claimed is not None:
            new, reason = max(prev_end, claimed - pad), "burst of dropped speech before the first anchor"
        elif inside:
            first, last = runs[ri]
            if first * hop < prev_end - 0.05 and last * hop <= prev_end + tail:
                seek_after, reason = last, "start inside the previous sentence's decay"
            elif (first * hop >= prev_end - 0.05 and 0.0 < start - first * hop <= back_limit and first_anchor_offsets is not None
                  and (first_anchor_offsets[index] is None or first_anchor_offsets[index] >= 1)):
                new, reason = max(prev_end, first * hop - pad), "leading words unrecognized; burst began earlier"
        else:
            seek_after, reason = frame, "start in silence"
        if seek_after is not None:
            rj = bisect.bisect_left(run_starts, seek_after)
            if rj < len(runs):
                onset = runs[rj][0] * hop
                if (not inside or (runs[rj][0] - seek_after) * hop >= min_pause - 1e-9) and onset - start <= max_forward and onset - pad < float(cue["end"]) - 0.05:
                    new = max(start, onset - pad)
        new = round(max(new, prev_end), 3)
        if new >= float(cue["end"]):
            new = start
        updated = dict(cue)
        if abs(new - start) > 1e-9:
            updated["start"] = new
            moves.append({"cue": cue.get("index"), "before": round(start, 3), "after": new, "reason": reason})
        refined.append(updated)
        prev_end = float(updated["end"])
    return refined, moves


def render_vtt(cues: list[dict], audio_sha: str, source_sha: str, duration: float) -> str:
    lines = [
        "WEBVTT",
        "",
        "NOTE",
        f"audio-sha256 {audio_sha}",
        f"source-sha256 {source_sha}",
        f"duration {duration:.3f}",
        "",
    ]
    for cue in cues:
        lines.append(str(cue["index"]))
        lines.append(f"{format_timestamp(cue['start'])} --> {format_timestamp(cue['end'])}")
        lines.append(escape_cue(cue["text"]))
        lines.append("")
    return "\n".join(lines)


def parse_vtt(text: str) -> list[dict]:
    if "\r" in text:
        raise ValueError("WebVTT must use LF line endings")
    if not text.startswith("WEBVTT\n"):
        raise ValueError("WebVTT must start with WEBVTT")
    blocks = re.split(r"\n\n+", text.strip())
    cues = []
    for block in blocks[1:]:
        rows = block.split("\n")
        if not rows or rows[0] == "NOTE" or rows[0].startswith("NOTE "):
            continue
        if len(rows) < 3:
            raise ValueError(f"incomplete cue block: {block!r}")
        identifier, timing, *payload = rows
        if not identifier.isdigit():
            raise ValueError(f"cue identifier is not a number: {identifier}")
        match = re.fullmatch(
            r"(\d\d):(\d\d):(\d\d)\.(\d\d\d) --> (\d\d):(\d\d):(\d\d)\.(\d\d\d)",
            timing,
        )
        if not match:
            raise ValueError(f"bad cue timing: {timing}")
        numbers = [int(item) for item in match.groups()]
        start = numbers[0] * 3600 + numbers[1] * 60 + numbers[2] + numbers[3] / 1000
        end = numbers[4] * 3600 + numbers[5] * 60 + numbers[6] + numbers[7] / 1000
        cue_text = "\n".join(payload).replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
        cues.append({"index": int(identifier), "start": start, "end": end, "text": cue_text})
    return cues


def structural_check(vtt_text: str, expected: list[str], audio_sha: str, duration: float) -> None:
    if len(vtt_text.encode("utf-8")) > MAX_VTT_BYTES:
        raise ValueError("WebVTT exceeds 5 MB")
    note = re.search(r"audio-sha256 ([0-9a-f]{64})", vtt_text)
    if not note or note.group(1) != audio_sha:
        raise ValueError("audio-sha256 note does not match the final MP3")
    cues = parse_vtt(vtt_text)
    if [cue["text"] for cue in cues] != expected:
        raise ValueError("cue text does not match the written sentences in order")
    if [cue["index"] for cue in cues] != list(range(1, len(cues) + 1)):
        raise ValueError("cues are not numbered 1..N")
    previous = -1.0
    for cue in cues:
        if cue["end"] <= cue["start"]:
            raise ValueError(f"cue {cue['index']} does not move forward")
        if cue["start"] < previous:
            raise ValueError(f"cue {cue['index']} overlaps the previous cue")
        previous = cue["end"]
    if not cues:
        raise ValueError("WebVTT has no cues")
    if cues[-1]["end"] < duration - LAST_CUE_TOLERANCE or cues[-1]["end"] > duration + 0.05:
        raise ValueError(
            f"last cue ends at {cues[-1]['end']:.3f}s, final MP3 is {duration:.3f}s"
        )


def load_whisper(model_name: str):
    from faster_whisper import WhisperModel

    try:
        return WhisperModel(model_name, device="cpu", compute_type="int8"), model_name
    except Exception:
        if model_name == "small.en":
            raise
        return WhisperModel("small.en", device="cpu", compute_type="int8"), "small.en"


def transcribe_file(model, path: Path) -> list[dict]:
    segments, _info = model.transcribe(
        str(path),
        word_timestamps=True,
        language="en",
        vad_filter=False,
        beam_size=5,
        condition_on_previous_text=False,
    )
    words = []
    for segment in segments:
        for word in segment.words or []:
            words.append({"word": word.word, "start": float(word.start), "end": float(word.end)})
    return words


def window_audio(window: Window, work: Path) -> Path:
    speech = [(path, duration) for path, duration in window.audio_pieces if path]
    pauses = [duration for path, duration in window.audio_pieces if not path]
    if len(speech) == 1 and not pauses:
        return Path(speech[0][0])
    target = work / f"window-{window.index:04d}.wav"
    inputs = []
    for path, duration in window.audio_pieces:
        if path:
            inputs.append(Path(path))
        else:
            silence = work / f"silence-{window.index}-{len(inputs)}.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", f"{duration:.3f}", str(silence)],
                check=True,
            )
            inputs.append(silence)
    concat = work / f"window-{window.index:04d}.txt"
    concat.write_text("".join(f"file '{item}'\n" for item in inputs), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-ar", "16000", "-ac", "1", str(target)],
        check=True,
    )
    return target


def sentence_anchor_report(sentences: list[str], words: list[dict], window_start: float = 0.0) -> dict:
    """Separate per-sentence word anchoring from paragraph lexical coverage."""
    written, spans = _token_spans(sentences)
    spoken_words = explode_words(words)
    rate, pairs = align_tokens(written, [item["token"] for item in spoken_words])
    matched: dict[int, int] = {}
    for written_index, spoken_index, ok in pairs:
        if written_index is not None and spoken_index is not None and ok:
            matched[written_index] = spoken_index
    rows = []
    for index, (sentence, (token_start, token_end)) in enumerate(zip(sentences, spans), 1):
        hits = [matched[i] for i in range(token_start, token_end) if i in matched]
        first_offset = min((written_i - token_start for written_i in range(token_start, token_end) if written_i in matched), default=None)
        start_status = "estimated_or_interpolated" if first_offset is None else ("early_word_anchor" if first_offset <= 2 else "late_word_anchor")
        rows.append({
            "sentence_index": index,
            "written_tokens": token_end - token_start,
            "matched_tokens": len(hits),
            "token_coverage": round(len(hits) / max(1, token_end - token_start), 4),
            "start_status": start_status,
            "first_anchor_token_offset": first_offset,
            "first_anchor_seconds": round(window_start + spoken_words[min(hits)]["start"], 3) if hits else None,
            "preview": sentence[:100],
        })
    return {
        "paragraph_token_alignment": round(rate, 4),
        "sentence_count": len(rows),
        "early_word_anchored_count": sum(row["start_status"] == "early_word_anchor" for row in rows),
        "late_word_anchored_count": sum(row["start_status"] == "late_word_anchor" for row in rows),
        "estimated_or_interpolated_count": sum(row["start_status"] == "estimated_or_interpolated" for row in rows),
        "sentences": rows,
    }


def assign_cues(units: list[dict], windows: list[Window], model, work: Path, whole_file_audio: Path | None) -> tuple[list[dict], list[dict], list[dict]]:
    flagged = []
    timing_quality = []
    cues = []
    if len(windows) == 1 and windows[0].audio_pieces and windows[0].audio_pieces[0][0] == "":
        grouped = [(windows[0], units)]
    else:
        if len(windows) != len(units):
            raise ValueError(f"assembly paragraphs ({len(windows)}) != written units ({len(units)})")
        grouped = [((window), [unit]) for window, unit in zip(windows, units)]
    number = 1
    for window, group in grouped:
        sentences = []
        owners = []
        for unit in group:
            for sentence in unit["sentences"]:
                sentences.append(sentence)
                owners.append(unit)
        if not sentences:
            continue
        audio = whole_file_audio if window.audio_pieces and window.audio_pieces[0][0] == "" else window_audio(window, work)
        words = transcribe_file(model, audio)
        timing_quality.append({"window_index": window.index, "preview": sentences[0][:80], **sentence_anchor_report(sentences, words, window.start)})
        # Word times from a window file are relative to that file, which starts at window.start.
        slices, rate, fallback = times_from_alignment(sentences, words, window.start, window.end)
        if fallback:
            flagged.append({
                "index": window.index,
                "alignment": round(rate, 4),
                "reason": f"token alignment {rate:.3f} < {TIMING_ALIGNMENT_MIN:.2f}; times split by character count",
                "preview": sentences[0][:80],
            })
        for sentence, (cue_start, cue_end) in zip(sentences, slices):
            cues.append({
                "index": number,
                "text": sentence,
                "start": cue_start,
                "end": cue_end,
                "window_start": window.start,
                "window_end": window.end,
                "paragraph_index": window.index,
            })
            number += 1
        print(f"window {window.index + 1} sentences={len(sentences)} alignment={rate:.3f} fallback={fallback}", file=sys.stderr)
    return clamp_cues(cues), flagged, timing_quality


def spot_check(model, audio: Path, cue: dict, work: Path) -> dict:
    length = max(0.05, cue["end"] - cue["start"])
    verify_start = cue["start"]
    verify_length = length
    rationale = None
    # A subsecond closing word can be audible and correctly timed while an
    # exact-span crop is too short to recognize. Silence padding was not enough
    # for a 160 ms "Amen". Use a bounded in-file context crop for the check only.
    if length < 0.45:
        verify_start = max(0.0, cue["start"] - 2.0)
        verify_length = max(length, (cue["end"] + 0.45) - verify_start)
        rationale = (
            "subsecond cue; exact-span ASR failed and silence padding did not recover it. "
            "Verification uses up to 2s before and 0.45s after, inside the file. "
            "Displayed cue bounds are unchanged."
        )
    target = work / f"spot-{cue['index']}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(audio),
            "-ss", f"{verify_start:.3f}", "-t", f"{verify_length:.3f}",
            "-ar", "16000", "-ac", "1", str(target),
        ],
        check=True,
    )
    words = transcribe_file(model, target)
    spoken = [item["token"] for item in explode_words(words)]
    rate = alignment_rate(tokens(cue["text"]), spoken)
    result = {
        "index": cue["index"],
        "start": round(cue["start"], 3),
        "end": round(cue["end"], 3),
        "timestamp": format_timestamp(cue["start"]),
        "text": cue["text"],
        "overlap": round(rate, 4),
        "passed": rate >= SPOT_MIN,
    }
    if rationale:
        result["verification_start"] = round(verify_start, 3)
        result["verification_length"] = round(verify_length, 3)
        result["verification_padding"] = rationale
    return result


def staged_preflight(units: list[dict], staged_path: Path) -> None:
    staged = [part.strip() for part in staged_path.read_text(encoding="utf-8").split("\n\n") if part.strip()]
    if len(staged) != len(units):
        raise ValueError(f"staged paragraphs {len(staged)} != written units {len(units)}")
    failures = []
    for index, (unit, spoken) in enumerate(zip(units, staged)):
        rate = alignment_rate(tokens(unit["text"]), tokens(spoken))
        if rate < ALIGN_MIN:
            failures.append(f"{index}: {rate:.3f} written={unit['text'][:80]!r}")
    if failures:
        raise ValueError("written units do not cover the staged narration:\n" + "\n".join(failures))


def ensure_vtt_targets(audio: Path, output: Path, metadata: Path | None = None, report: Path | None = None) -> None:
    if output.suffix.lower() != '.vtt' or output.resolve() == audio.resolve():
        raise ValueError('output must be a separate .vtt file, not the final audio')
    if any(path is not None and path.resolve() == audio.resolve() for path in (metadata, report)):
        raise ValueError('metadata or report path must not overwrite final audio')


def write_verified_vtt(output: Path, audio: Path, audio_sha: str, content: str) -> str:
    """Stage the VTT and replace it only if final audio stayed byte-identical."""
    if sha256_file(audio) != audio_sha:
        raise RuntimeError('final MP3 changed before VTT write')
    output.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=output.parent,
                                         prefix=f'.{output.name}.', suffix='.tmp',
                                         delete=False) as stream:
            staged = Path(stream.name)
            stream.write(content.encode('utf-8'))
        written = staged.read_bytes()
        if written.decode('utf-8') != content:
            raise RuntimeError('VTT readback mismatch')
        if sha256_file(audio) != audio_sha:
            raise RuntimeError('final MP3 changed before VTT write')
        os.replace(staged, output)
        return hashlib.sha256(written).hexdigest()
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def update_metadata(path: Path, fields: dict) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    for key, value in fields.items():
        data[key] = value
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    saved = json.loads(path.read_text(encoding="utf-8"))
    for key, value in fields.items():
        if saved.get(key) != value:
            raise RuntimeError(f"metadata field {key} did not persist")


def build(source: Path, audio: Path, assembly: Path, output: Path, metadata: Path | None, staged: Path | None, expect_sha: str | None, model_name: str, dry_run: bool,
          refine_onsets: bool = False) -> dict:
    ensure_vtt_targets(audio, output, metadata)
    audio_sha = sha256_file(audio)
    if expect_sha and audio_sha != expect_sha:
        raise SystemExit(f"final MP3 sha256 {audio_sha} != expected {expect_sha}")
    source_sha = sha256_file(source)
    duration = ffprobe_duration(audio)
    units = extract_written_units(source.read_text(encoding="utf-8"))
    if staged:
        staged_preflight(units, staged)
    offset, paragraphs = load_assembly(assembly)
    if len(paragraphs) != len(units):
        raise ValueError(f"assembly paragraphs ({len(paragraphs)}) != written units ({len(units)})")
    probe_cache = {}

    def probe(path: Path) -> float:
        key = str(path)
        if key not in probe_cache:
            probe_cache[key] = ffprobe_duration(path)
        return probe_cache[key]

    timeline = diagnose_timeline(offset, paragraphs, duration, probe)
    expected = [sentence for unit in units for sentence in unit["sentences"]]
    report = {
        "audio_sha256": audio_sha,
        "source_sha256": source_sha,
        "duration_seconds": round(duration, 3),
        "duration_exact": duration,
        "paragraphs": len(units),
        "sentences": len(expected),
        "diagnosis": timeline["diagnosis"],
        "timeline_end": round(timeline["timeline_end"], 3),
        "planned_end": round(timeline["planned_end"], 3),
        "delta_seconds": round(timeline["delta_seconds"], 3),
        "whole_file": timeline["whole_file"],
        "dry_run": dry_run,
    }
    if timeline.get("dropped_pause_seconds") is not None:
        report["dropped_pause_seconds"] = round(timeline["dropped_pause_seconds"], 3)
    if dry_run:
        report["status"] = "dry-run"
        return report
    model, used_model = load_whisper(model_name)
    report["whisper_model"] = used_model
    with tempfile.TemporaryDirectory(prefix="narration-vtt-") as tmp:
        work = Path(tmp)
        whole = audio if timeline["whole_file"] else None
        cues, flagged, timing_quality = assign_cues(units, timeline["windows"], model, work, whole)
        report["flagged_paragraphs"] = flagged
        report["timing_quality"] = {
            "method": "matched-word anchors by written sentence; estimated/interpolated starts explicitly identified",
            "window_count": len(timing_quality),
            "sentence_count": sum(item["sentence_count"] for item in timing_quality),
            "early_word_anchored_count": sum(item["early_word_anchored_count"] for item in timing_quality),
            "late_word_anchored_count": sum(item["late_word_anchored_count"] for item in timing_quality),
            "estimated_or_interpolated_count": sum(item["estimated_or_interpolated_count"] for item in timing_quality),
            "windows": timing_quality,
            "within_one_second_rate": None,
            "within_one_second_status": "not_measured_without_manual_or_independent_boundary_annotations",
        }
        if refine_onsets:
            offsets = [row["first_anchor_token_offset"] for item in timing_quality for row in item["sentences"]]
            cues, onset_moves = refine_starts_to_onsets(cues, audio_levels(audio), first_anchor_offsets=offsets if len(offsets) == len(cues) else None)
            report["onset_refinement"] = {"moved": len(onset_moves), "moves": onset_moves}
        report["cue_count"] = len(cues)
        vtt = render_vtt(cues, audio_sha, source_sha, duration)
        structural_check(vtt, expected, audio_sha, duration)
        picks = [cues[0], cues[len(cues) // 2], cues[-1]]
        spots = [spot_check(model, audio, cue, work) for cue in picks]
        report["spot_checks"] = spots
        failed = [spot for spot in spots if not spot["passed"]]
        if failed:
            report["status"] = "spot-check-failed"
            print(json.dumps(report, indent=2))
            raise SystemExit("spot-check failed; VTT not written")
        vtt_sha = write_verified_vtt(output, audio, audio_sha, vtt)
        fields = {
            "transcript_vtt": str(output),
            "transcript_vtt_sha256": vtt_sha,
            "transcript_vtt_cues": len(cues),
            "transcript_vtt_flagged_paragraphs": flagged,
        }
        if metadata:
            update_metadata(metadata, fields)
        report["transcript_vtt"] = str(output)
        report["transcript_vtt_sha256"] = vtt_sha
        report["status"] = "verified"
        report["ear_checks"] = [
            {"timestamp": spot["timestamp"], "text": spot["text"], "overlap": spot["overlap"]}
            for spot in spots
        ]
    return report


def build_manifest(source: Path, audio: Path, manifest_path: Path, generation_status_path: Path, session: int, output: Path, report_path: Path | None, expect_sha: str | None, model_name: str) -> dict:
    """Build a fail-closed VTT from a final MP3 and preserved production evidence."""
    ensure_vtt_targets(audio, output, report=report_path)
    audio_sha = sha256_file(audio)
    if expect_sha and audio_sha != expect_sha:
        raise ValueError(f"final MP3 sha256 {audio_sha} != expected {expect_sha}")
    source_sha = sha256_file(source)
    duration = ffprobe_duration(audio)
    units = extract_written_units(source.read_text(encoding="utf-8"))
    expected = [sentence for unit in units for sentence in unit["sentences"]]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    generation_status = json.loads(generation_status_path.read_text(encoding="utf-8"))
    plan = manifest_session_plan(manifest, generation_status, session)
    report = {
        "mode": "manifest",
        "session": session,
        "audio_sha256": audio_sha,
        "source_sha256": source_sha,
        "duration_seconds": round(duration, 3),
        "manifest": str(manifest_path),
        "generation_status": str(generation_status_path),
        "manifest_segments": len(plan),
        "sentences": len(expected),
    }
    try:
        model, used_model = load_whisper(model_name)
        report["whisper_model"] = used_model
        with tempfile.TemporaryDirectory(prefix="narration-vtt-") as tmp:
            work = Path(tmp)
            cues, alignment = map_sentence_tokens_to_word_times(expected, [item["text"] for item in plan], transcribe_file(model, audio))
            for cue in cues:
                cue["window_end"] = duration
            cues = clamp_cues(cues)
            report.update(alignment)
            report["cue_count"] = len(cues)
            vtt = render_vtt(cues, audio_sha, source_sha, duration)
            structural_check(vtt, expected, audio_sha, duration)
            picks = [cues[0], cues[len(cues) // 2], cues[-1]]
            spots = [spot_check(model, audio, cue, work) for cue in picks]
            report["spot_checks"] = spots
            failed = [spot for spot in spots if not spot["passed"]]
            if failed:
                raise ValueError("spot-check failed")
            vtt_sha = write_verified_vtt(output, audio, audio_sha, vtt)
            report["transcript_vtt"] = str(output)
            report["transcript_vtt_sha256"] = vtt_sha
            report["status"] = "verified"
    except Exception as error:
        report["status"] = "failed"
        report["error"] = str(error)
        if report_path:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        raise
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a timed WebVTT for a finished narration")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--assembly", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--generation-status", type=Path)
    parser.add_argument("--session", type=int)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--staged-transcript", type=Path)
    parser.add_argument("--expect-sha", default="")
    parser.add_argument("--model", default="medium.en")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--refine-onsets", action="store_true", help="opt in: move cue starts to the audible onset of their speech burst (assembly mode only)")
    args = parser.parse_args()
    manifest_mode = any(value is not None for value in (args.manifest, args.generation_status, args.session))
    if manifest_mode:
        if not (args.manifest and args.generation_status and args.session is not None and args.report):
            parser.error("--manifest mode requires --manifest, --generation-status, --session, and --report")
        if args.assembly or args.metadata or args.staged_transcript or args.dry_run or args.refine_onsets:
            parser.error("--manifest mode cannot combine assembly, metadata, staged transcript, dry run, or onset refinement")
        report = build_manifest(
            args.source, args.audio, args.manifest, args.generation_status, args.session,
            args.output, args.report, args.expect_sha or None, args.model,
        )
    else:
        if not args.assembly:
            parser.error("--assembly is required unless manifest mode is selected")
        report = build(
            args.source, args.audio, args.assembly, args.output, args.metadata,
            args.staged_transcript, args.expect_sha or None, args.model, args.dry_run, args.refine_onsets,
        )
    print(json.dumps(report, indent=2))
    if report.get("status") not in {"verified", "dry-run"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
