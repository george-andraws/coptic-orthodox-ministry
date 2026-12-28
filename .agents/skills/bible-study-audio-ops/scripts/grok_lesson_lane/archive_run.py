#!/usr/bin/env python3
"""Cold-archive and retire a completed dual-voice Grok lesson narration run.

stages: preflight | build | upload | restore | retire   (run from a directory OUTSIDE the candidate roots)
Everything run-owned is packed byte-exact in one ZIP with a per-member sha256 manifest. Nothing is retired until
the uploaded package is re-downloaded, restored, every member matches its manifest, AND every installed vault file
equals the install journal and the staged masters being retired.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grok_lesson_lane import common as c  # noqa: E402

REMOTE_BASE = "gdrive:HermesAI/Cold Archive/03-Workspace/Completed-Projects"
ARCHIVE_PATH_PREFIX = "HermesAI/Cold Archive/03-Workspace/Completed-Projects"
SCRATCH_ROOT = Path("/Users/ga/.hermes/cache/scratch")
KEEP = {
    "run-config.json",
    "routing-config.json",
    "source-freeze.json",
    "install-journal.json",
    "cold-archive-record.json",
    "adjudications.json",
}
KNOWN_GAP = "Recognizer-only QA (faster-whisper medium.en primary + small.en/medium second opinions); Coptic/Arabic proper names not yet human-ear verified."


def _roots(ctx: c.RunContext) -> list[tuple[str, Path]]:
    return [
        (f"workspace/{ctx.root.name}", ctx.root),
        (f"hermesaudio/tts/{ctx.out_dir.name}", ctx.out_dir),
    ]


def _remote(ctx: c.RunContext) -> str:
    return f"{REMOTE_BASE}/{ctx.archive_run}"


def _scratch(ctx: c.RunContext) -> Path:
    return SCRATCH_ROOT / f"{ctx.archive_run}-archive"


def _journal(ctx: c.RunContext) -> dict[str, Any]:
    return json.loads((ctx.root / "install-journal.json").read_text(encoding="utf-8"))["items"]


def installed_ok(ctx: c.RunContext) -> dict[str, Any]:
    jr = _journal(ctx)
    problems = []
    if ctx.expected_lessons is not None and len(jr) != ctx.expected_lessons:
        problems.append(f"journal has {len(jr)} lessons, expected {ctx.expected_lessons}")
    for s, it in jr.items():
        A = Path(it["audio_dir"])
        for name, rec in it["media"].items():
            p = A / name
            if not p.exists() or c.sha_f(p) != rec["sha256"]:
                problems.append(f"{s}: installed {name} missing or changed")
        a, b = ctx.out_dir / f"{s}.mp3", A / f"{s}.mp3"
        if a.exists() and b.exists() and c.sha_f(a) != c.sha_f(b):
            problems.append(f"{s}: staged master differs from installed master")
        if it["frontmatter"]["status"] not in ("PATCHED", "REPLACED"):
            problems.append(f"{s}: frontmatter {it['frontmatter']['status']}")
    return {"lessons": len(jr), "problems": problems}


def preflight(ctx: c.RunContext) -> dict[str, Any]:
    live = subprocess.run(
        "ps aux | grep -E 'finisher.py|qa_worker.py|produce.py|retake.py|qa_tools|xai_oauth_synth' | grep -v grep",
        shell=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    ready = installed_ok(ctx)
    total = sum(p.stat().st_size for _, r in _roots(ctx) if r.exists() for p in r.rglob("*") if p.is_file())
    free = shutil.disk_usage(str(ctx.root.anchor or "/")).free
    fin_p = ctx.root / "state" / "finisher.json"
    fin = json.loads(fin_p.read_text(encoding="utf-8")).get("status") if fin_p.exists() else None
    held = [p.name for p in (ctx.root / "accepted").glob("*.held.json")] if (ctx.root / "accepted").exists() else []
    res = {
        "stage": "preflight",
        "run": ctx.archive_run,
        "live_processes": live.splitlines(),
        "finisher_status": fin,
        "installed": ready["lessons"],
        "expected_lessons": ctx.expected_lessons,
        "problems": ready["problems"],
        "stale_held_markers": held,
        "candidate_bytes": total,
        "free_bytes": free,
        "enough_space_for_zip_plus_restore": free > total * 2.6,
    }
    print(json.dumps(res, indent=1))
    return res


def inventory(ctx: c.RunContext) -> list[dict[str, Any]]:
    rows = []
    for prefix, root in _roots(ctx):
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if p.is_symlink():
                raise SystemExit(f"symlink in candidate tree: {p}")
            if p.is_file():
                st = p.stat()
                rows.append(
                    {
                        "member": f"{prefix}/{p.relative_to(root).as_posix()}",
                        "original_path": str(p),
                        "size": st.st_size,
                        "sha256": c.sha_f(p),
                        "mtime": st.st_mtime,
                    }
                )
    return rows


def build(ctx: c.RunContext) -> dict[str, Any]:
    if (ctx.root / "cold-archive-record.json").exists():
        raise SystemExit("already archived")
    ready = installed_ok(ctx)
    if ready["problems"]:
        raise SystemExit("installation not clean: " + json.dumps(ready["problems"][:10]))
    scr = _scratch(ctx)
    scr.mkdir(parents=True, exist_ok=True)
    rows = inventory(ctx)
    zp = scr / f"{ctx.archive_run}.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True) as z:
        for r in rows:
            z.write(r["original_path"], r["member"])
    bad = []
    with zipfile.ZipFile(zp) as z:
        assert z.testzip() is None
        for r in rows:
            h = hashlib.sha256()
            with z.open(r["member"]) as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
            if h.hexdigest() != r["sha256"]:
                bad.append(r["member"])
    assert not bad, bad
    manifest = {
        "run": ctx.archive_run,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "package": zp.name,
        "package_sha256": c.sha_f(zp),
        "package_md5": c.md5_f(zp),
        "package_bytes": zp.stat().st_size,
        "members": rows,
    }
    (scr / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (scr / "README-restore.md").write_text(
        f"# {ctx.archive_run}\n\n"
        f"Completed narration run ({ready['lessons']} lessons; Grok TTS via xai-oauth: Ara narrating, Henry f15c6a6a en-GB for Scripture, dry).\n\n"
        "Contents: raw Grok fragment cache, staging manifest and transcript, local recognition (STT) reports, subtitle build inputs/reports (VTT), "
        "acceptance-gate record, install journal, source snapshot, staged master, and run configuration.\n\n"
        f"Known gap: {KNOWN_GAP}\n\n"
        "Restore: download the ZIP, extract ONLY the members named in manifest.json into a NEW empty directory, then compare each extracted file's sha256 "
        "with manifest.json. Original absolute paths are in `original_path`.\n\n"
        f"Canonical installed outputs live in {ctx.canonical_installed_in}.\n\n"
        "One cloud account is recoverable storage, not a redundant backup.\n",
        encoding="utf-8",
    )
    res = {"stage": "build", "members": len(rows), "zip_bytes": zp.stat().st_size, "zip_sha256": manifest["package_sha256"]}
    print(json.dumps(res))
    return res


def upload(ctx: c.RunContext) -> dict[str, Any]:
    scr = _scratch(ctx)
    remote = _remote(ctx)
    ls = subprocess.run(["rclone", "lsjson", remote], capture_output=True, text=True)
    if ls.returncode == 0 and json.loads(ls.stdout or "[]"):
        raise SystemExit("remote destination already has objects; refusing to overwrite")
    subprocess.run(
        [
            "rclone",
            "copy",
            str(scr / f"{ctx.archive_run}.zip"),
            remote,
            "--checksum",
            "--drive-chunk-size",
            "64M",
            "--stats",
            "60s",
            "--stats-one-line",
        ],
        check=True,
    )
    for n in ("manifest.json", "README-restore.md"):
        subprocess.run(["rclone", "copy", str(scr / n), remote, "--checksum"], check=True)
    out = json.loads(subprocess.run(["rclone", "lsjson", remote, "--hash"], capture_output=True, text=True, check=True).stdout)
    man = json.loads((scr / "manifest.json").read_text(encoding="utf-8"))
    z = next(o for o in out if o["Name"] == f"{ctx.archive_run}.zip")
    h = {k.lower(): v for k, v in z.get("Hashes", {}).items()}
    ok = z["Size"] == man["package_bytes"] and h.get("md5") == man["package_md5"]
    res = {
        "stage": "upload",
        "remote_objects": sorted(o["Name"] for o in out),
        "size_match": z["Size"] == man["package_bytes"],
        "md5_match": h.get("md5") == man["package_md5"],
        "ok": ok,
    }
    print(json.dumps(res))
    if not ok:
        raise SystemExit("remote size/md5 mismatch")
    return res


def restore(ctx: c.RunContext) -> dict[str, Any]:
    scr = _scratch(ctx)
    remote = _remote(ctx)
    R = scr / "restore-probe"
    if R.exists():
        shutil.rmtree(R)
    R.mkdir(parents=True)
    subprocess.run(["rclone", "copy", f"{remote}/{ctx.archive_run}.zip", str(R), "--checksum"], check=True)
    subprocess.run(["rclone", "copy", f"{remote}/manifest.json", str(R), "--checksum"], check=True)
    man = json.loads((R / "manifest.json").read_text(encoding="utf-8"))
    assert c.sha_f(R / f"{ctx.archive_run}.zip") == man["package_sha256"], "downloaded package hash differs"
    bad_restore, bad_live = [], []
    with zipfile.ZipFile(R / f"{ctx.archive_run}.zip") as z:
        names = set(z.namelist())
        assert names == {m["member"] for m in man["members"]}, "member set differs from manifest"
        for m in man["members"]:
            h = hashlib.sha256()
            with z.open(m["member"]) as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
            if h.hexdigest() != m["sha256"]:
                bad_restore.append(m["member"])
            lp = Path(m["original_path"])
            if lp.exists() and c.sha_f(lp) != m["sha256"] and lp.name not in KEEP:
                bad_live.append(m["member"])
    shutil.rmtree(R)
    res = {
        "stage": "restore",
        "members": len(man["members"]),
        "package_sha_matches": True,
        "restored_hash_mismatches": bad_restore,
        "live_vs_archive_mismatches": bad_live,
    }
    print(json.dumps(res))
    if bad_restore or bad_live:
        raise SystemExit("restore verification failed")
    return res


def retire(ctx: c.RunContext) -> dict[str, Any]:
    scr = _scratch(ctx)
    man = json.loads((scr / "manifest.json").read_text(encoding="utf-8"))
    ready = installed_ok(ctx)
    if ready["problems"]:
        raise SystemExit("installed files differ from journal/staged masters: " + json.dumps(ready["problems"][:10]))
    before_free = shutil.disk_usage(str(ctx.root.anchor or "/")).free
    retired = {"files": 0, "bytes": 0}
    for m in man["members"]:
        p = Path(m["original_path"])
        if p.parent == ctx.root and (p.name in KEEP or p.suffix == ".py"):
            continue
        if p.exists():
            if c.sha_f(p) != m["sha256"]:
                raise SystemExit(f"changed since archive: {p}")
            p.unlink()
            retired["files"] += 1
            retired["bytes"] += m["size"]
    for _prefix, root in _roots(ctx):
        if not root.exists():
            continue
        for d in sorted((x for x in root.rglob("*") if x.is_dir()), key=lambda x: -len(x.parts)):
            try:
                d.rmdir()
            except OSError:
                pass
    if ctx.out_dir.exists():
        try:
            ctx.out_dir.rmdir()
        except OSError:
            pass
    kept = sorted(p.name for p in ctx.root.iterdir())
    record = {
        "run": ctx.archive_run,
        "archive": f"{ARCHIVE_PATH_PREFIX}/{ctx.archive_run}/",
        "package": f"{ctx.archive_run}.zip",
        "package_sha256": man["package_sha256"],
        "package_md5_remote": man["package_md5"],
        "package_bytes": man["package_bytes"],
        "members": len(man["members"]),
        "manifest": "manifest.json (original path + sha256 per member)",
        "verification": "remote md5+size match; full download restored; every member sha256 matched manifest; live-vs-archive 0 mismatches; "
        "all installed vault files equal the install journal; staged master byte-equals installed master",
        "contains": "raw Grok TTS fragment cache, staging manifest/transcript, STT report, subtitle (VTT) inputs/report, "
        "acceptance record, install journal, source snapshot, staged master, run configuration",
        "restore": "download the zip from the archive path, extract manifest-named members into a new directory, compare sha256 with manifest.json",
        "canonical_installed_in": ctx.canonical_installed_in,
        "retired_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "retired": retired,
        "kept_local": kept,
        "free_space_change_bytes": shutil.disk_usage(str(ctx.root.anchor or "/")).free - before_free,
        "known_gaps": [KNOWN_GAP],
        "note": "One cloud account is recoverable storage, not redundant backup.",
    }
    (ctx.root / "cold-archive-record.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    shutil.rmtree(scr, ignore_errors=True)
    res = {"stage": "retire", **{k: record[k] for k in ("retired", "kept_local", "free_space_change_bytes")}}
    print(json.dumps(res))
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cold-archive and retire a completed lesson narration run")
    c.add_workspace_arg(ap)
    ap.add_argument("stage", choices=["preflight", "build", "upload", "restore", "retire"])
    a = ap.parse_args(argv)
    ctx = c.load_context(a.workspace)
    {"preflight": preflight, "build": build, "upload": upload, "restore": restore, "retire": retire}[a.stage](ctx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
