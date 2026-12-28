# Mixed-provider character TTS production and publication precedent

Validated on Gospel of John Sessions 3–7. This is session-specific evidence for the class-level `bible-study-audio-ops` workflow.

## Durable production lessons

1. **Stable clone anchors:** A Fish or similar reference-voice clone must point to a stable canonical or project-local source file. Do not use a temporary take that assembly later renames, moves, or deletes. Preflight the clone from that stable anchor before the batch.
2. **Decode payloads by signature:** Some Deepgram Flux responses advertise `audio/pcm` while the body is a RIFF/WAVE container. Inspect magic bytes. If the body starts `RIFF....WAVE`, decode it as WAV. Treating its header as raw `s16le` creates a click at the start of every affected chunk.
3. **Repair the full provider scope:** When a container-decoding bug is found in one role, locate and regenerate every chunk produced through that path, then rebuild all dependent session masters. Do not repair only the first audible examples.
4. **Segment-resumable batches:** Persist role, provider, voice, text hash, and output path per segment. A long multi-session run should resume missing/current-invalid segments instead of restarting valid work.
5. **Routing gates:** Before generation, require every production voice to pass a live endpoint preflight and require semantic speaker counts to match staged role counts. For John 3:1–21, the verified Christ routing count was 17/17.
6. **Completion is session-level:** A complete segment count is necessary but insufficient. Verify final and narration-only artifacts, metadata, duration, book-specific tempo, no spoken verse labels, no markup leakage, one frontmatter `audio:` key, final status, and beginning/middle/end STT evidence.

## Validated John outputs

- Session 6, John 3:1–21: 1722.921088 seconds.
- Session 7, John 3:22–36: 1371.988730 seconds.
- Combined batch: 121/121 segments, no failures.
- Session 7 John 3:31–36 remained in the Evangelist lane because the source did not mark it as direct words of Christ. Do not override semantic source boundaries from theological inference alone.

## Publication handoff

When George asks to publish after audio completion, keep generation verification and repository publication as two gates:

1. Verify canonical audio and source frontmatter first.
2. Run content sync.
3. Build Quartz/site output.
4. Upload the synced audio directory to object storage.
5. Run the full test suite.
6. Rebuild the podcast feed.
7. Inspect the Git worktree before staging so the commit scope is visible.
8. Stage, commit with the user-supplied message, and push only after every preceding command exits successfully.

For the validated run: sync and Quartz build exited 0; rclone transferred 5 files / 165.953 MiB and completed 754 checks; tests passed 352/352; the podcast feed contained 749 items; commit and push succeeded. Counts are historical evidence, not future invariants.
