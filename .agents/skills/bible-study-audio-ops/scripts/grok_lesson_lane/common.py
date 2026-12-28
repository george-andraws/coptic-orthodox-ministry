"""Shared helpers, configuration, token normalization, audio probes, and file locks
for the dual-voice Grok dry series-lesson audio pipeline."""
from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import fcntl
import hashlib
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

if platform.system() == "Darwin":
    try:
        _libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
        _libc.setiopolicy_np(3, 0, 2)
    except OSError:
        pass

LANE_DIR = Path(__file__).resolve().parent
SKILL_SCRIPTS_DIR = LANE_DIR.parent
VTT_BUILDER = SKILL_SCRIPTS_DIR / "make_narration_vtt.py"
LEXICON_PATH = LANE_DIR / "orthodox_lexicon.json"

NARRATOR_VOICE, NARRATOR_LANG = "ara", "en"
SCRIPTURE_VOICE, SCRIPTURE_LANG = "f15c6a6a", "en-GB"
SR = 24000
BIT_RATE = 128000
SF_DATALESS = 0x40000000
GDRIVE_MOUNT_PREFIX = "/Users/ga/Library/CloudStorage/GoogleDrive-georgeandraws@gmail.com/My Drive/"

BOOKS_RE = r"(?:samuel|kings|chronicles|corinthians|thessalonians|timothy|peter|john|maccabees)"
UNITS = {"first": "one", "second": "two", "third": "three", "1": "one", "2": "two", "3": "three"}


def load_lexicon() -> dict[str, Any]:
    return json.loads(LEXICON_PATH.read_text(encoding="utf-8"))


def load_vtt_builder() -> Any:
    spec = importlib.util.spec_from_file_location("mnv", VTT_BUILDER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mnv"] = mod
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@dataclass
class RunContext:
    root: Path
    out_dir: Path
    src_snap: Path
    freeze_path: Path
    routing_path: Path
    run_config_path: Path
    archive_run: str
    expected_lessons: int | None
    canonical_installed_in: str

    @property
    def freeze(self) -> dict[str, dict[str, Any]]:
        return json.loads(self.freeze_path.read_text(encoding="utf-8")) if self.freeze_path.exists() else {}

    @property
    def routing_all(self) -> dict[str, dict[str, Any]]:
        return json.loads(self.routing_path.read_text(encoding="utf-8")) if self.routing_path.exists() else {}

    def routing(self, stem: str) -> dict[str, Any]:
        return self.routing_all.get(stem, {})

    def paths(self, stem: str) -> dict[str, Path]:
        w = self.root / stem
        return {
            "work": w,
            "manifest": w / "staging-manifest.json",
            "transcript": self.out_dir / f"{stem} - transcript.txt",
            "final": self.out_dir / f"{stem}.mp3",
            "meta": self.out_dir / f"{stem}.tts-metadata.json",
            "snap": self.src_snap / f"{stem}.md",
            "view": self.root / "vtt" / f"{stem}.view.md",
        }


def resolve_workspace(explicit: str | Path | None = None) -> Path:
    raw = explicit or os.environ.get("GROK_LESSON_WORKSPACE")
    if not raw:
        raise SystemExit("Pass --workspace <dir> or set GROK_LESSON_WORKSPACE")
    return Path(raw).expanduser().resolve()


def load_context(workspace: str | Path | None = None) -> RunContext:
    root = resolve_workspace(workspace)
    rc_path = root / "run-config.json"
    cfg = json.loads(rc_path.read_text(encoding="utf-8")) if rc_path.exists() else {}
    out_dir = Path(cfg.get("out_dir") or f"/Users/ga/HermesAudio/tts/{root.name}").expanduser()
    archive_run = str(cfg.get("archive_run") or f"{root.name}-grok-narration")
    expected = cfg.get("expected_lessons")
    freeze = json.loads((root / "source-freeze.json").read_text(encoding="utf-8")) if (root / "source-freeze.json").exists() else {}
    if expected is None and freeze:
        expected = len(freeze)
    canonical = str(cfg.get("canonical_installed_in") or "Coptic Orthodox Lessons audio folders")
    return RunContext(
        root=root,
        out_dir=out_dir,
        src_snap=root / "source-snapshots",
        freeze_path=root / "source-freeze.json",
        routing_path=root / "routing-config.json",
        run_config_path=rc_path,
        archive_run=archive_run,
        expected_lessons=int(expected) if expected is not None else None,
        canonical_installed_in=canonical,
    )


def add_workspace_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--workspace",
        default=os.environ.get("GROK_LESSON_WORKSPACE"),
        help="Run workspace directory containing source-freeze.json and run-config.json",
    )


