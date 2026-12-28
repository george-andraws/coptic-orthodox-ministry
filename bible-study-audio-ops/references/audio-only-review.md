# Audio-only review (lean, self-contained route)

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

### ASR cache identity

The cache key is the exact audio SHA-256 plus the recognition identity:

- model and local snapshot revision;
- decode settings and compute type;
- faster-whisper and ctranslate2 versions;
- the recognizer source hash.

Editing the adapter, heading or retry logic does not invalidate recognition. Changing the model, settings or library does. The report's `derived_alignment` binds all helper hashes, the source/manifest/status hashes and the words SHA, so derived alignment is always recomputed fresh.

Malformed, tampered or rebound cache entries fail closed. They do not trigger a silent re-run. Old adapter-keyed entries stay untouched: do not migrate them and do not fabricate new ones.

## Repetition reports override previously passing aggregate ASR

When George reports a repeated sentence in accepted audio, inspect accurate bounded final-master crops around his timestamp before trusting the old acceptance. Whisper can collapse a repeated clause into one correctly transcribed sentence in both full-fragment and whole-file passes; an abnormally long word timestamp may reveal the hidden span. Compare overlapping context crops and count the exact sentence/anchor occurrences, preserving both the old crop fault and new crop acceptance. After one authorized exact-payload fragment repair, preserve unaffected fragment hashes, rebuild the original PCM/mix, obtain fresh final-hash-bound whole-ASR and exception-crop evidence, and perform controlled canonical closure with a rollback snapshot. Do not rerun an original installer whose old-artifact/source assertions were invalidated by its first installation. Compare serialized cast metadata after JSON normalization when the in-memory cast uses tuples.

## Optional acoustic tie-breaker for a bounded lexical dispute

Use this only when focused ASR leaves a consequential ordinary-word substitution unresolved; do not add a third full-file recognition pass.

1. Authenticate the intended wording against both the frozen spoken plan and the submitted request. Map the finding to its exact take and current master hash.
2. Crop the current master with complete neighboring words on both sides, using measured word edges plus a small safety margin. Decode mono 16 kHz PCM for a local character-CTC model such as `facebook/wav2vec2-base-960h`; record model revision and clip/parent hashes.
3. Build two candidate transcripts with **identical surrounding words**, changing only the disputed span. Convert both through the model's tokenizer, verify no unknown tokens, and compute summed CTC negative log-likelihood over the same frame logits with `torch.nn.functional.ctc_loss`. Reject impossible or non-finite alignments; do not use `zero_infinity=True` to turn an impossible candidate into an apparently perfect score.
4. Retain the greedy CTC transcript, both complete candidate strings, both losses and their difference. Decode argmax frame IDs with normal CTC grouping (`proc.decode(ids, group_tokens=True)` for Wav2Vec2); `group_tokens=False` exposes repeated frame labels, not a literal transcript or evidence of stuttering. Keep frame-label diagnostics separate. Lower loss indicates a better fit for these candidates on this crop, not a calibrated probability or universal repair threshold. Do not resolve a proper-name pronunciation from a small loss advantage between canonical spelling and a phonetic respelling: spelling and token length can affect the comparison. If bounded evidence remains inconclusive, present the exact contextual clip and, when available, a separately labeled same-voice occurrence as a comparison rather than declaring a defect. A character-CTC decoder avoids an external language-model rescoring step, but the acoustic model still has learned biases. Use the result as corroborating acoustic evidence, not human listening or pronunciation approval.
5. If the evidence establishes a fault and existing authority permits correction, deduplicate findings by immutable request ID and retake only those requests through the authorized provider/Batch route. Archive the rejected take and receipts; preserve unrelated take hashes. A submitted correction is not a verified repair: reassemble, rerun current-master gates, then generate VTT and install only after acceptance.

Bind spelling-only adjudications to exact ref/heard/context **and the current master hash**. Never carry an old occurrence disposition into a fresh take merely because its words or timing look similar; stop and re-evaluate whenever the master changes. Retain unresolved cases as exact contextual listening questions rather than widening a homophone or weak-form allowlist to make acceptance pass.

