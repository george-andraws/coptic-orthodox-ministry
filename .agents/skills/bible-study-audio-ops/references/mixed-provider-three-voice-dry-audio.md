# Mixed-provider three-voice Bible-study audio

Validated pattern for short or long Bible-study audio where commentary, ordinary Scripture attribution, and direct divine speech use different providers or voices.

## Scope before generation

1. Resolve the canonical source note and index first. A numbered chapter note may be only a chapter-division reference while the full study lives in the prior guide.
2. State that distinction in the production record. Generate only the requested canonical note; do not silently synthesize a second full study.
3. Stage from the current Markdown and omit reader-only tables, links, source appendices, and visible verse labels.

## Role routing

Use explicit source-derived boundaries:

- `narrator`: commentary and headings.
- `scripture`: ordinary Scripture narration or attribution such as “Says the Lord of hosts.”
- `lord`: only direct first-person words spoken by the Lord when George has approved a distinct divine voice.

Do not route commentary references to God, patristic quotations, or narrator framing into the divine voice. When an attribution interrupts direct speech, split the block in source order: `lord → scripture → lord`.

After splitting:

- discard empty and punctuation-only segments (`.`, commas, whitespace);
- insert a real pause whenever adjacent segments switch roles;
- preserve punctuation in substantive segments;
- print the complete staged script plus all role-specific text before synthesis.

## Provider handling

Preflight every production role independently through its exact route and voice. A successful narrator probe does not validate the Scripture or divine voice.

For the validated OpenRouter combination:

- Deepgram Flux often returns a WAV (RIFF) body even when Content-Type says 24 kHz PCM. Decode as WAV when the payload starts with `RIFF`; raw-s16le decode of that header clicks at t=0;
- Fish S2.1 Pro returns 44.1 kHz mono PCM;
- convert each response according to returned content type before assembly;
- Fish’s default chamber echo is baked into synthesis. Use it only when intentionally cast; do not promise post-production echo removal.

Cache fragments by role and segment so interrupted runs can resume without regenerating verified parts. Never reuse a fragment unless the staged text, role, voice, and script hash still match.

## Dry-mode exception

When George requests **dry / no music**:

- the final MP3 and narration-only MP3 may intentionally be byte-identical;
- metadata should record `mix_mode: dry_no_music` (or the project’s equivalent);
- do not require `mix_applied: true`, differing hashes, or a two-second bed pre-roll;
- still preserve the canonical triple: final MP3, narration-only MP3, and metadata JSON.

The normal music-mix invariants apply only when a bed was requested.

## Verification

Before completion:

1. Verify every canonical artifact exists and is non-empty.
2. Verify duration and hashes against metadata.
3. Confirm one frontmatter `audio:` block with the measured duration.
4. STT-check the opening, at least one fragment from every voice role, and the ending.
5. Search staging for verse labels, Markdown leakage, internal role tags, and punctuation-only segments.
6. Confirm source-order role transitions and role counts in metadata.
7. Update the book index, canonical voice/audition registry when casting information changed, and the daily assistant log.
8. Deliver a no-space verified copy for an inline `MEDIA:` player when George asks to listen.
