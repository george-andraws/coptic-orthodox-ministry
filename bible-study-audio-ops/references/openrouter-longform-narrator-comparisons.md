# Long-form OpenRouter TTS comparison workflow

Use this reference when auditioning a candidate narrator against an already-produced Bible-study voice.

## Match the historical source exactly

1. Read the production metadata to locate the staged transcript used by the baseline voice.
2. Separate commentary/narrator segments from Scripture and character dialogue using the production role map, not prose heuristics alone.
3. Select a contiguous 5–8 minute commentary passage containing ordinary exposition plus Greek, theological, or other pronunciation-sensitive material.
4. Keep wording and punctuation unchanged so the comparison measures voice performance rather than script differences.

## Chunk safely

A long Deepgram Flux request around 5,957 characters returned HTTP 413 in the validated run. Split at paragraph boundaries into conservative chunks below about 1,900 characters unless current provider documentation gives a smaller limit. Preserve source order and record the chunk manifest.

Generate and verify every chunk independently. A timed-out download may leave a valid-looking but truncated RIFF/WAV file, so HTTP 200 is insufficient: inspect byte size, container, and duration against the text length before joining.

## Decode by bytes, not labels

Responses labeled `audio/pcm` may be headerless PCM or may begin with `RIFF` and be WAV-wrapped PCM. Inspect the first four bytes:

- `RIFF`: let FFmpeg autodetect the WAV container.
- Headerless PCM: explicitly set `-f s16le`, the returned sample rate, and mono input.

Do not force WAV-wrapped output through the raw-PCM decoder; doing so injects the header as audio and can obscure truncation mistakes.

## Assemble and verify

- Normalize each chunk to the same sample rate, channel count, codec, and bitrate.
- Join in source order. Re-encode if needed for robust timestamps; stream copy is acceptable only after container/timestamp checks prove the result clean.
- Verify final duration and compare it with the sum of chunk durations.
- Run full-take STT when practical. At minimum spot-check the opening, a technical/theological midpoint, every join boundary, and the ending against the exact source text.
- Save the canonical audition and its registry entry in the project-local Obsidian `Audio Production/` area. Workspace copies are disposable after canonical-copy hash/size verification.

## Evaluation dimensions

Ask George to compare long-form fatigue, authority/warmth, handling of Greek and theology, pacing consistency, and whether the voice drifts into conversational or customer-service delivery. Keep technical validity, subjective quality, and production suitability as separate conclusions.