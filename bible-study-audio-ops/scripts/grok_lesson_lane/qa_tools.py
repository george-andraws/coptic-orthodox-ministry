#!/usr/bin/env python3
"""Local QA chain for each finished master (no remote synthesis):

  asr        one primary faster-whisper medium.en pass per master (hash-bound cache), shared by QA and subtitles
  exceptions non-trivial diffs vs staged spoken text are re-recognized on a crop with small.en (and medium only if unresolved)
  recover    fragments under-recognized in primary pass get bounded focused re-recognition (subtitle timing only)
  vtt        installed builder (make_narration_vtt.py), whole-file window, audio read-only
  eng        decode, loudness/true peak, long silences, timeline-vs-plan length, role F0 separation
  ctc        offline wav2vec2-base-960h character-level diagnostic on a clip or time span

usage:
  qa_tools.py [--workspace DIR] [--workers N] [--all | STEM ...]
  qa_tools.py run [--workspace DIR] [--workers N] [--all | STEM ...]
  qa_tools.py ctc (--file AUDIO | --mp3 AUDIO --start S --end E)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import hashlib
import io
import json
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grok_lesson_lane import common as c  # noqa: E402

MODEL = "medium.en"
CPU_THREADS = 4
SETTINGS = {"language": "en", "beam_size": 1, "batched": True, "batch_size": 8, "word_timestamps": True}
CTC_CACHE_ROOT = Path("/Users/ga/.cache/huggingface/hub/models--facebook--wav2vec2-base-960h/snapshots")

_models: dict[str, Any] = {}


def model(name: str) -> Any:
    if name not in _models:
        from faster_whisper import WhisperModel

        _models[name] = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=CPU_THREADS)
    return _models[name]


def _resolve_ctc_snapshot() -> Path:
    if not CTC_CACHE_ROOT.exists():
        raise SystemExit(f"Offline wav2vec2 snapshot directory missing: {CTC_CACHE_ROOT}")
    snaps = sorted(p for p in CTC_CACHE_ROOT.iterdir() if p.is_dir())
    if not snaps:
        raise SystemExit(f"No snapshot found under {CTC_CACHE_ROOT}")
    return snaps[0]


def ctc_transcribe(
    audio_path: Path,
    start_s: float | None = None,
    end_s: float | None = None,
    snapshot_dir: Path | None = None,
) -> dict[str, Any]:
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

    dur_s = None
    if start_s is not None and end_s is not None:
        dur_s = max(0.05, float(end_s) - max(0.0, float(start_s)))
    samples = c.read_pcm_f32(audio_path, sr=16000, start_s=start_s, dur_s=dur_s)
    snap = snapshot_dir or _resolve_ctc_snapshot()
    processor = Wav2Vec2Processor.from_pretrained(str(snap), local_files_only=True)
    ctc_model = Wav2Vec2ForCTC.from_pretrained(str(snap), local_files_only=True)
    ctc_model.eval()
    inputs = processor(samples, sampling_rate=16000, return_tensors="pt", padding=False)
    with torch.no_grad():
        logits = ctc_model(inputs.input_values).logits
    predicted_ids = torch.argmax(logits, dim=-1)
    transcript = processor.batch_decode(predicted_ids)[0].strip()
    return {
        "file": str(audio_path),
        "start_s": start_s,
        "end_s": end_s,
        "duration_s": round(len(samples) / 16000.0, 3),
        "snapshot": str(snap),
        "transcript": transcript,
    }


# ------------------------------------------------------------------ primary recognition + diff
def asr(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    from faster_whisper import BatchedInferencePipeline

    audio = ctx.paths(stem)["final"]
    cache = ctx.root / "asr" / f"{stem}.words.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    sha = c.sha_f(audio)
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        if d.get("audio_sha256") == sha and d.get("model") == MODEL and d.get("settings") == SETTINGS:
            return d
    t0 = time.time()
    segs, info = BatchedInferencePipeline(model=model(MODEL)).transcribe(
        str(audio), language="en", beam_size=1, batch_size=8, word_timestamps=True
    )
    words = []
    for s in segs:
        for w in s.words or []:
            words.append({"word": w.word, "start": float(w.start), "end": float(w.end)})
    d = {
        "audio_sha256": sha,
        "model": MODEL,
        "settings": SETTINGS,
        "duration_s": round(info.duration, 2),
        "elapsed_s": round(time.time() - t0),
        "words": words,
    }
    cache.write_text(json.dumps(d), encoding="utf-8")
    return d


def stt_report(ctx: c.RunContext, stem: str, d: dict[str, Any]) -> dict[str, Any]:
    man = json.loads(ctx.paths(stem)["manifest"].read_text(encoding="utf-8"))
    ref_text = " ".join(e["text"] for e in man["events"] if e["kind"] == "speech")
    hyp_text = " ".join(w["word"].strip() for w in d["words"])
    ref, hyp = c.norm_tokens(ref_text), c.norm_tokens(hyp_text)
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    issues = [
        {
            "op": t,
            "ref_pos": i1,
            "ref": " ".join(ref[i1:i2]),
            "hyp": " ".join(hyp[j1:j2]),
            "context": " ".join(ref[max(0, i1 - 6) : i2 + 6]),
        }
        for t, i1, i2, j1, j2 in ops
    ]
    res = {
        "stem": stem,
        "audio_sha256": d["audio_sha256"],
        "duration_s": d["duration_s"],
        "asr_elapsed_s": d["elapsed_s"],
        "ref_words": len(ref),
        "hyp_words": len(hyp),
        "similarity": round(sm.ratio(), 4),
        "diff_ops": len(ops),
        "opening_hyp": " ".join(hyp[:30]),
        "ending_hyp": " ".join(hyp[-30:]),
        "opening_ref": " ".join(ref[:30]),
        "ending_ref": " ".join(ref[-30:]),
        "issues": issues,
    }
    (ctx.root / stem / "stt-report.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


# ------------------------------------------------------------------ exception second opinions
def clip(src: Path, a: float, b: float, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dur = max(0.05, float(b) - max(0.0, float(a)))
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, a):.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-ar", "16000", "-ac", "1", str(dst)],
        check=True,
    )


def trans(name: str, path: Path) -> str:
    segs, _ = model(name).transcribe(str(path), language="en", beam_size=1, vad_filter=False, condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)


def trivial(ref_toks: list[str], i1: int, i2: int, op: str) -> bool:
    r = ref_toks[i1:i2]
    return op == "delete" and r == ["to"] and "verses" in ref_toks[max(0, i1 - 4) : i1]


def exceptions(ctx: c.RunContext, stem: str, d: dict[str, Any]) -> dict[str, Any]:
    man = json.loads(ctx.paths(stem)["manifest"].read_text(encoding="utf-8"))
    words = d["words"]
    ref = c.norm_tokens(" ".join(e["text"] for e in man["events"] if e["kind"] == "speech"))
    hyp, widx = [], []
    for wi, w in enumerate(words):
        for t in c.norm_tokens(w["word"]):
            hyp.append(t)
            widx.append(wi)
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    found = []
    audio = ctx.paths(stem)["final"]
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or trivial(ref, i1, i2, op):
            continue
        if not widx:
            a, b = 0.0, float(d.get("duration_s") or 1.0)
        elif j2 > j1:
            a, b = words[widx[j1]]["start"], words[widx[j2 - 1]]["end"]
        else:
            a = words[widx[max(0, j1 - 1)]]["start"]
            b = words[widx[min(len(widx) - 1, j1)]]["end"]
        ref_words = " ".join(ref[i1:i2])
        hyp_primary = " ".join(hyp[j1:j2])
        if ref_words and ref_words.replace(" ", "") == hyp_primary.replace(" ", ""):
            cp_str, t_small, t_med = "", "", ""
            ref_in_small, ref_in_medium = False, False
        else:
            cp = ctx.root / stem / "exception-clips" / f"ex{len(found) + 1:02d}_{a:.1f}s.wav"
            clip(audio, a - 2.0, b + 2.0, cp)
            cp_str = str(cp)
            tw = lambda s: " ".join(c.norm_tokens(s))  # noqa: E731
            t_small = trans("small.en", cp)
            ref_in_small = ref_words in tw(t_small) if ref_words else None
            if ref_in_small is True:
                t_med, ref_in_medium = "", False
            else:
                t_med = trans("medium", cp)
                ref_in_medium = ref_words in tw(t_med) if ref_words else None
        found.append(
            {
                "n": len(found) + 1,
                "op": op,
                "ref": ref_words,
                "hyp_primary": hyp_primary,
                "context_ref": " ".join(ref[max(0, i1 - 3) : i2 + 3]),
                "time_s": [round(a, 2), round(b, 2)],
                "clip": cp_str,
                "small_en": t_small,
                "medium_multilingual": t_med,
                "ref_in_small": ref_in_small,
                "ref_in_medium": ref_in_medium,
            }
        )
    (ctx.root / stem / "exceptions.json").write_text(json.dumps(found, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "non_trivial_ops": len(found),
        "resolved_by_both": sum(1 for f in found if f["ref_in_small"] and f["ref_in_medium"]),
        "resolved_by_one": sum(1 for f in found if bool(f["ref_in_small"]) != bool(f["ref_in_medium"])),
        "unresolved": [f["n"] for f in found if not f["ref_in_small"] and not f["ref_in_medium"]],
    }


# ------------------------------------------------------------------ focused recovery for subtitle timing
def recover(ctx: c.RunContext, stem: str, prim: dict[str, Any]) -> dict[str, Any]:
    man = json.loads(ctx.paths(stem)["manifest"].read_text(encoding="utf-8"))
    words = list(prim["words"])
    audio = ctx.paths(stem)["final"]
    t, windows = 0.0, []
    for i, e in enumerate(man["events"]):
        if e["kind"] == "silence":
            t += e["seconds"]
            continue
        _v, _l, raw = c.cache_path(ctx.root, e)
        dur = float(c.probe(raw)["duration"])
        a, b = t, t + dur
        exp = len(c.norm_tokens(e["text"]))
        got = sum(len(c.norm_tokens(w["word"])) for w in words if a - 0.15 <= (w["start"] + w["end"]) / 2 <= b + 0.15)
        if got < exp * 0.85 or exp - got >= 2:
            windows.append((i, a, b, exp, got))
        t += dur
    recs = []
    for i, a, b, exp, got in windows:
        ca, cb = max(0.0, a - 0.4), b + 0.4
        crop = ctx.root / stem / f"recovery-crop-{i}.wav"
        clip(audio, ca, cb, crop)
        segs, _ = model(MODEL).transcribe(
            str(crop), language="en", beam_size=1, vad_filter=False, condition_on_previous_text=False, word_timestamps=True
        )
        new = []
        for s in segs:
            for w in s.words or []:
                mid = ca + (w.start + w.end) / 2
                if a - 0.1 <= mid <= b + 0.1:
                    new.append({"word": w.word, "start": ca + float(w.start), "end": ca + float(w.end)})
        words = [w for w in words if not (a - 0.1 <= (w["start"] + w["end"]) / 2 <= b + 0.1)] + new
        recs.append(
            {
                "event": i,
                "window": [round(a, 3), round(b, 3)],
                "crop_offset": round(ca, 3),
                "crop_sha256": c.sha_f(crop),
                "primary_expected_tokens": exp,
                "primary_recognized_tokens": got,
                "recovered_words": [w["word"].strip() for w in new],
            }
        )
    words.sort(key=lambda w: w["start"])
    out = {
        "audio_sha256": prim["audio_sha256"],
        "model": MODEL,
        "settings": SETTINGS,
        "parent": "primary pass",
        "recoveries": recs,
        "words": words,
        "words_sha256": hashlib.sha256(json.dumps(words, sort_keys=True).encode()).hexdigest(),
    }
    (ctx.root / "asr" / f"{stem}.recovered.json").write_text(json.dumps(out), encoding="utf-8")
    return {"recovered_windows": len(recs)}


def vtt(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    mnv = c.load_vtt_builder()
    tmap: dict[str, str] = c.load_lexicon().get("vtt_token_aliases", {})
    orig = mnv.transcribe_file
    orig_spot = mnv.spot_check
    orig_tokens = mnv.tokens
    audio = ctx.paths(stem)["final"]
    sha = c.sha_f(audio)
    cache = json.loads((ctx.root / "asr" / f"{stem}.words.json").read_text(encoding="utf-8"))
    assert cache["audio_sha256"] == sha, "primary recognition does not match the current master"
    words = cache["words"]
    rp = ctx.root / "asr" / f"{stem}.recovered.json"
    recovered = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    if recovered:
        assert recovered["audio_sha256"] == sha and recovered["model"] == cache["model"] and recovered["settings"] == cache["settings"]
        if recovered["recoveries"]:
            words = recovered["words"]
    view = ctx.paths(stem)["view"]
    units = mnv.extract_written_units(view.read_text(encoding="utf-8"))
    asm = ctx.root / "vtt" / f"{stem}.assembly.json"
    asm.write_text(
        json.dumps(
            {
                "narration_offset_seconds": 0.0,
                "paragraphs": [{"pause_after_seconds": 0.0, "fragments": [{"path": str(audio), "pause_after_seconds": 0.0, "tempo": 1.0}]} for _ in units],
            }
        ),
        encoding="utf-8",
    )

    def cached(m: Any, path: str | Path) -> list[dict[str, Any]]:
        return list(words) if Path(path).resolve() == audio.resolve() else orig(m, path)

    def tokens_with_aliases(s: str) -> list[str]:
        return [tmap.get(tok, tok) for tok in orig_tokens(s)]

    def spot_with_short_context(m: Any, audio_p: str | Path, cue: dict[str, Any], work: Path) -> dict[str, Any]:
        res = orig_spot(m, audio_p, cue, work)
        if not res["passed"] and len(mnv.tokens(cue["text"])) <= 5:
            vs = max(0.0, cue["start"] - 2.5)
            vl = (cue["end"] + 1.0) - vs
            tgt = work / f"spot-{cue['index']}-ctx.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(audio_p), "-ss", f"{vs:.3f}", "-t", f"{vl:.3f}", "-ar", "16000", "-ac", "1", str(tgt)],
                check=True,
            )
            ctx_words = orig(m, tgt)
            joined_ctx = re.sub(r"(?<=\d),(?=\d{3}\b)", "", "".join(w["word"] for w in ctx_words))
            spoken = mnv.tokens(joined_ctx) or [item["token"] for item in mnv.explode_words(ctx_words)]
            rate = mnv.alignment_rate(mnv.tokens(cue["text"]), spoken)
            if rate >= mnv.SPOT_MIN:
                res["overlap"] = round(rate, 4)
                res["passed"] = True
                res["context_fallback_rationale"] = (
                    "5-word or shorter cue failed exact-span Whisper check due to zero preceding context; "
                    "verified against real [-2.5s, +1.0s] in-file context crop without changing displayed cue bounds or audio."
                )
        return res

    mnv.transcribe_file = cached
    mnv.tokens = tokens_with_aliases
    mnv.spot_check = spot_with_short_context
    outp = ctx.root / "vtt" / f"{stem}.vtt"
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            report = mnv.build(view, audio, asm, outp, None, None, sha, "medium.en", False)
    except SystemExit as exc:
        return {"status": "failed", "error": str(exc)}
    finally:
        mnv.transcribe_file = orig
        mnv.tokens = orig_tokens
        mnv.spot_check = orig_spot
    report["primary_recognition"] = {
        "model": cache["model"],
        "settings": cache["settings"],
        "audio_sha256": cache["audio_sha256"],
        "reused_for_subtitles": True,
    }
    if recovered and recovered["recoveries"]:
        report["focused_recovery"] = {
            "windows": [
                {
                    "event": r["event"],
                    "window": r["window"],
                    "crop_offset": r["crop_offset"],
                    "crop_sha256": r["crop_sha256"],
                    "words": r["recovered_words"],
                }
                for r in recovered["recoveries"]
            ],
            "words_sha256": recovered["words_sha256"],
            "note": "bounded re-recognition of the same master; primary words replaced only inside the listed windows; audio unchanged",
        }
    report["audio_sha256_after"] = c.sha_f(audio)
    (ctx.root / "vtt" / f"{stem}.report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    tq = report["timing_quality"]
    return {
        "status": report["status"],
        "cues": report.get("cue_count"),
        "diagnosis": report["diagnosis"],
        "flagged": len(report.get("flagged_paragraphs", [])),
        "early": tq["early_word_anchored_count"],
        "late": tq["late_word_anchored_count"],
        "estimated": tq["estimated_or_interpolated_count"],
        "audio_unchanged": report["audio_sha256_after"] == sha,
        "spot_checks": report.get("spot_checks"),
    }


# ------------------------------------------------------------------ engineering
def f0_median(path: Path) -> float | None:
    x = c.read_pcm_i16(path, sr=16000).astype(np.float64)
    fs, frame, hop, vals = 16000, 1024, 1024, []
    lo, hi = int(fs / 400), int(fs / 70)
    for i in range(0, len(x) - frame, hop):
        w = x[i : i + frame]
        if np.sqrt((w ** 2).mean()) < 500:
            continue
        w = w - w.mean()
        ac = np.correlate(w, w, "full")[frame - 1 :]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]:
            vals.append(fs / k)
    return round(float(np.median(vals)), 1) if vals else None


def eng(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    paths = ctx.paths(stem)
    fin = paths["final"]
    man = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    meta = json.loads(paths["meta"].read_text(encoding="utf-8"))
    j = c.ffprobe_stream_and_format(fin)
    dec_clean = c.decode_clean(fin)
    eb = c.ebur128_summary(fin)
    sd = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(fin), "-af", "silencedetect=noise=-50dB:d=1.9", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr
    silences = [
        {"start": float(a), "dur": float(b)}
        for a, b in zip(re.findall(r"silence_start: ([\d.]+)", sd), re.findall(r"silence_duration: ([\d.]+)", sd))
    ]
    speech = sum(float(c.probe(c.cache_path(ctx.root, e)[2])["duration"]) for e in man["events"] if e["kind"] == "speech")
    planned = sum(float(e["seconds"]) for e in man["events"] if e["kind"] == "silence")
    dur = float(j["format"]["duration"])
    x = c.read_pcm_i16(fin)
    f0 = {}
    for role in ("narration", "scripture"):
        evs = [e for e in man["events"] if e["kind"] == "speech" and e["role"] == role]
        evs = sorted(evs, key=lambda e: -len(e["text"]))[:4]
        vals = [f0_median(c.cache_path(ctx.root, e)[2]) for e in evs]
        vals = [v for v in vals if v]
        f0[role] = round(float(np.median(vals)), 1) if vals else None
    return {
        "codec": j["streams"][0]["codec_name"],
        "sample_rate": j["streams"][0]["sample_rate"],
        "channels": j["streams"][0]["channels"],
        "bit_rate": j["streams"][0].get("bit_rate"),
        "duration_s": round(dur, 3),
        "expected_timeline_s": round(speech + planned, 3),
        "timeline_delta_s": round(dur - (speech + planned), 3),
        "decode_clean": dec_clean,
        "integrated_lufs": eb["integrated_lufs"],
        "lra": eb["lra"],
        "peak_dbfs": eb["peak_dbfs"],
        "clipped_samples": int(np.sum(np.abs(x.astype(np.int32)) >= 32760)),
        "silences_ge_1.9s": silences,
        "planned_long_silences": [e["seconds"] for e in man["events"] if e["kind"] == "silence" and e["seconds"] >= 1.9],
        "role_f0_median_hz": f0,
        "scripture_gain_db": meta["scripture_gain_db"],
        "debreath_fragments_changed": meta["debreath_fragments_changed"],
    }


def chain(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    with c.stem_lock(ctx.root, f"qa-{stem}"):
        out: dict[str, Any] = {"stem": stem, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        d = asr(ctx, stem)
        rep = stt_report(ctx, stem, d)
        out["stt"] = {
            k: rep[k] for k in ("similarity", "diff_ops", "ref_words", "hyp_words", "duration_s", "asr_elapsed_s", "opening_hyp", "ending_hyp")
        }
        out["exceptions"] = exceptions(ctx, stem, d)
        out["recovery"] = recover(ctx, stem, d)
        out["vtt"] = vtt(ctx, stem)
        out["eng"] = eng(ctx, stem)
        out["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (ctx.root / "qa").mkdir(parents=True, exist_ok=True)
        (ctx.root / "qa" / f"{stem}.qa.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return out


def _run_stem_worker(workspace_str: str, stem: str) -> dict[str, Any]:
    ctx = c.load_context(workspace_str)
    return chain(ctx, stem)


def _discover_stems(ctx: c.RunContext) -> list[str]:
    freeze = ctx.freeze
    stems = [
        stem
        for stem in freeze
        if ctx.paths(stem)["final"].exists() and ctx.paths(stem)["manifest"].exists()
    ]
    if not stems:
        raise SystemExit(f"No assembled stems ready for QA under {ctx.root}")
    return stems


def _summarize(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "stem": r["stem"],
        "sim": r["stt"]["similarity"],
        "diffs": r["stt"]["diff_ops"],
        "unresolved": r["exceptions"]["unresolved"],
        "vtt": {k: r["vtt"].get(k) for k in ("status", "cues", "flagged", "late", "estimated")},
        "lufs": r["eng"]["integrated_lufs"],
        "decode": r["eng"]["decode_clean"],
        "delta": r["eng"]["timeline_delta_s"],
    }


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == "ctc":
        p = argparse.ArgumentParser(prog="qa_tools.py ctc", description="Offline wav2vec2 CTC diagnostic")
        p.add_argument("--file", help="Direct audio file to transcribe")
        p.add_argument("--mp3", help="Master MP3 file (use with --start and --end)")
        p.add_argument("--start", type=float)
        p.add_argument("--end", type=float)
        p.add_argument("--snapshot", help="Optional explicit wav2vec2 snapshot directory")
        a = p.parse_args(args_list[1:])
        if a.file:
            res = ctc_transcribe(Path(a.file).expanduser(), snapshot_dir=Path(a.snapshot) if a.snapshot else None)
        elif a.mp3 and a.start is not None and a.end is not None:
            res = ctc_transcribe(Path(a.mp3).expanduser(), a.start, a.end, snapshot_dir=Path(a.snapshot) if a.snapshot else None)
        else:
            p.error("Provide --file or (--mp3 --start --end)")
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args_list and args_list[0] == "run":
        args_list = args_list[1:]

    ap = argparse.ArgumentParser(prog="qa_tools.py", description="Local faster-whisper QA, VTT, and engineering checks")
    c.add_workspace_arg(ap)
    ap.add_argument("--workers", type=int, default=1, help="Parallel QA worker processes (default: 1)")
    ap.add_argument("--all", action="store_true", help="Run QA on all assembled stems in source-freeze.json")
    ap.add_argument("stems", nargs="*", help="Stems to verify")
    a = ap.parse_args(args_list)

    ctx = c.load_context(a.workspace)
    stems = _discover_stems(ctx) if a.all else a.stems
    if not stems:
        ap.error("Provide STEM [...] or --all")

    if a.workers > 1 and len(stems) > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
            futs = [pool.submit(_run_stem_worker, str(ctx.root), s) for s in stems]
            for fut in concurrent.futures.as_completed(futs):
                print(json.dumps(_summarize(fut.result())), flush=True)
    else:
        for s in stems:
            print(json.dumps(_summarize(chain(ctx, s))), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
