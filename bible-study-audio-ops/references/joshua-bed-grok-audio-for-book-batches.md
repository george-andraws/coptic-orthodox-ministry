# Joshua-bed Grok audio for full-book Bible-study batches

Use this reference when George asks to generate Bible-study audio using the Joshua music bed, especially for full-book regeneration or missing-audio sweeps.

## When this applies

Trigger phrases include:

- "use the Joshua music bed"
- "Joshua music bed"
- "use the music bed from Joshua"

Interpretation: the Joshua bed set has already been chosen. Do not pause for a sample-selection round unless George explicitly asks to choose among beds.

## Approved Joshua bed assets

Folder:

`/Users/ga/workspace/audio/joshua-piano-bed-samples/`

Known bed files:

- `01-joshua-jordan-crossing-reverent.mp3` — Jordan Crossing, Reverent
- `02-joshua-covenant-peace-warm.mp3` — Covenant Peace, Warm
- `03-joshua-jericho-vigil-somber.mp3` — Jericho Vigil, Somber
- `04-joshua-inheritance-light.mp3` — Inheritance Light

In the Numbers session, `03-joshua-jericho-vigil-somber.mp3` was used successfully as the book-level Joshua bed.

## Durable workflow pattern from Numbers

1. Run a prepare step before any TTS calls:
   - derive active source notes from the live vault folder;
   - exclude indexes/resources/status/archive notes and `publish: false` notes;
   - classify present-but-stale audio as missing if the current-policy triple is absent or metadata does not match the requested bed/pause/pre-roll/script hash.
2. Stage narration text outside the source notes:
   - replace Markdown headings with spoken heading text and an explicit `[pause:1000ms]` before H1/H2/H3;
   - add `[pause:500ms]` before each paragraph/logical block;
   - collapse repeated blank lines into one paragraph pause;
   - strip image embeds, URLs/source captions, Markdown tables, blockquote markers, footnote markers, and visual-only sections such as `Iconography and Visual Teaching` and `Teaching Notes` when they only contain classroom directions.
3. Preserve Scripture routing tags in staging only, not source notes:
   - `[scripture-voice: en-GB male] ... [/scripture-voice]` around blockquote Scripture;
   - verify balanced opens/closes and plausible nonzero Scripture block count for non-introduction notes.
4. Generate final deliverables per source note:
   - `audio/<stem>.mp3` final mixed file;
   - `audio/<stem> - narration-only.mp3` master;
   - `audio/<stem>.tts-metadata.json`.
   New or regenerated narration also writes `audio/<stem>.vtt` in that same run. A missing `.vtt` on older narration is transcript backfill pending, not a missing deliverable. See `references/narration-webvtt.md`.
5. Verify final MP3 duration is narration-only duration plus about 2 seconds. The Joshua bed should begin before narration by delaying narration, not by trimming the bed into the narration track.
6. Patch source frontmatter only after verification:
   - remove existing inline or block `audio:` keys;
   - insert one canonical block with verified duration, blank transcript, and blank Spotify fields;
   - assert exactly one `audio:` key remains.
7. Append a concise daily assistant log entry with count, bed, pause policy, total duration, and verification manifest path.

## Parallel helper pattern

For large books, a second helper runner can shorten wall-clock time, but only if it is scoped to a non-overlapping late-book subset via an `ONLY` environment variable. Monitor artifact triples and kill the helper if it converges with the main runner on the same remaining files. The main runner or a final verifier remains the source of truth.

The Numbers session used:

- main runner over the full 28-item manifest;
- one helper runner over a late 9-item subset;
- helper was killed once only two late files remained and the main runner had caught up;
- final verification checked all 28 source triples independently.

## What to verify before saying done

- active source count equals verified triple count;
- no partial triples remain;
- no missing triples remain;
- metadata has matching script hash, pause counts, bed label, `mix_applied: true`, and `final_differs_from_narration: true`;
- final and narration-only hashes differ;
- final minus narration duration is about 2 seconds;
- staging has no raw URLs/images/tables/headings/blockquotes/footnotes/visual-only leakage;
- frontmatter has exactly one `audio:` key per source note;
- daily assistant log entry exists.