## Map lexical differences to real word times

Apply this before generating focused recognition crops or listening packets from a transcript diff:

1. Normalize the complete transcript and reference with the same context-aware lexical rules. Preserve an explicit alignment from normalized transcript tokens back to the original timestamped word records. Do not assume normalizing each word independently produces the same tokens as normalizing the joined transcript: contractions and multi-word reference rules can change token membership across word boundaries.
2. For an insertion or replacement, derive the audio interval from the actual observed-token span and its mapped word records. For a deletion, use the preceding and following aligned observed words as anchors; the missing reference tokens have no timestamps of their own. If either mapping is ambiguous, stop automatic cropping and inspect the local alignment rather than fabricating a time.
3. Never estimate an exception's time from its fractional token position through the recording; speech rate and pauses are nonuniform. Never locate a common word or repeated phrase with an unconstrained first-match search; it can select an unrelated occurrence while producing a plausible transcript. Use the diff's occurrence coordinates and monotonic neighboring anchors.
4. Validate the crop's neighboring words against the intended source occurrence before interpreting focused ASR. A successful transcription of the wrong interval cannot clear or confirm the finding. Keep parent hash, mapped word indices, frame extent and crop hash with the evidence.
5. Qualify mapping changes with fixtures for contractions, citation ranges, repeated headings, short repeated words, beginning/end deletions and a long phrase collapsed by primary ASR. Recompute derived differences and clip ranges after a mapping fix while reusing unchanged hash-bound recognition. Do not treat findings from superseded coordinates as resolved evidence.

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

## Worker and status discipline

- Give workers exceptions only: exact quotes, hashes, timings and the needed decision. Do not send full-context bundles.
- Make one code fix per diagnosed root cause, with a test.
- Keep the bounded retry (35 s window, cap 3).
- Report with a compact status packet at checkpoints: session, state, failing gate and receipt path. A completion notice triggers receipt readback, not another full notification or full-suite rerun.

## Runtime preparation and minimal insertion repair

1. Apply baseline-operation-gates.md → "Exact runtime preparation" before expensive ASR or combined provider review; verify each actual interpreter without exposing credentials.
2. If the user authorizes minimal repairs, initialize with `--review-scope audio_only --allow-repair` before preflight. This permits changed-audio receipts without granting whole-session regeneration. A VTT-only run must omit repair authorization.
3. Apply baseline-operation-gates.md → "Preserve stage exits and independent completions"; keep each stage’s exit/receipt, inspect eligible caches and never duplicate healthy recognition after another stage fails.
4. For demonstrated omissions after bounded retakes, apply workflow-repair-stt.md → "Minimal clause-insertion repair"; preserve accepted PCM and verify the insertion/join.
5. Diagnose failing repair-install fixtures through workflow-repair-stt.md → "Diagnose repair-install fixtures"; live success never excuses a red test.

## Completion cleanup after fragment-producing repair

After verified canonical repair installation and resolution of required listening decisions, MUST-LOAD `references/workflow-storage.md` and apply the core standing automatic completion-cleanup policy to this finished repair run. Delete only hash-confirmed incorrect takes and byte-identical surplus copies; losslessly archive unique WAV repair authority with complete-file restoration verification and move remaining run-owned fragments to the established cold archive. Keep canonical audio/VTT/source, acceptance evidence and outstanding listening clips protected. A repair hold prevents cleanup of its dependencies. VTT-only and read-only review do not authorize a retrospective fragment sweep. Report cleanup completion separately from audio acceptance, or record the exact `cleanup_pending` blocker without deleting unverified originals.

## Per-take second-model triage, exact-offset caption words and input hazards

