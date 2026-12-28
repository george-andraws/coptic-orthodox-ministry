# John 3–5 production handoff and routing lessons

Session-specific addendum to the canonical NT voice registry. The Obsidian registry and machine-readable cast map remain authoritative.

## Newly confirmed locks

- God the Father: `Fish Audio / echo`, using the accepted first take.
- John 5 paralytic: `Deepgram Flux / Donovan`.
- Pharisee bloc: `Fish Audio / Kore-clone`.

These supplement the established John/NT locks in `john-nt-cast-locks-2026-08-18.md`.

## Dialogue-routing safety

Build routing from source-derived direct-speech boundaries. Normalize extracted quotes and cast-map keys by collapsing whitespace, lowercasing, and removing punctuation differences such as curly apostrophes and em dashes. Prefer exact normalized matches. If a partial match is necessary, require a substantial key and test longest keys first. Never let a short token such as `Rabbi` capture a longer confession belonging to another speaker.

Before synthesis, print every non-narrator segment as `session / role / text` and inspect the complete list. Compare semantically marked words-of-Christ counts with generated Christ-role counts. Spot-check every approved character with multiple lines and every quote whose punctuation differs from its registry key. This is a production preflight gate, not post-generation cleanup.

For John, keep commentary `Google Gemini / Kore` with pitch-preserving `1.1x` assembly, keep Scripture and character voices at `1.0x`, omit spoken verse labels only from Scripture/direct-dialogue segments, and use no music or effects unless George changes the book-wide policy.
