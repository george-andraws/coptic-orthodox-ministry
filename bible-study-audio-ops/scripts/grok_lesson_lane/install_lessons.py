#!/usr/bin/env python3
"""Guarded install of accepted lesson narrations into the vault (per-lesson audio/ folder next to the note).

stages:  preflight | install | replace | readback   (--stems a,b,c or --all; --replace for existing audio)

Writes per lesson: audio/<stem>.mp3, audio/<stem>.vtt, audio/<stem>.tts-metadata.json, audio/<stem> - transcript.txt, and
ONE edit to <stem>.md: an `audio:` block inserted after `updated:`. Nothing existing is overwritten; each note write is
guarded by the frozen source hash, delta-checked (body bytes and every other YAML value identical) and read back.
A note that cannot be read/written (File Provider deadlock) is HELD and reported, never forced.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import written_units  # noqa: E402
from grok_lesson_lane import common as c  # noqa: E402


class Deadlock(Exception):
    pass


def _alarm(_s: int, _f: Any) -> None:
    raise Deadlock("timeout")


signal.signal(signal.SIGALRM, _alarm)


def safe_read(p: Path, secs: int = 25) -> bytes | None:
    if c.is_dataless(p):
        return None
    signal.alarm(secs)
    try:
        b = p.read_bytes()
        signal.alarm(0)
        return b
    except (OSError, Deadlock):
        signal.alarm(0)
        return None


def adir(ctx: c.RunContext, stem: str) -> Path:
    return Path(ctx.freeze[stem]["audio_dir"])


def note_path(ctx: c.RunContext, stem: str) -> Path:
    return Path(ctx.freeze[stem]["path"])


def patch_frontmatter(b: bytes, duration: str) -> bytes:
    s = b.decode("utf-8")
    end = s.index("\n---\n", 4)
    fm, rest = s[4:end], s[end:]
    if re.search(r"(?m)^audio:", fm):
        raise RuntimeError("audio block already present")
    lines = fm.split("\n")
    idx = max(i for i, l in enumerate(lines) if l.startswith("updated:"))
    lines[idx + 1 : idx + 1] = ["audio:", f'  duration: "{duration}"', '  transcript: ""', '  spotify: ""']
    return ("---\n" + "\n".join(lines) + rest).encode("utf-8")


def check_patch(old: bytes, new: bytes, duration: str) -> None:
    o, n = old.decode("utf-8"), new.decode("utf-8")
    oe, ne = o.index("\n---\n", 4), n.index("\n---\n", 4)
    assert o[oe:] == n[ne:], "body bytes changed"
    ofm, nfm = yaml.safe_load(o[4:oe]), yaml.safe_load(n[4:ne])
    assert nfm.pop("audio") == {"duration": duration, "transcript": "", "spotify": ""}, "audio block wrong"
    assert nfm == ofm, "non-audio YAML values changed"
    assert len(re.findall(r"(?m)^audio:", n[4:ne])) == 1
    removed = [l for l in o[4:oe].split("\n") if l not in n[4:ne].split("\n")]
    assert not removed, f"original frontmatter lines removed: {removed}"


def _audio_block_span(lines: list[str]) -> tuple[int, int] | None:
    start = next((i for i, l in enumerate(lines) if re.match(r"^audio:\s*(?:false)?\s*$", l)), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines) and (lines[end].startswith((" ", "\t")) or not lines[end].strip()):
        end += 1
    return start, end


def patch_frontmatter_replace(b: bytes, duration: str) -> bytes:
    s = b.decode("utf-8")
    end = s.index("\n---\n", 4)
    fm, rest = s[4:end], s[end:]
    parsed = yaml.safe_load(fm) or {}
    if not isinstance(parsed.get("audio"), dict):
        lines = fm.split("\n")
        span = _audio_block_span(lines)
        if span is not None:
            del lines[span[0] : span[1]]
            b = ("---\n" + "\n".join(lines) + rest).encode("utf-8")
        return patch_frontmatter(b, duration)
    lines = fm.split("\n")
    span = _audio_block_span(lines)
    assert span is not None, "missing audio: block"
    sa, ea = span
    new_block = ["audio:"]
    saw_duration = False
    for line in lines[sa + 1 : ea]:
        if re.match(r"^\s+status:\s*", line):
            continue
        if re.match(r"^\s+duration:\s*", line):
            new_block.append(f'  duration: "{duration}"')
            saw_duration = True
        else:
            new_block.append(line)
    if not saw_duration:
        new_block.insert(1, f'  duration: "{duration}"')
    lines[sa:ea] = new_block
    return ("---\n" + "\n".join(lines) + rest).encode("utf-8")


def check_patch_replace(old: bytes, new: bytes, duration: str) -> None:
    o, n = old.decode("utf-8"), new.decode("utf-8")
    oe, ne = o.index("\n---\n", 4), n.index("\n---\n", 4)
    assert o[oe:] == n[ne:], "body bytes changed"
    ofm, nfm = yaml.safe_load(o[4:oe]), yaml.safe_load(n[4:ne])
    old_audio = ofm.pop("audio", None)
    new_audio = nfm.pop("audio", None)
    assert nfm == ofm, "non-audio YAML values changed"
    if isinstance(old_audio, dict):
        expected_audio = dict(old_audio)
        expected_audio.pop("status", None)
        expected_audio["duration"] = duration
        assert new_audio == expected_audio, f"audio block mismatch: {new_audio!r} != {expected_audio!r}"
    else:
        assert new_audio == {"duration": duration, "transcript": "", "spotify": ""}, "audio block wrong"
    assert len(re.findall(r"(?m)^audio:", n[4:ne])) == 1
    olines, nlines = o[4:oe].split("\n"), n[4:ne].split("\n")
    osp, nsp = _audio_block_span(olines), _audio_block_span(nlines)
    assert osp and nsp
    assert olines[: osp[0]] + olines[osp[1] :] == nlines[: nsp[0]] + nlines[nsp[1] :], "non-audio frontmatter lines changed"


def installed_meta(
    ctx: c.RunContext,
    stem: str,
    vtt_report: dict[str, Any],
    vtt_sha: str,
    now: str,
    source_body_sha256: str | None = None,
) -> dict[str, Any]:
    m = json.loads(ctx.paths(stem)["meta"].read_text(encoding="utf-8"))
    if source_body_sha256 is not None:
        m["source_body_sha256"] = source_body_sha256
    A = adir(ctx, stem)
    m.update(
        {
            "final_path": str(A / f"{stem}.mp3"),
            "transcript": str(A / f"{stem} - transcript.txt"),
            "source_note": f"../{stem}.md",
            "audio_path": f"{stem}.mp3",
            "filename_matches_markdown_stem": True,
            "installed_at": now,
            "transcript_vtt": str(A / f"{stem}.vtt"),
            "transcript_vtt_sha256": vtt_sha,
            "transcript_vtt_cues": vtt_report["cue_count"],
            "transcript_vtt_flagged_paragraphs": vtt_report.get("flagged_paragraphs", []),
            "transcript_vtt_timing": {
                "mode": "whole-file window (builder diagnosis: %s)" % vtt_report["diagnosis"],
                "early_word_anchored": vtt_report["timing_quality"]["early_word_anchored_count"],
                "late_word_anchored": vtt_report["timing_quality"]["late_word_anchored_count"],
                "estimated_or_interpolated": vtt_report["timing_quality"]["estimated_or_interpolated_count"],
                "within_one_second_rate": None,
                "note": "measured onset accuracy not calibrated",
            },
            "recognition": {"model": "faster-whisper medium.en int8 CPU", "pass": "single primary pass reused for QA and subtitles"},
        }
    )
    return m


def preflight(ctx: c.RunContext, stems: list[str], replace: bool = False) -> dict[str, Any]:
    mnv = c.load_vtt_builder()
    freeze = ctx.freeze
    res: dict[str, Any] = {}
    for stem in stems:
        r: dict[str, Any] = {}
        p = ctx.paths(stem)
        fin = p["final"]
        meta = json.loads(p["meta"].read_text(encoding="utf-8"))
        sha = c.sha_f(fin)
        r["accepted"] = (ctx.root / "accepted" / f"{stem}.accepted.json").exists()
        r["final_sha_matches_meta"] = sha == meta["sha256"]
        asr_doc = json.loads((ctx.root / "asr" / f"{stem}.words.json").read_text(encoding="utf-8"))
        r["asr_bound_to_master"] = asr_doc["audio_sha256"] == sha
        vtt_txt = (ctx.root / "vtt" / f"{stem}.vtt").read_text(encoding="utf-8")
        rep = json.loads((ctx.root / "vtt" / f"{stem}.report.json").read_text(encoding="utf-8"))
        r["vtt_report_verified"] = rep["status"] == "verified" and rep["audio_sha256"] == sha and rep["audio_sha256_after"] == sha
        m = re.search(r"audio-sha256\s+([0-9a-f]{64})", vtt_txt)
        r["vtt_binds_master"] = bool(m) and m.group(1) == sha
        view_txt = p["view"].read_text(encoding="utf-8")
        expected = [s for u in mnv.extract_written_units(view_txt) for s in u["sentences"]]
        try:
            mnv.structural_check(vtt_txt, expected, sha, mnv.ffprobe_duration(fin))
            r["vtt_structural"] = True
        except Exception as exc:  # noqa: BLE001
            r["vtt_structural"] = f"FAIL {exc}"
        r["vtt_cues_parsed"] = len(mnv.parse_vtt(vtt_txt))
        b = safe_read(note_path(ctx, stem))
        if b is None:
            r["note"] = "UNREADABLE (File Provider deadlock / dataless) -> frontmatter held"
        else:
            r["note"] = "readable"
            r["note_matches_frozen"] = c.sha_b(b) == freeze[stem]["sha256"]
            if replace:
                check_patch_replace(b, patch_frontmatter_replace(b, meta["duration"]), meta["duration"])
            else:
                check_patch(b, patch_frontmatter(b, meta["duration"]), meta["duration"])
            r["patch_valid"] = True
        A = adir(ctx, stem)
        target_names = (f"{stem}.mp3", f"{stem}.vtt", f"{stem}.tts-metadata.json", f"{stem} - transcript.txt")
        if replace:
            r["targets_replaceable"] = True
            r["dataless_targets"] = [n for n in target_names if (A / n).exists() and c.is_dataless(A / n)]
        else:
            r["targets_absent"] = not any((A / n).exists() for n in target_names)
        res[stem] = r
    return res


def write_atomic(dst: Path, data: bytes) -> None:
    tmp = dst.parent / f".{dst.name}.installing"
    tmp.write_bytes(data)
    os.replace(tmp, dst)


def _backup_existing_file(src: Path, backup_dir: Path) -> str:
    backup_dir.mkdir(parents=True, exist_ok=True)
    if c.is_dataless(src):
        remote = c.gdrive_remote_for_path(src)
        if not remote:
            raise RuntimeError(f"Dataless file outside Google Drive mount cannot be backed up safely: {src}")
        subprocess.run(["rclone", "copy", remote, str(backup_dir), "--checksum"], check=True)
        dst = backup_dir / src.name
        if not dst.exists():
            raise RuntimeError(f"rclone backup did not produce {dst}")
        return "rclone"
    shutil.copy2(src, backup_dir / src.name)
    return "local_copy"


def _write_and_record(
    ctx: c.RunContext,
    stems: list[str],
    replace_mode: bool = False,
) -> dict[str, Any]:
    with c.stem_lock(ctx.root, "install"):
        pf = preflight(ctx, stems, replace=replace_mode)
        req_target = "targets_replaceable" if replace_mode else "targets_absent"
        must = ["accepted", "final_sha_matches_meta", "asr_bound_to_master", "vtt_report_verified", "vtt_binds_master", "vtt_structural", req_target]
        bad = {}
        for s, r in pf.items():
            miss = [k for k in must if r.get(k) is not True]
            if r["note"] == "readable":
                miss += [k for k in ("note_matches_frozen", "patch_valid") if r.get(k) is not True]
            elif not r["note"].startswith("UNREADABLE"):
                miss.append("note")
            if miss:
                bad[s] = miss
        if bad:
            raise SystemExit("preflight failed: " + json.dumps(bad, indent=1))
        freeze = ctx.freeze
        journal_path = ctx.root / "install-journal.json"
        now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        journal = json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.exists() else {"runs": [], "items": {}}
        journal["runs"].append({"started": now, "mode": "replace" if replace_mode else "install", "stems": stems})
        journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        for stem in stems:
            p = ctx.paths(stem)
            A = adir(ctx, stem)
            A.mkdir(parents=True, exist_ok=True)
            meta0 = json.loads(p["meta"].read_text(encoding="utf-8"))
            vtt_rep = json.loads((ctx.root / "vtt" / f"{stem}.report.json").read_text(encoding="utf-8"))
            vtt_b = (ctx.root / "vtt" / f"{stem}.vtt").read_bytes()
            backups: dict[str, str] = {}
            backup_dir: Path | None = None
            if replace_mode:
                backup_dir = ctx.root / "replaced" / stem / time.strftime("%Y%m%dT%H%M%S")
                for n in (f"{stem}.mp3", f"{stem}.vtt", f"{stem}.tts-metadata.json", f"{stem} - transcript.txt"):
                    existing_dst = A / n
                    if existing_dst.exists():
                        backups[n] = _backup_existing_file(existing_dst, backup_dir)
            files = {
                A / f"{stem}.mp3": p["final"].read_bytes(),
                A / f"{stem}.vtt": vtt_b,
                A / f"{stem} - transcript.txt": p["transcript"].read_bytes(),
            }
            item: dict[str, Any] = {"media": {}, "frontmatter": None, "audio_dir": str(A)}
            if replace_mode and backup_dir is not None:
                item["backup_dir"] = str(backup_dir)
                item["backup_methods"] = backups
            for dst, data in files.items():
                if not replace_mode:
                    assert not dst.exists(), f"refusing to overwrite {dst}"
                write_atomic(dst, data)
                ok = c.sha_f(dst) == c.sha_b(data)
                item["media"][dst.name] = {"sha256": c.sha_b(data), "bytes": len(data), "readback_ok": ok}
                assert ok, f"readback mismatch {dst}"
            np = note_path(ctx, stem)
            b = safe_read(np)
            patch_fn = patch_frontmatter_replace if replace_mode else patch_frontmatter
            check_fn = check_patch_replace if replace_mode else check_patch
            snap_bytes = p["snap"].read_bytes()
            snap_body_sha = written_units.source_body_sha256(snap_bytes.decode("utf-8"))
            verified_body_sha: str | None = None
            if b is None:
                item["frontmatter"] = {
                    "status": "HELD",
                    "reason": "note unreadable: Google Drive File Provider deadlock / dataless",
                    "frozen_source_sha256": freeze[stem]["sha256"],
                }
                new = patch_fn(snap_bytes, meta0["duration"])
                check_fn(snap_bytes, new, meta0["duration"])
                (ctx.root / "held").mkdir(exist_ok=True)
                (ctx.root / "held" / f"{stem}.md.patched").write_bytes(new)
                item["frontmatter"]["staged_patched_note"] = str(ctx.root / "held" / f"{stem}.md.patched")
            else:
                assert c.sha_b(b) == freeze[stem]["sha256"], "note changed since freeze"
                new = patch_fn(b, meta0["duration"])
                check_fn(b, new, meta0["duration"])
                write_atomic(np, new)
                rb = safe_read(np)
                assert rb == new, "note readback mismatch"
                installed_body_sha = written_units.source_body_sha256(rb.decode("utf-8"))
                item["frontmatter"] = {
                    "status": "REPLACED" if replace_mode else "PATCHED",
                    "before_sha256": c.sha_b(b),
                    "after_sha256": c.sha_b(new),
                }
                if installed_body_sha == snap_body_sha:
                    verified_body_sha = snap_body_sha
                else:
                    item["frontmatter"]["source_body_sha256_mismatch"] = {
                        "frozen": snap_body_sha,
                        "installed": installed_body_sha,
                    }
                if replace_mode and backup_dir is not None:
                    item["frontmatter"]["backup_dir"] = str(backup_dir)
            mm = installed_meta(ctx, stem, vtt_rep, c.sha_b(vtt_b), now, source_body_sha256=verified_body_sha)
            mdst = A / f"{stem}.tts-metadata.json"
            mb = (json.dumps(mm, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            if not replace_mode:
                assert not mdst.exists()
            write_atomic(mdst, mb)
            item["media"][mdst.name] = {"sha256": c.sha_b(mb), "bytes": len(mb), "readback_ok": c.sha_f(mdst) == c.sha_b(mb)}
            prev_hist = list((journal["items"].get(stem) or {}).get("replaced_history", []))
            if replace_mode:
                prev_hist.append({"at": now, "backup_dir": str(backup_dir), "frontmatter": item["frontmatter"]})
                item["replaced_history"] = prev_hist
            journal["items"][stem] = item
            journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        journal["runs"][-1]["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        return {s: {"frontmatter": journal["items"][s]["frontmatter"]["status"]} for s in stems}


def install(ctx: c.RunContext, stems: list[str]) -> dict[str, Any]:
    return _write_and_record(ctx, stems, replace_mode=False)


def replace(ctx: c.RunContext, stems: list[str]) -> dict[str, Any]:
    return _write_and_record(ctx, stems, replace_mode=True)


def readback(ctx: c.RunContext, stems: list[str]) -> dict[str, Any]:
    mnv = c.load_vtt_builder()
    jr = json.loads((ctx.root / "install-journal.json").read_text(encoding="utf-8"))
    out: dict[str, Any] = {}
    for stem in stems:
        it = jr["items"][stem]
        A = adir(ctx, stem)
        r: dict[str, Any] = {}
        for name, rec in it["media"].items():
            p = A / name
            r[name] = p.exists() and c.sha_f(p) == rec["sha256"] and p.stat().st_size == rec["bytes"]
        fin = A / f"{stem}.mp3"
        r["mp3_decodes"] = c.decode_clean(fin)
        meta = json.loads((A / f"{stem}.tts-metadata.json").read_text(encoding="utf-8"))
        r["mp3_duration_matches_meta"] = abs(mnv.ffprobe_duration(fin) - meta["duration_seconds"]) < 0.05
        vtt_m = re.search(r"audio-sha256\s+([0-9a-f]{64})", (A / f"{stem}.vtt").read_text(encoding="utf-8"))
        r["vtt_binds_installed_mp3"] = bool(vtt_m) and vtt_m.group(1) == c.sha_f(fin)
        b = safe_read(note_path(ctx, stem))
        fm_status = it["frontmatter"]["status"]
        if fm_status in ("PATCHED", "REPLACED"):
            r["note_after_sha_ok"] = b is not None and c.sha_b(b) == it["frontmatter"]["after_sha256"]
            snap = ctx.paths(stem)["snap"].read_bytes()
            assert b is not None
            (check_patch_replace if fm_status == "REPLACED" else check_patch)(snap, b, meta["duration"])
            r["note_delta_is_audio_block_only"] = True
            snap_body_sha = written_units.source_body_sha256(snap.decode("utf-8"))
            r["metadata_has_source_body_sha256"] = (
                meta.get("source_body_sha256") == snap_body_sha == written_units.source_body_sha256(b.decode("utf-8"))
            )
        else:
            r["note"] = "HELD (unreadable)" if b is None else "readable now"
        out[stem] = r
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Guarded vault install of accepted lesson narrations")
    c.add_workspace_arg(ap)
    ap.add_argument("stage", choices=["preflight", "install", "replace", "readback"])
    ap.add_argument("--stems", help="Comma-separated stems")
    ap.add_argument("--all", action="store_true", help="Operate on all accepted/*.accepted.json stems")
    ap.add_argument("--replace", action="store_true", help="Preflight in replace mode (allows existing targets and stale status)")
    a = ap.parse_args(argv)
    ctx = c.load_context(a.workspace)
    if a.all:
        stems = sorted(p.name[: -len(".accepted.json")] for p in (ctx.root / "accepted").glob("*.accepted.json"))
    elif a.stems:
        stems = [s for s in a.stems.split(",") if s]
    else:
        ap.error("Provide --stems a,b,c or --all")
    if not stems:
        raise SystemExit("No matching accepted stems found")
    if a.stage == "preflight":
        out = preflight(ctx, stems, replace=a.replace)
    elif a.stage == "install":
        out = install(ctx, stems)
    elif a.stage == "replace":
        out = replace(ctx, stems)
    else:
        out = readback(ctx, stems)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