def sha_b(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_f(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def md5_f(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cache_path(root: Path, event: dict[str, Any]) -> tuple[str, str, Path]:
    v, l = (SCRIPTURE_VOICE, SCRIPTURE_LANG) if event["role"] == "scripture" else (NARRATOR_VOICE, NARRATOR_LANG)
    key = hashlib.sha256(f"{event.get('synth_text', event['text'])}|{v}|{l}".encode()).hexdigest()[:20]
    return v, l, root / "fragment-cache" / f"{key}-{event['role']}.mp3"


def probe(path: Path) -> dict[str, Any]:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size,format_name,bit_rate", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(r.stdout)["format"]


def ffprobe_stream_and_format(path: Path) -> dict[str, Any]:
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,sample_rate,channels,bit_rate",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(r.stdout)


def decode_clean(path: Path) -> bool:
    dec = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    return dec.returncode == 0 and not dec.stderr.strip()


def ebur128_summary(path: Path) -> dict[str, float]:
    eb = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr
    summ = eb[eb.rfind("Summary:") :]
    loud = float(re.search(r"I:\s+(-?\d+\.\d+) LUFS", summ).group(1))
    lra = float(re.search(r"LRA:\s+(-?\d+\.\d+) LU", summ).group(1))
    tp = float(re.search(r"Peak:\s+(-?\d+\.\d+) dBFS", summ).group(1))
    return {"integrated_lufs": loud, "lra": lra, "peak_dbfs": tp}


def read_pcm_i16(path: Path, sr: int = SR) -> Any:
    import numpy as np

    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(r.stdout, dtype=np.int16).copy()


def read_pcm_f32(path: Path, sr: int = 16000, start_s: float | None = None, dur_s: float | None = None) -> Any:
    import numpy as np

    cmd = ["ffmpeg", "-v", "error"]
    if start_s is not None:
        cmd += ["-ss", f"{max(0.0, start_s):.3f}"]
    if dur_s is not None:
        cmd += ["-t", f"{dur_s:.3f}"]
    cmd += ["-i", str(path), "-ar", str(sr), "-ac", "1", "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def norm_tokens(text: str) -> list[str]:
    """Canonical word tokenizer shared by QA and acceptance checks (folds apostrophes and expands numbers/books)."""
    from num2words import num2words

    t = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    t = re.sub(r"\bsaint\b", "st", t)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)
    t = re.sub(r"\b(first|second|third|1|2|3)\s+(" + BOOKS_RE + r")\b", lambda m: f"{UNITS[m.group(1)]} {m.group(2)}", t)
    t = re.sub(
        r"\b(\d+)(?:st|nd|rd|th)\b",
        lambda m: num2words(int(m.group(1)), to="ordinal").replace(" and ", " ").replace("-", " "),
        t,
    )
    t = re.sub(r"\d+", lambda m: " " + num2words(int(m.group(0))).replace(" and ", " ").replace("-", " ") + " ", t)
    t = t.replace("'s", "s").replace("'", "")
    t = re.sub(r"[^a-z ]+", " ", t)
    return t.split()


def is_dataless(path: Path) -> bool:
    """Return True for macOS File Provider cloud-only stubs without opening/hydrating them."""
    st = os.stat(path)
    if getattr(st, "st_flags", 0) & SF_DATALESS:
        return True
    return st.st_blocks == 0 and st.st_size > 0


def gdrive_remote_for_path(path: Path) -> str | None:
    """Map a path inside Google Drive File Provider mount to an rclone gdrive: remote path."""
    s = str(path.resolve())
    if s.startswith(GDRIVE_MOUNT_PREFIX):
        return "gdrive:" + s[len(GDRIVE_MOUNT_PREFIX) :]
    return None


@contextmanager
def stem_lock(root: Path, name: str, blocking: bool = False) -> Iterator[Path]:
    """Advisory flock preventing duplicate or orphaned workers from racing on the same stem."""
    lock_dir = root / "state" / "locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lp = lock_dir / f"{name}.lock"
    fd = os.open(lp, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        mode = fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB)
        try:
            fcntl.flock(fd, mode)
        except BlockingIOError as exc:
            raise RuntimeError(f"Lock already held for {name} ({lp}); another worker is active") from exc
        os.ftruncate(fd, 0)
        os.write(fd, f"{os.getpid()}\n".encode())
        yield lp
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
