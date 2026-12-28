# Grok/xAI TTS preflight and credit gate

Use this before a Grok/xAI Bible-study narration run, especially when the guide is long or a batch will create many fragments.

## Preflight before expensive preparation

1. Confirm the source guide has passed final text verification.
2. Resolve the same xAI credentials and base URL the production generator will use. Read the shared resolver's non-secret `provider` field and require it to equal the authorized route, such as `xai-oauth`; do not assume a `credential_class` key exists and do not expose the bearer while inspecting the schema.
3. Choose a short complete production request for **every** intended voice when possible, and send it through `/v1/tts` with the exact intended language, codec, sample rate, timestamp mode and Hermes user agent. This lets a successful preflight become a reusable production take instead of an extra charge.
4. Require every response to contain non-empty decodable audio before launching staging-heavy, chunked, parallel, or full-book work. For timestamped output, also validate returned character identity, monotonic timing and bounds against decoded duration; decodability alone does not qualify the downstream timing interface.
5. Validate every required non-TTS production asset before synthesis, especially the exact approved music bed. A clean staging manifest is resumable, but a missing approved bed is not permission to substitute another bed or switch to dry output.
6. Save no preflight test audio into the canonical book audio folder.

A configured credential is not proof of TTS entitlement or available credit. The live preflight is the gate. If different voice requests return suspiciously identical durations, compare audio hashes and fully decode the files before assuming a stub or duplicate. If ambiguity remains, use one bounded longer complete-text probe with the same text across the intended voices and compare duration scaling and distinct bytes. Equal short durations alone do not establish failure, while distinct hashes and plausible duration establish neither correct voice identity nor complete spoken wording; retain the normal recognition and listening gates.

### Adopt an exact preflight take without resubmission

1. Compute the production request identity with the sender's actual wire serializer over the complete outgoing payload, including `with_timestamps`, voice, text, format and any pronunciation/style controls. Bind the provider route separately when it is outside the payload. Do not key reuse by text or role alone.
2. Index returned preflight receipts by that identity. Before adoption, require the same role and authorized voice, unchanged provider-response and audio hashes, successful full decode and valid timestamps. A local diagnostic transcription can support preflight qualification but cannot establish whole-master acceptance.
3. For an exact match, insert the existing receipt into the ordered production results and consume its existing audio path; call transport only for genuinely missing requests. Keep original provenance rather than manufacturing a second provider attempt.
4. Exercise the actual renderer with fake transport and a real retained preflight response: require zero submissions for the matching request and normal missing-only dispatch for the remainder. Test a changed voice or timestamp mode as a cache miss, and corrupted receipt/audio bytes as a refusal rather than an automatic replacement POST. Preserve uncertain attempts under the existing no-replay gate.

For timestamped WAV, strict FFmpeg can reject a complete xAI streaming response whose RIFF/data lengths are placeholders (`0x80000023` / `0x7fffffff`). Keep the provider envelope unchanged. After strict base64 decoding, qualify the exact known format (44-byte RIFF/WAVE PCM header, mono signed 16-bit, requested sample rate and correct block alignment), both sentinel values, integral nonempty sample frames, decoded sample duration against the returned duration, and timestamp range/monotonicity and character identity. Rewrite only the two length fields in a separate finite WAV, verify byte-identical PCM and full `ffmpeg -xerror` decode, and pin hashes for the provider body, finite WAV and PCM. Never use header normalization to accept unexpected chunk layout, real truncation, an arbitrary length mismatch or silence. Qualify this on every selected production voice.

## Credit or spending-limit response

Classify an explicit insufficient-credit or spending-limit response by both HTTP status and body; xAI can return HTTP 402 or 403. Do not retry a billing exhaustion as a transient transport error.

1. Stop new synthesis submissions across the run and reconcile already-in-flight responses before freezing the completion census. If preflight fails, do not launch the generator; if production has started, preserve every successful take and partial lesson.
2. Persist the exact pending request identities, source/voice bindings, fragment cache and run state so resumption submits only genuinely missing requests. Distinguish completed masters, partial lessons and untouched targets programmatically.
3. Report the status and relevant provider wording without team IDs or credentials. Say no audio was produced only when that is actually true; a mid-run limit does not erase earlier successes.
4. Continue independent current-master acceptance and already-authorized installation for completed eligible lessons. A billing stop blocks new TTS, not local QA or installation; spot checks alone still cannot clear acceptance.
5. Retain shared cache dependencies for pending lessons. Retire completed scratch only through the verified archival workflow, not merely because installation succeeded.
6. Identify account funding or spending-limit adjustment as George's action; never make the financial change or substitute another provider without explicit approval.

For an authorized use-until-limit run, continue eligible missing-only work until this evidenced stop or no eligible work remains; never generate filler or replay successful takes to exhaust credit. After credits are restored, repeat the short preflight and reconcile reusable takes before resuming. A previous limit response does not establish that TTS remains unavailable.

## Other responses

- `401`: refresh or repair authentication, then retry the short preflight once.
- `408`, `429`, `5xx`: use bounded exponential retry on the short preflight before classifying the run as blocked.
- Successful preflight followed by chunk failure: keep current fragments, inspect whether script hash and credentials still match, and use the established resumable-fragment workflow.

## Targeted pronunciation corrections

For an authorized retake of a confirmed pronunciation fault, use the documented `/v1/tts` REST `replace` map (IPA in slashes is supported), with one exact source phrase per key, rather than respelling the written script or relying on emphasis to change the phonemes. Pin the map in the request identity; keep the rendered captions, original text and voice unchanged. Verify the returned pronunciation in context: HTTP 200 and a playable MP3 do not prove the override took effect. A distinct correction does not reopen a consumed transport retry for another request. When `replace` and `with_timestamps` are both set, validate `graph_chars` against the deterministic spoken substitution result, not the unchanged submitted `text` (xAI documents the returned graph as spoken characters). Preserve the original source text and actual wire payload, require exactly the authorized match positions, and keep normal graph time bounds and full decode checks. Exercise a no-override control and a wrong spoken-graph refusal; a graph match still does not prove the name sounded right. Validate `replace` keys before dispatch: xAI rejects punctuation and symbols in match keys other than apostrophes. Match the smallest unique letter/digit/space/apostrophe phrase, keep punctuation outside that match or in the replacement value when needed, and use markup or a scoped prosody adjustment for punctuation-spanning phrases. Preserve failed request receipts and use a new versioned payload identity for a corrected request; do not retry the same HTTP 400 payload or erase the failure.

## Verification remains unchanged

After a successful production run, require the final MP3, narration-only MP3, metadata JSON, script-hash match, expected pause counts and complete hash-bound current-master acceptance. Require timed, hash-bound WebVTT unless George explicitly deferred captions; that exception disables subtitle work only, preserves any existing subtitle bytes and records subtitles as pending or stale. Opening/middle/ending recognition and full decode remain diagnostics, not substitutes for complete lexical/restart/join coverage. For an approved music mix, additionally verify the distinct final/narration hashes and measured music pre-roll on the exact approved bed. An authorized dry run uses zero bed pre-roll and may have byte-identical intended final and narration-only assets; preserve both canonical names.