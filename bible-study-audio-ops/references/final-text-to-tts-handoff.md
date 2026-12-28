# Final-text to TTS handoff

Use this in combined Orthodox drafting, review, publication, and narration workflows.

## Required sequence

1. Finish the speaker-facing text.
2. Run the requested named-model review.
3. Apply revisions and verify citations against primary sources.
4. Run the final lesson/text verifier and a focused final review gate.
5. Sync a site copy or Google Doc only if that destination and write are authorized. When syncing, bind each mirror to the same approved source hash. Audio-only work can use the verified canonical source without touching a mirror.
6. Prepare narration without making a TTS request.
7. Read the staged transcript at the beginning, around major theological transitions, and near the ending.
8. Only after readback passes, run the live provider/voice preflight and production synthesis.

George explicitly prefers Grok TTS only after the final text is done. Do not spend TTS credits on an early entitlement probe when that sequence applies.

## Late-correction rule

Leakage scans and word counts do not catch semantic contradictions. Narration readback can expose a sentence that still states an inference as fact after another section was revised to make it conditional.

If readback finds a substantive manuscript defect, pause synthesis for the affected item. Report the exact sentence and evidence to the text owner; audio-only authority does not permit repairing the manuscript or refreshing its mirrors. After any separately authorized correction is accepted, verify the new source, regenerate staging, and verify the source and transcript hashes before resuming. Sync mirrors only if authorized.

## Single public-lesson narration

When the input is a published lesson URL rather than a vault note:

1. Resolve the canonical lesson body or article source and isolate it from site navigation, related-content cards, footer text, and other page chrome.
2. Create a listener-facing staging file from the complete substantive lesson. Keep the title, theological teaching, Scripture, reflection, and closing prayer. Stop before teaching guides, facilitator directions, sources, further reading, iconography credits, and other reader-only appendices.
3. Run the full leakage scan before synthesis: URL schemes, `www.`, Markdown link destinations, tables, image/caption text, visual directions, and terminal appendix headings must be absent.
4. Freeze the staging file, then calculate the script hash from the exact bytes the generator will read. Pass that same byte hash into production and require metadata to report it. Do not hash an in-memory string before adding a trailing newline while the generator hashes the saved file, because the two valid-looking hashes will differ.
5. Inspect production metadata before describing the performance. A successful render with `scripture: 0` is a single-voice narration, even if the lesson contains Scripture. If a distinct Scripture voice was requested, fail the run when the Scripture role count is zero and fix staging/routing before synthesis. If no distinct voice was requested, single-voice narration is acceptable, but do not claim separate Scripture casting or verified phrase-level emphasis that the metadata and listening checks do not prove.
6. Verify the final with `ffprobe`, a full decode check, and beginning/middle/ending listening or STT samples. Create a no-space WebUI delivery copy, prove it is hash-identical to the verified final, and embed that copy with `MEDIA:`.

## Mirror-verification pitfall

Google Doc updates may succeed while export verification fails because a heading was renamed during review and the verifier still expects the old anchor. Treat anchors as versioned assertions: inspect the exported document, update stale anchors to current headings, rerun verification, and confirm exact-title deduplication. Do not create a duplicate Doc merely because the old anchor failed.
