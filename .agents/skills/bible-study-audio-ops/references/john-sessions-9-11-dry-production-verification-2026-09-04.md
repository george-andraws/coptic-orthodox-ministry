# John Sessions 9–11 dry production verification

Validated on 2026-09-04 for John 4:43–54, John 5:1–18, and John 5:19–47.

## Reusable batch pattern

1. Preserve a completed staging manifest across a transient provider-credit block. After funding is restored, rerun the short production-path preflight and resume the existing manifest rather than restaging finalized text.
2. Require the generation status to reconcile exactly with the manifest: `status == ready`, `completed == total`, and an empty failure list. This batch completed 179/179 segments.
3. For each source stem, require a non-empty final MP3, narration-only MP3, and TTS metadata JSON in the canonical book audio folder.
4. Recompute the script hash from manifest segment text in source order, joined with the pipeline’s exact separator, and compare it with metadata. Do not approximate the hash from the source Markdown.
5. Compare `ffprobe` final duration with metadata duration and verify source frontmatter has exactly one `audio:` key with a `M:SS` duration.
6. For the John dry baseline, assert `no_music: true`, the dry mix mode, Kore commentary at 1.1x, and other roles at 1.0x. Do not apply music-oriented assertions such as “final hash differs from narration-only” when the approved dry pipeline intentionally produces equivalent masters.
7. Reconcile metadata role counts with the manifest and require exact semantic coverage, especially every words-of-Christ span mapped to one Jesus-role segment.
8. Search staged text for leaked HTML/CSS markers, URLs, blockquote markers, and internal role tags.
9. Transcribe 20-second samples near the beginning, midpoint, and end of every final file. Require intelligible speech and reject literal markup or role-label leakage. Do not use a blanket regex that rejects every natural phrase like `Verse 34`; commentary is allowed to cite verses. Test only the staging pipeline’s actual spoken-announcement syntax or compare against known forbidden labels.
10. Update the book status table and append the durable completion outcome to the daily assistant log only after verification passes.

## Verified outputs

- Session 9: 60 segments, 23:56, roles narrator/scripture/Jesus/nobleman/servants.
- Session 10: 59 segments, 21:03, roles narrator/scripture/Jesus/healed man/authorities.
- Session 11: 60 segments, 23:34, roles narrator/scripture/Jesus.

All nine beginning/middle/end STT samples were intelligible and free of markup leakage. The first broad spoken-verse-label assertion was correctly narrowed after it falsely matched legitimate commentary, confirming that semantic validation must distinguish narration labels from explanatory prose.
