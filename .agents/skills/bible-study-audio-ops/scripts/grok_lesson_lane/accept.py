#!/usr/bin/env python3
"""Acceptance gate (mechanical evidence only; this is not a listening review).

For each lesson with a qa/<stem>.qa.json it evaluates:
  * primary-recognition similarity and exact opening/ending agreement
  * every non-trivial difference, classified from all three recognizers' agreement
  * subtitles: verified, zero flagged paragraphs, audio byte-identical, spot checks passed, cue count sane
  * engineering: clean decode, timeline delta, loudness/peak/clipping, unplanned silences, role pitch separation
Writes accepted/<stem>.accepted.json (accepted) or accepted/<stem>.held.json (held). Exit code 0 always.

usage: accept.py [--workspace DIR] [STEM ...]   (default: every lesson with qa/<stem>.qa.json)
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from num2words import num2words

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grok_lesson_lane import common as c  # noqa: E402

LEX = c.load_lexicon()
NAMES: set[str] = set(LEX["names"])
HOMOPHONES: list[set[str]] = [set(g) for g in LEX["homophones"]]
SOUND_ALIKES: set[tuple[str, str]] = {tuple(pair) for pair in LEX["sound_alikes"]}
NEAR_HOMOPHONES: set[tuple[str, str]] = {tuple(pair) for pair in LEX["near_homophones"]}

DICT: set[str] = set()
for _p in ("/usr/share/dict/words", "/usr/share/dict/web2"):
    if os.path.exists(_p):
        with open(_p, errors="ignore") as _f:
            DICT |= {w.strip().lower() for w in _f}

CONTRACTIONS = {
    "theres": "there is", "thats": "that is", "whats": "what is", "its": "it is", "hes": "he is", "shes": "she is",
    "lets": "let us", "cant": "can not", "wont": "will not", "isnt": "is not", "dont": "do not", "doesnt": "does not",
    "didnt": "did not", "wasnt": "was not", "werent": "were not", "wouldnt": "would not", "couldnt": "could not",
    "shouldnt": "should not", "youre": "you are", "were": "we are", "theyre": "they are", "ive": "i have", "youve": "you have",
    "weve": "we have", "theyve": "they have", "id": "i would", "youd": "you would", "wed": "we would", "ill": "i will",
    "youll": "you will", "well": "we will", "theyll": "they will", "itll": "it will", "thatll": "that will",
    "couldve": "could have", "wouldve": "would have", "shouldve": "should have", "mightve": "might have", "mustve": "must have",
    "hadnt": "had not", "hasnt": "has not", "havent": "have not", "arent": "are not",
}
NUMW = {
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty",
    "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred",
}
DATE_CARDS = {num2words(d).replace("-", " "): num2words(d, to="ordinal").replace("-", " ") for d in range(1, 32)}
MONTHS = {
    "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
    "tout", "baba", "hatour", "kiahk", "tobi", "amshir", "baramhat", "baramouda", "bashans", "paona", "abib", "mesra", "nasie",
}
ROMAN_MAP = {
    "the second": "ii", "the third": "iii", "the fourth": "iv", "the fifth": "v",
    "the sixth": "vi", "the seventh": "vii", "the eighth": "viii",
}
ORDW = {"one": "first", "two": "second", "three": "third"}
BOOKS = {"samuel", "kings", "chronicles", "corinthians", "thessalonians", "timothy", "peter", "john", "maccabees", "esdras", "kingdoms"}
NUMD = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
}


def is_word(w: str) -> bool:
    return w in DICT or w.rstrip("s") in DICT or w.rstrip("ed") in DICT


def _toks(s: str) -> list[str]:
    return c.norm_tokens(s)


def adjudicated(ctx: c.RunContext | None, stem: str, e: dict[str, Any], master_sha: str = "") -> str | None:
    """Recorded adjudication for exact ref/heard/ctx (and optional master_sha256 binding)."""
    if ctx is None or not stem:
        return None
    adj_path = ctx.root / "adjudications.json"
    if not adj_path.exists():
        return None
    for a in json.loads(adj_path.read_text(encoding="utf-8")).get(stem, []):
        if a.get("master_sha256") and master_sha and a["master_sha256"] != master_sha:
            continue
        if a["ref"] == e["ref"] and a["heard"] == e["hyp_primary"] and a["ctx"] == e["context_ref"]:
            return "adjudicated:" + a["disposition"]
    return None


def recovered_text_near(ctx: c.RunContext | None, stem: str, t0: float, t1: float, slack: float = 15.0) -> str:
    if ctx is None or not stem:
        return ""
    p = ctx.root / "asr" / f"{stem}.recovered.json"
    if not p.exists():
        return ""
    recs = json.loads(p.read_text(encoding="utf-8")).get("recoveries", [])
    parts = []
    for r in recs:
        a, b = r["window"]
        if a <= t1 + slack and b >= t0 - slack:
            parts.append(" ".join(w["word"] if isinstance(w, dict) else str(w) for w in r["recovered_words"]))
    return " ".join(parts)


def _coverage(ref: list[str], text: str) -> float:
    hyp = _toks(text)
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks()) / max(1, len(ref))


def synth_pairs(ctx: c.RunContext | None, stem: str) -> set[tuple[str, str]]:
    if ctx is None or not stem:
        return set()
    p = ctx.paths(stem)["manifest"]
    if not p.exists():
        return set()
    pairs = set()
    for x in json.loads(p.read_text(encoding="utf-8")).get("synth_edits_applied", []):
        for o in x["occurrences"]:
            pairs.add((" ".join(_toks(o["written"])), " ".join(_toks(re.sub(x["find"], x["replace"], o["written"])))))
    return pairs


def _ed_candidates(ref: str) -> set[str]:
    if not ref.endswith("d") or len(ref) < 3:
        return set()
    cands = {ref[:-1], ref[:-2]}
    # Doubled final consonant before -ed: planned -> plan, stopped -> stop
    if ref.endswith("ed") and len(ref) >= 5 and ref[-3] == ref[-4]:
        cands.add(ref[:-3])
    return cands


def classify(e: dict[str, Any], stem: str = "", ctx: c.RunContext | None = None, master_sha: str = "") -> str:
    ref, hyp = e["ref"], e["hyp_primary"]
    adj = adjudicated(ctx, stem, e, master_sha=master_sha)
    if adj:
        return adj
    if (ref, hyp) in SOUND_ALIKES:
        return "sound_alike"
    if (ref, hyp) in NEAR_HOMOPHONES:
        return "near_homophone"
    if e["op"] == "delete" and ref == "and":
        _c = e["context_ref"].split()
        if any(_c[i] == "and" and 0 < i < len(_c) - 1 and len(_c[i - 1]) == 1 and len(_c[i + 1]) == 1 for i in range(len(_c))):
            return "ampersand_abbrev"
    if stem and (ref, hyp) in synth_pairs(ctx, stem):
        return "synth_edit_applied"
    if e.get("ref_in_small") or e.get("ref_in_medium"):
        return "resolved"
    rt, ht = ref.split(), hyp.split()
    ctx_toks = e["context_ref"].split()
    if e["op"] == "delete" and rt == ["and"] and any(ctx_toks[i] == "and" and i > 0 and ctx_toks[i - 1] in ("hundred", "thousand") for i in range(len(ctx_toks))):
        return "number_formatting"
    if ref.replace(" ", "") == hyp.replace(" ", ""):
        return "word_boundary"
    if e["op"] == "delete" and rt == ["to"] and ctx_toks and any(t in NUMW for t in ctx_toks):
        return "range_formatting"
    if len(rt) == 1 and len(ht) == 1 and any({ref, hyp} <= h for h in HOMOPHONES):
        return "homophone"
    if len(rt) == 1 and CONTRACTIONS.get(ref) == hyp:
        return "contraction"
    if len(rt) == 1 and len(ht) == 1 and ref in ctx_toks and ctx_toks.index(ref) + 1 < len(ctx_toks):
        nxt = ctx_toks[ctx_toks.index(ref) + 1]
        singular = {ref[:-1] if ref.endswith("s") else None, ref[:-2] if ref.endswith("es") else None, ref[:-3] + "y" if ref.endswith("ies") else None}
        hyp_s = "saint" if ref == "saints" and hyp == "st" else hyp
        if hyp_s in singular and (nxt[:1] in ("s", "z", "j", "x") or nxt[:2] in ("sh", "ch", "ps")):
            sm_n, md_n = " ".join(_toks(e["small_en"])), " ".join(_toks(e["medium_multilingual"]))
            if f"{hyp_s} {nxt}" in sm_n and f"{hyp_s} {nxt}" in md_n:
                return "plural_s_merge"
    if e["op"] == "replace" and len(rt) == 1 and len(ht) == 1 and {ref, hyp} == {"in", "and"} and hyp in _toks(e["small_en"]) and hyp in _toks(e["medium_multilingual"]):
        return "weak_form_swap"
    if (
        e["op"] == "replace"
        and len(rt) == 1
        and len(ht) == 1
        and ref.endswith("d")
        and hyp in _ed_candidates(ref)
        and ref in ctx_toks
        and ctx_toks.index(ref) + 1 < len(ctx_toks)
        and ctx_toks[ctx_toks.index(ref) + 1][:1] not in "aeiou"
        and hyp in _toks(e["small_en"])
        and hyp in _toks(e["medium_multilingual"])
    ):
        return "ed_reduction"
    if " ".join(rt) in ROMAN_MAP and len(ht) in (2, 3) and ht[0] == ROMAN_MAP[" ".join(rt)]:
        _i = next((i for i in range(len(ctx_toks) - len(rt) + 1) if ctx_toks[i : i + len(rt)] == rt), None)
        _nxt = ctx_toks[_i + len(rt)] if _i is not None and _i + len(rt) < len(ctx_toks) else None
        if _nxt and f"{ht[0]} {_nxt}" in " ".join(_toks(e["small_en"])) and f"{ht[0]} {_nxt}" in " ".join(_toks(e["medium_multilingual"])):
            return "roman_numeral"
    if len(rt) == 1 and ORDW.get(ref) == hyp and any(ctx_toks[i + 1] in BOOKS for i, w in enumerate(ctx_toks[:-1]) if w == ref):
        return "ordinal_book"
    if DATE_CARDS.get(ref) == hyp and any(m in ctx_toks for m in MONTHS):
        return "ordinal_date"
    if e["op"] == "insert" and not rt and len(ht) == 1:
        raw = lambda t: set(re.findall(r"[a-z]+|\d+", t.lower()))  # noqa: E731
        covers = lambda t: sum(1 for w in set(ctx_toks) if w in set(_toks(t))) >= 3  # noqa: E731
        if raw(e["small_en"]) and raw(e["medium_multilingual"]) and covers(e["small_en"]) and covers(e["medium_multilingual"]):
            if not ({ht[0], NUMD.get(ht[0], ht[0])} & (raw(e["small_en"]) | raw(e["medium_multilingual"]))):
                return "phantom_insert"
    if e["op"] == "insert" and not rt and 1 <= len(ht) <= 3 and len(ctx_toks) >= 4:
        ctx_s = " ".join(ctx_toks)
        if ctx_s in " ".join(_toks(e["small_en"])) and ctx_s in " ".join(_toks(e["medium_multilingual"])):
            return "phantom_insert"
    if " ".join(rt) in ROMAN_MAP and ROMAN_MAP[" ".join(rt)] == hyp:
        return "roman_numeral"
    if ref == "sts" and hyp == "saints":
        return "abbreviation_expanded"
    if len(rt) == 1 and len(ht) == 1 and len(ref) == len(hyp) >= 3 and ref[:-1] == hyp[:-1] and {ref[-1], hyp[-1]} == {"t", "d"} and ref in ctx_toks:
        nxt = ctx_toks[ctx_toks.index(ref) + 1] if ctx_toks.index(ref) + 1 < len(ctx_toks) else ""
        if nxt[:1] in "aeiou":
            return "flap_variant"
    if e["op"] == "insert" and not rt and len(ht) == 1 and len(ht[0]) <= 4:
        sm_t, md_t = _toks(e["small_en"]), _toks(e["medium_multilingual"])
        whole = [w for w in ctx_toks if len(w) > len(ht[0]) + 1 and w.endswith(ht[0]) and (w in sm_t or w in md_t)]
        if whole:
            return "word_boundary"
    if e["op"] == "insert" and not rt and len(ht) == 1 and ht[0] in ctx_toks:
        return "recognizer_repeat" if (_coverage(ctx_toks, e["small_en"]) >= 0.85 or _coverage(ctx_toks, e["medium_multilingual"]) >= 0.85) else "REVIEW"
    if len(rt) >= 3 and e["op"] in ("delete", "replace") and stem:
        rec = recovered_text_near(ctx, stem, e["time_s"][0], e["time_s"][1])
        if rec and _coverage(rt, rec) >= 0.85:
            return "resolved_recovery"
    if len(rt) >= 8 and e["op"] in ("delete", "replace"):
        cov = max(_coverage(rt, e["small_en"]), _coverage(rt, e["medium_multilingual"]))
        if cov >= 0.9:
            return "resolved_fuzzy"

    def _is_name(t: str) -> bool:
        return t in NAMES or (t.endswith("s") and t[:-1] in NAMES)

    if any(_is_name(t) for t in rt + ht) or (
        any(_is_name(w) for w in ctx_toks) and e["op"] == "replace" and difflib.SequenceMatcher(None, ref, hyp).ratio() >= 0.6
    ):
        return "name_variant"
    small_h, med_h = " ".join(_toks(e["small_en"])), " ".join(_toks(e["medium_multilingual"]))
    agree = bool(hyp) and hyp in small_h and hyp in med_h
    if agree and e["op"] == "replace" and len(rt) == 1 and len(ht) <= 2 and not is_word(ref) and difflib.SequenceMatcher(None, ref, hyp.replace(" ", "")).ratio() >= 0.8:
        return "source_typo"
    return "REVIEW"


def timeline_events(ctx: c.RunContext, stem: str):
    man = json.loads(ctx.paths(stem)["manifest"].read_text(encoding="utf-8"))
    t = 0.0
    for e in man["events"]:
        if e["kind"] == "silence":
            t += e["seconds"]
            continue
        d = float(c.probe(c.cache_path(ctx.root, e)[2])["duration"])
        yield e, t, t + d
        t += d


def tail_verify(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    cache = ctx.root / "qa" / f"{stem}.tail.json"
    fin = ctx.paths(stem)["final"]
    sha = c.sha_f(fin)
    if cache.exists():
        cached = json.loads(cache.read_text(encoding="utf-8"))
        if cached.get("audio_sha256") == sha and cached.get("method") == "per-event-isolated":
            return cached
    from faster_whisper import WhisperModel

    evs = list(timeline_events(ctx, stem))
    picked, n = [], 0
    for e, a, b in reversed(evs):
        picked.insert(0, (e, a, b))
        n += len(_toks(e["text"]))
        if n >= 12:
            break
    ref = [w for e, _a, _b in picked for w in _toks(e["text"])][-12:]
    dur = float(c.probe(fin)["duration"])
    out: dict[str, Any] = {
        "audio_sha256": sha,
        "method": "per-event-isolated",
        "events": [{"text": e["text"][:80], "window_s": [round(max(0.0, a - 0.25), 2), round(min(dur, b + 0.25), 2)]} for e, a, b in picked],
        "ref_tail": ref,
        "models": {},
    }
    clips = []
    for i, (_e, a, b) in enumerate(picked):
        clip = ctx.root / "qa" / f".{stem}.tail{i}.wav"
        ca, cb = max(0.0, a - 0.25), min(dur, b + 0.25)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{ca:.3f}", "-t", f"{max(0.05, cb - ca):.3f}", "-i", str(fin), "-ar", "16000", "-ac", "1", str(clip)],
            check=True,
        )
        clips.append(clip)
    for name in ("small.en", "medium.en"):
        m = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=2)
        parts = []
        for clip in clips:
            segs, _ = m.transcribe(
                str(clip),
                language="en",
                beam_size=5,
                condition_on_previous_text=False,
                no_speech_threshold=None,
                log_prob_threshold=None,
                compression_ratio_threshold=None,
            )
            parts.append(" ".join(x.text.strip() for x in segs))
        txt = " ".join(parts)
        out["models"][name] = {"text": txt, "coverage": round(_coverage(ref, txt), 3)}
    for clip in clips:
        clip.unlink(missing_ok=True)
    out["verified"] = all(v["coverage"] >= 0.7 for v in out["models"].values())
    cache.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def explain_estimates(ctx: c.RunContext, stem: str, rep: dict[str, Any]) -> dict[str, Any] | None:
    est = [x for w in rep["timing_quality"]["windows"] for x in w["sentences"] if x["start_status"] != "early_word_anchor"]
    if not est:
        return None
    vtt_text = (ctx.root / "vtt" / f"{stem}.vtt").read_text(encoding="utf-8")
    starts = {int(n): int(h) * 3600 + int(m) * 60 + float(sec) for n, h, m, sec in re.findall(r"(?m)^(\d+)\n(\d\d):(\d\d):(\d\d\.\d+) --> ", vtt_text)}
    rp = ctx.root / "asr" / f"{stem}.recovered.json"
    recs = json.loads(rp.read_text(encoding="utf-8"))["recoveries"] if rp.exists() else []
    items, ok_all = [], True
    for x in est:
        joined = "".join(re.findall(r"[a-z]+", x["preview"].lower()))
        t = starts.get(x["sentence_index"])
        ok = False
        if t is not None and x["written_tokens"] <= 3 and joined:
            for r in recs:
                a, b = r["window"]
                got = "".join(re.findall(r"[a-z]+", " ".join(w["word"] if isinstance(w, dict) else str(w) for w in r["recovered_words"]).lower()))
                if a - 1.0 <= t <= b + 1.0 and joined in got:
                    ok = True
                    break
        evidence = "isolated_recovery" if ok else None
        if not ok and t is not None and x["written_tokens"] <= 3 and joined:
            pw = json.loads((ctx.root / "asr" / f"{stem}.words.json").read_text(encoding="utf-8"))["words"]
            toks = [(re.sub(r"[^a-z]", "", w["word"].lower()), float(w["start"])) for w in pw]
            want = re.findall(r"[a-z]+", x["preview"].lower())
            for i in range(len(toks) - len(want) + 1):
                if [toks[i + k][0] for k in range(len(want))] == want and abs(toks[i][1] - t) <= 3.0:
                    ok, evidence = True, f"primary_words_confirm@{toks[i][1]:.2f}s"
                    break
        if not ok and t is not None and x["written_tokens"] <= 3 and joined:
            for e2 in json.loads((ctx.root / stem / "exceptions.json").read_text(encoding="utf-8")):
                if (
                    "".join(re.findall(r"[a-z]+", e2["ref"].lower())) == joined
                    and e2["ref_in_small"]
                    and e2["ref_in_medium"]
                    and e2["time_s"][0] - 1.5 <= t <= e2["time_s"][1] + 1.5
                ):
                    ok, evidence = True, f"both_second_opinions@{e2['time_s'][0]:.2f}-{e2['time_s'][1]:.2f}s"
                    break
        items.append(
            {
                "sentence_index": x["sentence_index"],
                "preview": x["preview"],
                "cue_start": t,
                "explained": ok,
                "evidence": evidence,
                "explained_by_isolated_recovery": evidence == "isolated_recovery",
            }
        )
        ok_all = ok_all and ok
    return {"all_explained": ok_all, "items": items}


def evaluate(ctx: c.RunContext, stem: str) -> dict[str, Any]:
    p = ctx.paths(stem)
    q = json.loads((ctx.root / "qa" / f"{stem}.qa.json").read_text(encoding="utf-8"))
    meta = json.loads(p["meta"].read_text(encoding="utf-8"))
    man = json.loads(p["manifest"].read_text(encoding="utf-8"))
    ex = json.loads((ctx.root / stem / "exceptions.json").read_text(encoding="utf-8"))
    rep = json.loads((ctx.root / "vtt" / f"{stem}.report.json").read_text(encoding="utf-8"))
    stt_full = json.loads((ctx.root / stem / "stt-report.json").read_text(encoding="utf-8"))
    sha = c.sha_f(p["final"])
    cls = [(e["n"], classify(e, stem, ctx=ctx, master_sha=sha), e) for e in ex]
    review = [(n, e) for n, cl, e in cls if cl == "REVIEW"]
    names = [(n, e) for n, cl, e in cls if cl == "name_variant"]
    disclosed = [
        {"class": cl, "ref": e["ref"], "heard": e["hyp_primary"], "ctx": e["context_ref"], "time_s": e["time_s"]}
        for _n, cl, e in cls
        if cl in ("weak_form_swap", "ed_reduction", "source_typo", "plural_s_merge", "near_homophone") or cl.startswith("adjudicated:")
    ]
    bad_tokens = sum(len(e["ref"].split()) or 1 for _n, e in review)
    eff_sim = 1.0 - bad_tokens / max(1, q["stt"]["ref_words"])
    est_note = explain_estimates(ctx, stem, rep) if q["vtt"]["estimated"] else None
    frozen_sha = ctx.freeze[stem]["sha256"]
    chk = {
        "master_hash_matches_meta": sha == meta["sha256"],
        "qa_bound_to_master": q["stt"] is not None and json.loads((ctx.root / "asr" / f"{stem}.words.json").read_text(encoding="utf-8"))["audio_sha256"] == sha,
        "source_unchanged": c.sha_f(p["snap"]) == frozen_sha == meta["source_sha256"],
        "transcript_matches_manifest": meta["transcript_sha256"] == man["transcript_sha256"],
        "primary_similarity_ge_0.90": q["stt"]["similarity"] >= 0.90,
        "effective_similarity_ge_0.985": eff_sim >= 0.985,
        "all_differences_adjudicated": not review,
        "vtt_verified": q["vtt"]["status"] == "verified" and rep["status"] == "verified",
        "vtt_zero_flagged": q["vtt"]["flagged"] == 0,
        "vtt_audio_unchanged": q["vtt"]["audio_unchanged"] is True and rep["audio_sha256"] == sha,
        "vtt_spot_checks_passed": all(s["passed"] for s in (q["vtt"].get("spot_checks") or [])) and bool(q["vtt"].get("spot_checks")),
        "vtt_cues_plausible": (q["vtt"]["cues"] or 0) >= 5,
        "vtt_no_estimated_starts": q["vtt"]["estimated"] == 0 or bool(est_note and est_note["all_explained"]),
        "decode_clean": q["eng"]["decode_clean"],
        "timeline_delta_le_0.15s": abs(q["eng"]["timeline_delta_s"]) <= 0.15,
        "loudness_in_range": -17.5 <= q["eng"]["integrated_lufs"] <= -15.5,
        "peak_le_-1.0": q["eng"]["peak_dbfs"] <= -1.0,
        "no_clipping": q["eng"]["clipped_samples"] == 0,
        "no_unplanned_long_silence": len([s for s in q["eng"]["silences_ge_1.9s"]]) <= len(q["eng"]["planned_long_silences"]),
        "role_pitch_separation": True,
    }
    f0 = q["eng"]["role_f0_median_hz"]
    if man["role_segments"]["scripture"] and f0.get("narration") and f0.get("scripture"):
        chk["role_pitch_separation"] = f0["narration"] - f0["scripture"] >= 40
    ref_end = stt_full.get("ending_ref", "").split()[-12:]
    hyp_end = set(stt_full.get("ending_hyp", "").split())
    chk["ending_present"] = (sum(1 for w in ref_end if w in hyp_end) / max(1, len(ref_end))) >= 0.7
    tail_note = None
    if not chk["ending_present"]:
        tv = tail_verify(ctx, stem)
        chk["ending_present"] = bool(tv["verified"])
        tail_note = {
            "primary_pass_missed_ending": True,
            "isolated_tail_recognition": {k: v["text"] for k, v in tv["models"].items()},
            "coverage": {k: v["coverage"] for k, v in tv["models"].items()},
        }
    ref_open = stt_full.get("opening_ref", "").split()[:10]
    hyp_open = set(stt_full.get("opening_hyp", "").split())
    chk["opening_present"] = (sum(1 for w in ref_open if w in hyp_open) / max(1, len(ref_open))) >= 0.7
    ok = all(chk.values())
    out = {
        "stem": stem,
        "accepted": ok,
        "checks": chk,
        "failed_checks": [k for k, v in chk.items() if not v],
        "difference_classes": {cl: sum(1 for _n, cc, _e in cls if cc == cl) for cl in sorted({cc for _n, cc, _e in cls} | {"REVIEW"})},
        "name_items": [{"n": n, "ref": e["ref"], "heard": e["hyp_primary"], "time_s": e["time_s"]} for n, e in names],
        "review_items": [
            {
                "n": n,
                "ref": e["ref"],
                "heard": e["hyp_primary"],
                "ctx": e["context_ref"],
                "small": e["small_en"][:120],
                "medium": e["medium_multilingual"][:120],
                "time_s": e["time_s"],
            }
            for n, e in review
        ],
        "tail_recognition_fallback": tail_note,
        "disclosed_differences": disclosed,
        "estimated_starts_note": est_note,
        "master_sha256": sha,
        "duration": meta["duration"],
        "similarity": q["stt"]["similarity"],
        "effective_similarity": round(eff_sim, 4),
        "vtt_cues": q["vtt"]["cues"],
        "lufs": q["eng"]["integrated_lufs"],
        "peak_dbfs": q["eng"]["peak_dbfs"],
    }
    (ctx.root / "accepted").mkdir(exist_ok=True)
    marker = ctx.root / "accepted" / f"{stem}.accepted.json"
    if ok:
        marker.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        (ctx.root / "accepted" / f"{stem}.held.json").unlink(missing_ok=True)
    else:
        marker.unlink(missing_ok=True)
        (ctx.root / "accepted" / f"{stem}.held.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Mechanical acceptance gate for QA-verified lesson stems")
    c.add_workspace_arg(ap)
    ap.add_argument("stems", nargs="*", help="Stems to evaluate (default: all qa/*.qa.json)")
    a = ap.parse_args(argv)
    ctx = c.load_context(a.workspace)
    stems = a.stems or sorted(p.name[: -len(".qa.json")] for p in (ctx.root / "qa").glob("*.qa.json"))
    if not stems:
        raise SystemExit(f"No QA reports found under {ctx.root / 'qa'}")
    for s in stems:
        r = evaluate(ctx, s)
        status = "ACCEPT" if r["accepted"] else "HOLD  "
        tail = "" if r["accepted"] else " FAILED=" + ",".join(r["failed_checks"])
        print(f"{status} {s[:46]:46} {r['duration']:>6} sim={r['similarity']} cues={r['vtt_cues']} diffs={r['difference_classes']}{tail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