1. When the primary full-master pass drops a block or flags a difference, recognize the isolated take (not a crop) with a second model, cached by take SHA plus model-weights hash. Shift take-local word times by the exact `start_frame` only when the take PCM is proved unchanged and aligned in the master. For a mastered MP3, follow `dual-voice-grok-lesson-audio-and-pcm-mix.md` for decoder lead and placement: an encoder or mastering path can shift frames. Bind the exact selected take and locate its interval with a bounded sample-lag comparison against the decoded master; reject an ambiguous or weak match, then recognize the matched master crop and apply its measured offset. Feed those words to the sole caption builder only for the requests the primary pass missed. Never invent or estimate a time. A heard-word to expected-token projection (names, transliterations) may only reuse the heard words' own edges and stays labeled timing-only.
2. Triage each raw difference once, in order: explicit verified acoustic equivalences bound to this occurrence and master; focused second-model recovery of every expected token across the complete disputed span; same-context character-CTC corroboration under the bounded tie-breaker procedure above; otherwise a listening item. Do not use a fixed CTC-loss threshold as acceptance authority: losses depend on the model, candidate strings and crop. Category labels such as `minor_recognizer_noise`, `phonetic_variant`, function word, suffix-only or name/term are triage labels, never evidence that the words are intact. Require the exact raw finding ID, expected/observed wording, current-master hash and supporting clip or verified equivalence for every cleared occurrence; preserve the raw differences beside those dispositions. Digits, negations and acoustically distinct ordinary words remain unequal. Regression-test any automatic clearer with actual missing phrases, changed numbers, changed names, negation loss and `ye` versus `you` before allowing it to advance acceptance; unresolved or unsupported dispositions fail closed.
3. Inspect plan text before synthesis for voice text-normalization hazards. Removed non-Latin script leaves empty slots (`uses , from , to`) that the voice may fill with invented words, `21,23` can be read "21 comma 23", `7.6(5)` can have its parentheses read aloud, and numeric ranges become "to" (a benign spoken connector). Retaking identical text can repeat these; the fix is a spoken-text change that needs approval, not a silent retake. When approved romanization repairs a dropped foreign term, exercise the real extractor through the outgoing request and assert that every intended term survives in order. Inspect other foreign-term occurrences in that target for the same deterministic loss without widening edit or synthesis authority. Re-admit changed source/payload bindings while retaining old receipts; reuse unaffected takes only after proving complete spoken-payload, role and voice equality. A new source hash neither invalidates every healthy take nor legitimizes a stale affected one.
4. Shell hygiene: in zsh an unmatched `rm -f logs/x-*.log` aborts the whole `&&` chain before the real command runs, and `python -I script.py` omits the script's directory from `sys.path`; read the process log before assuming a launch happened.

## Continuous-parent split adoption

Use this when an authorized same-role continuous repair covers multiple existing request slots and must be split for assembly.

1. Authenticate the one parent provider return, complete submitted text, ordered source units and approved voice/settings. Require child source extents to reconstruct that payload exactly once; incompatible roles and intervening omitted Scripture remain grouping boundaries.
2. Choose cuts from measured word edges and corroborated clause context, not text proportion or silence alone. Record parent hash, PCM format and half-open child frame ranges. Compare each child's PCM bytes with its exact parent slice and account explicitly for excluded padding. Independently verify complete child wording and the reconstructed join; exact splitting proves neither lexical completeness nor speech-safe boundaries.
3. Link each child slot to the real parent request/return and frame extent through a typed split-derivative receipt. Do not invent child provider attempts or copy the full parent's payload receipt as child-generation provenance. Permit a missing child attempt only when the consumed selector validates explicit split provenance; retain ordinary returned-attempt checks for all other inputs.
4. Adopt through the existing transactional selectors and verify actual assembly readback. Test missing parent evidence, changed child PCM, incomplete/reordered source coverage and ordinary fragments without returns as fail-closed cases. Preserve unrelated inputs and finish fresh current-master QA before VTT or installation; child recognition is not whole-master clearance.

## Limits

This is not a generic production runner. Preflight compares texts, not audio; spoken misreads such as `42` require ASR/listening evidence.
