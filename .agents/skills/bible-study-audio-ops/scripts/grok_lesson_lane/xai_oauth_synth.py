#!/usr/bin/env python3
"""xAI OAuth TTS preflight, synthesis, and safe fragment retake for dry series lessons.

Must be invoked via:
  python3 /Users/ga/.hermes/skills/note-taking/bible-study-audio-ops/scripts/hermes_runtime_script.py \
    /Users/ga/.hermes/skills/note-taking/bible-study-audio-ops/scripts/grok_lesson_lane/xai_oauth_synth.py \
    --workspace <dir> <preflight|synth|retake> ...

Enforces strict `xai-oauth` credential resolution (`prefer_api_key=False`), never prints or stores
tokens/account IDs, and never falls back to XAI_API_KEY or any other provider.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hermes_cli.auth_xai import resolve_xai_http_credentials
from hermes_cli.version_info import hermes_user_agent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grok_lesson_lane import common as c  # noqa: E402


def sanitize_text(text: str) -> str:
    cleaned = re.sub(r"Bearer\s+[A-Za-z0-9._\-]+", "Bearer <redacted>", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b", "<uuid-redacted>", cleaned)
    cleaned = re.sub(r'("(?:team_id|account_id|user_id|client_id|sub|organization_id)"\s*:\s*)"[^"]+"', r'\1"<redacted>"', cleaned, flags=re.IGNORECASE)
    return cleaned[:1000]


def probe_and_decode(path: Path) -> dict[str, Any]:
    info = c.ffprobe_stream_and_format(path)
    if not c.decode_clean(path):
        raise RuntimeError(f"ffmpeg decode failed for {path.name}")
    return info


def resolve_oauth(force_refresh: bool = False, api_key_hint: str | None = None) -> dict[str, str]:
    creds = resolve_xai_http_credentials(
        prefer_api_key=False,
        force_refresh=force_refresh,
        api_key_hint=api_key_hint,
    )
    provider = str(creds.get("provider") or "")
    token = str(creds.get("api_key") or "").strip()
    base_url = str(creds.get("base_url") or "").strip().rstrip("/")
    if provider != "xai-oauth" or not token or not base_url:
        raise RuntimeError(f"Expected xai-oauth with non-empty token and base_url; got provider={provider!r} -- refusing fallback")
    return {"provider": provider, "api_key": token, "base_url": base_url}


def http_call(method: str, url: str, headers: dict[str, str], body: bytes | None = None, timeout: int = 120) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        hdrs = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, hdrs, exc.read()


class QuotaStop(SystemExit):
    pass


def tts_request(text: str, voice: str, lang: str, out: Path, creds: dict[str, str]) -> dict[str, Any]:
    payload = {
        "text": text,
        "voice_id": voice,
        "language": lang,
        "output_format": {"codec": "mp3", "sample_rate": c.SR, "bit_rate": c.BIT_RATE},
        "optimize_streaming_latency": 0,
        "text_normalization": True,
    }
    body = json.dumps(payload).encode("utf-8")
    token = creds["api_key"]
    base = creds["base_url"].rstrip("/")
    ua = hermes_user_agent("Hermes-Agent")
    last: Exception | None = None
    refreshed = False

    for attempt in range(1, 7):
        try:
            status, _hdrs, resp_bytes = http_call(
                "POST",
                f"{base}/tts",
                {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": ua},
                body=body,
                timeout=180,
            )
            if status == 200 and len(resp_bytes) > 1000 and not resp_bytes.lstrip().startswith(b"{"):
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp = out.with_suffix(".mp3.part")
                tmp.write_bytes(resp_bytes)
                info = probe_and_decode(tmp)
                tmp.replace(out)
                return {
                    "http_status": 200,
                    "bytes": len(resp_bytes),
                    "sha256": c.sha_f(out),
                    "duration": float(info["format"]["duration"]),
                    "sample_rate": int(info["streams"][0]["sample_rate"]),
                    "codec": info["streams"][0]["codec_name"],
                }
            err_txt = sanitize_text(resp_bytes.decode("utf-8", errors="replace"))
            if status in (402, 403):
                raise QuotaStop(f"xAI HTTP {status} (credits/entitlement/limit): {err_txt} -- stopping, no fallback provider")
            if status == 401 and not refreshed:
                refreshed = True
                c2 = resolve_oauth(force_refresh=True, api_key_hint=token)
                token = c2["api_key"]
                creds["api_key"] = token
                continue
            if status == 429 and attempt >= 4 and re.search(r"(?i)quota|limit|exhaust|credit|usage", err_txt):
                raise QuotaStop(f"xAI 429 quota-like denial after retries: {err_txt} -- stopping, no fallback provider")
            if status in (408, 429, 500, 502, 503, 504):
                last = RuntimeError(f"transient HTTP {status}: {err_txt[:200]}")
                time.sleep(min(45, 2 ** attempt))
                continue
            raise RuntimeError(f"xAI TTS HTTP {status}: {err_txt[:400]}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
            time.sleep(min(30, 2 ** attempt))
    raise last or RuntimeError("tts failed")


def preflight(ctx: c.RunContext) -> None:
    creds = resolve_oauth()
    ua = hermes_user_agent("Hermes-Agent")
    base = creds["base_url"]
    pdir = ctx.root / "preflight"
    pdir.mkdir(parents=True, exist_ok=True)

    v_status, _, v_body = http_call(
        "GET",
        f"{base}/tts/voices/{c.SCRIPTURE_VOICE}",
        {"Authorization": f"Bearer {creds['api_key']}", "User-Agent": ua, "Accept": "application/json"},
    )
    if v_status == 401:
        creds = resolve_oauth(force_refresh=True, api_key_hint=creds["api_key"])
        v_status, _, v_body = http_call(
            "GET",
            f"{base}/tts/voices/{c.SCRIPTURE_VOICE}",
            {"Authorization": f"Bearer {creds['api_key']}", "User-Agent": ua, "Accept": "application/json"},
        )
    voice_detail: dict[str, Any] = {"http_status": v_status}
    if v_status == 200:
        vd = json.loads(v_body.decode("utf-8"))
        voice_detail["detail"] = {k: vd.get(k) for k in ("voice_id", "id", "name", "language", "locale", "gender", "accent") if k in vd}
    else:
        voice_detail["error"] = sanitize_text(v_body.decode("utf-8", errors="replace"))

    probes = (
        ("narration", "Orthodox Bible Study. Lesson narration voice probe.", c.NARRATOR_VOICE, c.NARRATOR_LANG),
        ("scripture", "We ought to obey God rather than men.", c.SCRIPTURE_VOICE, c.SCRIPTURE_LANG),
    )
    results = {}
    hashes = set()
    for label, text, voice, lang in probes:
        out = pdir / f"{label}.mp3"
        res = tts_request(text, voice, lang, out, creds)
        assert res["duration"] > 0.5 and res["bytes"] > 1000, f"bad preflight audio for {label}"
        hashes.add(res["sha256"])
        results[label] = {"voice": voice, "language": lang, "text": text, **res, "path": str(out)}

    assert len(hashes) == 2, "voices returned identical audio bytes"
    receipt = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": creds["provider"],
        "base_url": base,
        "henry_voice_detail": voice_detail,
        "probes": results,
        "distinct_audio_hashes": True,
        "status": "passed",
    }
    (pdir / "preflight-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


def synth(ctx: c.RunContext, stem: str, workers: int = 3) -> dict[str, Any]:
    man = json.loads((ctx.root / stem / "staging-manifest.json").read_text(encoding="utf-8"))
    snap = ctx.src_snap / f"{stem}.md"
    if c.sha_f(snap) != man["source_sha256"]:
        raise RuntimeError("source snapshot changed after staging; re-run prepare")
    creds = resolve_oauth()
    (ctx.root / "fragment-cache").mkdir(exist_ok=True)
    (ctx.root / "state").mkdir(exist_ok=True)

    jobs = [(i, e) + c.cache_path(ctx.root, e) for i, e in enumerate(man["events"]) if e["kind"] == "speech"]
    seen_raw: set[Path] = set()
    uniq = []
    for j in jobs:
        if j[4] not in seen_raw:
            seen_raw.add(j[4])
            uniq.append(j)

    frag_records: list[dict[str, Any]] = []

    def work(job: tuple[int, dict[str, Any], str, str, Path]) -> dict[str, Any]:
        i, e, v, l, raw = job
        spoken = e.get("synth_text", e["text"])
        cached = False
        if raw.exists() and raw.stat().st_size > 1000:
            info = probe_and_decode(raw)
            d = float(info["format"]["duration"])
            cached = True
        else:
            res = tts_request(spoken, v, l, raw, creds)
            d = res["duration"]
        if d < max(0.25, len(spoken) / 38.0) or d > max(3.0, len(spoken) / 4.5):
            raw.unlink(missing_ok=True)
            raise RuntimeError(f"implausible fragment {i}: {d:.2f}s for {len(spoken)} chars")
        return {
            "event": i, "role": e["role"], "voice": v, "language": l, "chars": len(spoken),
            "duration_s": round(d, 3), "sha256": c.sha_f(raw), "path": str(raw), "reused_cache": cached,
        }

    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(work, j) for j in uniq]
        try:
            for f in concurrent.futures.as_completed(futs):
                frag_records.append(f.result())
        except BaseException:
            for f in futs:
                f.cancel()
            raise

    frag_records.sort(key=lambda r: r["event"])
    receipt = {
        "synthesized_at_utc": datetime.now(timezone.utc).isoformat(),
        "stem": stem,
        "provider": creds["provider"],
        "base_url": creds["base_url"],
        "speech_events": len(jobs),
        "unique_requests": len(uniq),
        "newly_synthesized": sum(1 for r in frag_records if not r["reused_cache"]),
        "reused_cache": sum(1 for r in frag_records if r["reused_cache"]),
        "elapsed_s": round(time.time() - t0, 2),
        "fragments": frag_records,
    }
    (ctx.root / "state" / f"synth-receipt-{stem}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    summary = {k: v for k, v in receipt.items() if k != "fragments"}
    print(json.dumps(summary), flush=True)
    return summary


def retake(ctx: c.RunContext, stem: str, event_indices: list[int], restore_prev: bool = False) -> list[dict[str, Any]]:
    """Safely retake listed speech events (moves existing cache to .mp3.prev first and restores on failure)."""
    man = json.loads((ctx.root / stem / "staging-manifest.json").read_text(encoding="utf-8"))
    results = []
    if restore_prev:
        for idx in event_indices:
            e = man["events"][idx]
            _, _, raw = c.cache_path(ctx.root, e)
            prev = Path(str(raw) + ".prev")
            if not prev.exists():
                raise RuntimeError(f"missing backup {prev}")
            shutil.move(str(prev), str(raw))
            results.append({"stem": stem, "event": idx, "restored": str(raw)})
        print(json.dumps(results, indent=2))
        return results

    creds = resolve_oauth()
    for idx in event_indices:
        e = man["events"][idx]
        if e["kind"] != "speech":
            raise RuntimeError(f"event {idx} is not speech")
        v, l, raw = c.cache_path(ctx.root, e)
        spoken = e.get("synth_text", e["text"])
        prev = Path(str(raw) + ".prev")
        if raw.exists() and not prev.exists():
            shutil.move(str(raw), str(prev))
        elif raw.exists():
            # Preserve the original pre-retake backup if iterating, only staging current over raw after backup
            raw.unlink()
        try:
            res = tts_request(spoken, v, l, raw, creds)
            if res["duration"] < max(0.25, len(spoken) / 38.0) or res["duration"] > max(3.0, len(spoken) / 4.5):
                raise RuntimeError(f"implausible retake duration {res['duration']:.2f}s")
        except BaseException:
            if prev.exists() and not raw.exists():
                shutil.move(str(prev), str(raw))
            raise
        results.append({"stem": stem, "event": idx, "path": str(raw), "backup": str(prev), "duration": res["duration"], "sha256": res["sha256"]})
    print(json.dumps(results, indent=2))
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    c.add_workspace_arg(ap)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preflight")
    sp = sub.add_parser("synth")
    sp.add_argument("--stem")
    sp.add_argument("--all", action="store_true")
    sp.add_argument("--workers", type=int, default=3)
    rp = sub.add_parser("retake")
    rp.add_argument("--stem", required=True)
    rp.add_argument("--events", required=True, help="Comma-separated event indices")
    rp.add_argument("--restore", action="store_true", help="Restore .mp3.prev backups without synthesis")
    args = ap.parse_args()
    ctx = c.load_context(args.workspace)
    if args.cmd == "preflight":
        preflight(ctx)
    elif args.cmd == "synth":
        stems = list(ctx.freeze) if args.all else [args.stem]
        summaries = [synth(ctx, s, args.workers) for s in stems if s]
        (ctx.root / "state" / "synth-receipt.json").write_text(json.dumps({"lessons": summaries}, indent=2) + "\n", encoding="utf-8")
    elif args.cmd == "retake":
        idxs = [int(x.strip()) for x in args.events.split(",") if x.strip()]
        retake(ctx, args.stem, idxs, restore_prev=args.restore)


if __name__ == "__main__":
    main()
