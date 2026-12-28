#!/usr/bin/env python3
"""Spoken Scripture citation rewrite and leading-breath silence for Bible-study TTS."""
from __future__ import annotations

import math
import re
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

CHAPTER_VERSE_CROSS_RE = re.compile(r"(?<!\d)(\d+):(\d+)-(\d+):(\d+)(?!\d)")
CHAPTER_VERSE_RANGE_RE = re.compile(r"(?<!\d)(\d+):(\d+)-(\d+)(?!\d)")
CHAPTER_VERSE_RE = re.compile(r"(?<!\d)(\d+):(\d+)(?!\d)")
SCRIPTURE_LABEL_COLON_RE = re.compile(
    r"\b((?:[1-3]\s+)?[A-Za-z][A-Za-z\s]+?(?: \d+(?:-\d+)?)?(?: verses? \d+(?: to \d+)?)?):\s"
)


def unsay_scripture_colons(text: str) -> str:
    text = CHAPTER_VERSE_CROSS_RE.sub(r"\1 verse \2 to \3 verse \4", text)
    text = CHAPTER_VERSE_RANGE_RE.sub(r"\1 verses \2 to \3", text)
    text = CHAPTER_VERSE_RE.sub(r"\1 verse \2", text)
    text = SCRIPTURE_LABEL_COLON_RE.sub(r"\1. ", text)
    return text


def debreath_samples(samples: list[int], rate: int) -> tuple[list[int], dict]:
    if not samples:
        return samples, {"changed": False, "breath_ms": 0}
    window = max(1, int(rate * 0.02))
    values: list[float] = []
    for index in range(0, len(samples), window):
        chunk = samples[index : index + window]
        values.append(math.sqrt(sum(sample * sample for sample in chunk) / len(chunk)) / 32768.0)
    speech_at = None
    run = 0
    for index, value in enumerate(values):
        if value >= 0.04:
            run += 1
            if run >= 2:
                speech_at = index - run + 1
                break
        else:
            run = 0
    if speech_at is None or speech_at < 2:
        return samples, {"changed": False, "breath_ms": 0}
    end = max(0, speech_at - 1)
    start = None
    for index in range(end):
        if values[index] >= 0.004:
            start = index
            break
    if start is None or end - start < 4:
        return samples, {"changed": False, "breath_ms": 0}
    peak = max(values[start:end])
    if peak < 0.004 or peak >= 0.04:
        return samples, {"changed": False, "breath_ms": 0}
    cleaned = list(samples)
    begin = start * window
    stop = min(len(cleaned), end * window)
    for index in range(begin, stop):
        cleaned[index] = 0
    return cleaned, {
        "changed": True,
        "breath_ms": int(round((end - start) * 20)),
        "start_ms": start * 20,
        "end_ms": end * 20,
    }


def debreath_mp3(path: Path) -> dict:
    if path.name.startswith("_silence_"):
        return {"path": str(path), "changed": False, "breath_ms": 0}
    with tempfile.TemporaryDirectory() as tmp:
        wav_in = Path(tmp) / "in.wav"
        wav_out = Path(tmp) / "out.wav"
        mp3_out = Path(tmp) / "out.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path), "-ar", "44100", "-ac", "1", str(wav_in)],
            check=True,
        )
        with wave.open(str(wav_in), "rb") as handle:
            rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
        samples = list(struct.unpack("<" + "h" * (len(frames) // 2), frames))
        cleaned, info = debreath_samples(samples, rate)
        if not info["changed"]:
            return {"path": str(path), **info}
        packed = struct.pack("<" + "h" * len(cleaned), *cleaned)
        with wave.open(str(wav_out), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(rate)
            handle.writeframes(packed)
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_out), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_out)],
            check=True,
        )
        tmp_target = path.with_suffix(".debreath.tmp.mp3")
        tmp_target.write_bytes(mp3_out.read_bytes())
        tmp_target.replace(path)
        return {"path": str(path), **info}
