# Audio-only review (lean route)

Selected by `review_scope: "audio_only"` in the routing input and `init --review-scope audio_only` in `scripts/review_narration_workflow.py`. This is the **default for audio-only requests**: review, repair or VTT for narration whose study text is already approved. When the user explicitly asks for a content check as well, use `content_plus_audio`. That keeps the complete source/script review lane in `review-before-vtt.md` unchanged. If `review_scope` is absent, the run uses the legacy route and legacy run schema.

## Precedence

For an `audio_only` route, this file and the core gates take precedence over the content-design instructions in the legacy baseline (casting, auditions, performance annotation, semantic re-routing, drafting). Those instructions are still conserved, and they still govern `content_plus_audio` and legacy routes. The audio-only route never weakens these:

- authorization (repair, regenerate, remix, publish, fallback, parallel);
- mix and bed policy, provider/credential gates and B5 cache identity;
- immutable-MP3 rules for VTT-only work;
- the requirement that `make_narration_vtt.py` be the only timing authority;
- canonical closure and the MP3 + VTT publication pair.

The planner rejects generation, casting, audition, remix and publication under `audio_only`. Use `content_plus_audio` for those.

## Frozen baseline

- Treat the approved source, the original consumed staging script, the production manifest/status, and the accepted cast, edition, pace and mix as a **frozen** baseline.
- Do not run a whole-study LLM content review. Make no model call for the text gate.
- An existing multi-voice cast is not re-auditioned or recast. Role coverage is verified against the frozen manifest roles.
- Load a provider branch (e.g. `openrouter`, `xai`) only after a repair is demonstrated to be necessary and authorized. Load it once, for the actual provider of the affected segments. VTT-only work never loads TTS or calls it.

## Gate 1 — deterministic coverage preflight (text gate)

Run this before any expensive ASR:

```sh
python3 scripts/review_narration_workflow.py preflight --run-dir RUN --session N --manifest PROD.json --generation-status STATUS.json
python3 scripts/review_narration_workflow.py text --run-dir RUN --session N --receipt RUN/reviews/session-N/coverage-preflight-session-N-<fp>.json
```

The standalone form is `scripts/coverage_preflight.py --source --script --manifest --generation-status --session --output-dir`.

It compares the shared written view with the manifest's ordered role segments. The written view is the builder's `extract_written_units` plus the validated `written_unit_exclusions`. Both sides use the same token parser and the installed spoken-reference verbalization. The tool also checks the original staging script paragraphs against the segments, and the generation-status `text_hash` against each segment.

It reports **all** discrepancies at once, with a source unit index, segment order/role and context:

- missing prose;
- extra or duplicate speech;
- substitutions, flagged `numeric` when a digit is involved. For example, `24` vs `42` is never normalized away.

Every whole unspoken heading appears together under `excluded_heading_proposals`, with `accepted: false` and a ready entry for the exclusion contract. Nothing is excluded automatically, and prose is never dropped.

The `coverage_preflight` receipt passes only when there are zero discrepancies and zero proposals. It records `complete_source_review: false`, `semantic_review: not_performed` and `model_calls: 0`. **Never describe it as a theological or source review.** The coordinator accepts it only for `audio_only` runs, only when it is bound to the frozen source and script, and the later `build` must use the same manifest/status hashes.

To resolve the findings:

1. Decide all proposals in one decision. A reviewed exclusion goes into a new reviewed manifest copy, never the original. Then rerun the preflight.
2. Each discrepancy is an evidence item. Escalate it with exact quotes. If it is a content question, ask George or switch that session to `content_plus_audio`.

## Gate 2 — audio verification (unchanged gates, less waste)

- Run **one primary full** decode and ASR of the final MP3 (normally `medium.en`), and reuse it for the VTT build through the recognition-keyed cache.
- Keep these checks:
  - full decode and canonical readback;
  - every manifest role;
  - repaired joins and preserved PCM ranges (by hash);
  - beginning, theological-midpoint and end spots.
- A second model runs on **exception clips only**: omissions, numeric or reference disputes, and repaired spans. It is not a default full-file dual pass over the original and the candidate.
- Focused retries keep the existing cap: at most 3, each window ≤ 35 s, bounded by measured anchor words. Do not relax any threshold.
- ASR disagreement is evidence, not a fault. Subjective quality (tone, pacing, naturalness, pronunciation beauty) **cannot be inferred from ASR**.

MUST-LOAD `references/review-alignment.md` in full before review. Its requirements remain binding.

## Gate 3 — listening evidence (honest)

- List the important moments: every repaired span, every numeric or reference dispute, and the beginning/midpoint/end joins.
- Mark perceptual quality `not_assessed` unless George actually listened, or a model with real audio-listening capability produced hash-bound evidence. Never write "listened" or "sounds natural" from ASR.

## Before/after clips for every repair or ambiguity

```sh
python3 scripts/review_clips.py --spec SPEC.json [--out-root ~/.hermes/audio_cache/review-clips]
```

The spec is `{original:{path,sha256?}, corrected:{path,sha256?}, clips:[{id, original:{start,end}, corrected:{start,end}, claim, listen_for, expected?, ambiguous?, alternatives?, question?, demonstrated_fault?}]}`.

What the tool does:

- Freezes and verifies both parent SHAs, before and after extraction.
- Extracts each clip from the ORIGINAL and CORRECTED final masters with a decode-side accurate seek. Output is PCM WAV, with no normalization, tempo change or provider call.
- Validates every range against the measured duration, so nothing is silently clipped (60 s cap per clip).
- Fully decodes each clip and checks its measured duration.
- Writes to a stable, no-space key directory and records a receipt with the clip, parent SHAs and `perceptual_assessment: not_assessed`. The default directory is the durable audio cache, not prunable scratch. Masters are only read.

Rules for the clips:

- In the final report, attach a `MEDIA:` old/new pair for every unique repair. Each clip should carry natural context at the approved tempo.
- Label the old clip `wrong` only when hash-bound fault evidence is supplied in `demonstrated_fault`. Otherwise label it `original`.
- For every unresolved ambiguity, extract and attach its listening clip in the same handoff, give the expected word and alternatives, and ask George to decide. **Hold that repair** (`repair_hold: true`) until he answers; do not defer clip preparation with an offer to provide it later. Use top-level `mode:"ambiguity_only"` with a single hash-bound master and its measured ranges, omitting corrected master/ranges and demonstrated-fault claims; every clip needs `ambiguous:true`, at least two alternatives, and a question. If another passage has already been repaired, the unchanged ambiguous passage may be extracted from the current accepted master, but label that parent/version explicitly and use its current timing, not pre-insertion timestamps. Never synthesize a corrected take merely to present an ambiguity.
- If ffmpeg or playback is unavailable, say so. Do not fake a perceptual assessment.

MUST-LOAD `references/review-recovery.md` in full before review. Its requirements remain binding.

## Limits

This is not a generic production runner. Preflight compares texts, not audio; spoken misreads such as `42` require ASR/listening evidence.

Keep the 35 s retry window and all tighter limits in the required recovery guidance.
