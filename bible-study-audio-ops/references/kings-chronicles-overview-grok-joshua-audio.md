# Kings/Chronicles overview audio with Grok + Joshua bed

Session precedent: generating overview audio for `1 Kings`, `2 Kings`, `1 Chronicles`, and `2 Chronicles` after the chapter/session audio already existed.

## Trigger
Use this pattern when George asks for audio for a named Bible-study book/set and a fresh report suggests the main sessions are already covered but overview/general-introduction notes are missing or stale.

## Key lesson
Do not blindly regenerate a whole named book. Re-scan exact active guide stems and compare against final MP3 stems across the book's actual output layout. In this project, Kings and Chronicles had different conventions:

- `1 Kings` and `2 Kings`: final overview MP3s live under `Audio/`.
- `1 Chronicles` and `2 Chronicles`: final mixed MP3s live in the book root, with companion artifacts beside them or in the local convention already used by the book.
- A strict `Audio/`-only scan falsely reported Chronicles as missing even though chapter audio existed in the root.

## Active source / coverage check
1. Prefer the book's `* Bible Study Index.md` active links when available.
2. Exclude indexes, resources, status, manifests, audits, archives, placeholders, and unpublished notes.
3. For each active note stem, search final MP3 stems in all local output locations that the book actually uses:
   - book root
   - `Audio/`
   - `audio/`
4. Treat overview/general-introduction notes as real active guide targets if they are linked/listed and published, but distinguish them from chapter/session counts when reporting.
5. When George says a book “should now have audio,” verify exact filenames and folder convention before repeating a missing-audio report.

## Generation pattern used
- Grok/xAI TTS via the existing `generate_ezra_grok_tts_with_pauses.py` generator.
- Joshua bed: `audio/joshua-piano-bed-samples/03-joshua-jericho-vigil-somber.mp3`.
- Bed label: `Joshua piano bed - Jericho Vigil, Somber`.
- Music pre-roll: narration delayed by `2.0s`, then verify final duration is narration-only + about two seconds.
- Real pause markers in staged script:
  - `[pause:1000ms]` before `#`, `##`, and `###` headings.
  - `[pause:500ms]` before paragraph/scripture blocks.
  - Collapse multiple blank lines/line breaks into a single paragraph pause.
- Remove listener-invisible visual material from staging:
  - image embeds and captions;
  - source/caption lines;
  - visual-only sections;
  - long tables, including multi-row comparison, architecture, glossary, reading-map, and guardrail tables, because reading them cell by cell sounds awkward; omit the table and a heading that only introduces it, keep surrounding prose, and do not turn cells into spoken sentences;
  - prose instructions such as “For teaching, use maps/diagrams...“ or “Students should see...”.

## Verification pattern
Before reporting completion:

1. Verify final MP3, narration-only MP3, and metadata JSON exist and are non-empty.
2. Verify `mix_applied: true`, correct Joshua `bed_label`, `music_preroll_seconds: 2.0`, and `final_differs_from_narration: true`.
3. Verify final and narration-only SHA-256 hashes differ.
4. Verify final duration minus narration-only duration is roughly 2.0 seconds.
5. Verify metadata pause counts match manifest pause counts.
6. Verify staging contains no URL, image Markdown, table rows, heading markers, blockquote markers, footnote markers, or visual-only leakage.
7. Patch source frontmatter only after verification with:

```yaml
audio:
  duration: "mm:ss"
  transcript: ""
  spotify: ""
```

8. Run a final coverage pass over the named books. Report active guide count, final MP3 stem count, and missing stems.
9. Add a short daily assistant log entry for the audio generation.

## Single-voice overview regeneration and parent closure

For an explicitly narrator-only overview, route every retained quotation through that one approved narrator. Do not inherit a chapter’s Scripture/character map. Resolve the current narrator against the overview’s historical cast and ask for a scoped change if its existing edition differs from the new book lock.

For Gemini overviews, apply the complete final-master lexical/restart coverage and bounded listening-crop procedure in `references/production-quality-efficiency-and-models.md`; beginning/midpoint/end and representative joins supplement, not replace, complete unit verification. Retain meaningful glossary definitions when the reviewed paired source policy requires them; exclude navigation mechanics rather than treating a glossary heading as authority to drop substantive prose.

Keep immutable production source/manifest receipts distinct from post-install canonical-source receipts. After frontmatter-only finalization, prove unchanged study-body and spoken hashes, rebase retained source extents by exact line/text identity, and write a separate current-source acceptance receipt without rewriting historical production evidence. Read back canonical audio, VTT, metadata, transcript and protected controls before claiming completion. Finalize any staged-only acceptance note so it no longer says installation is pending; link it from the book index and update only the accepted target’s status row. Preserve explicit publication/dashboard/cast-page pending states.

A parent-authorized registry append during another run can legitimately invalidate a protected raw registry hash. Compare the precise before/after change against that approval, preserve both raw hashes, and refresh only that registry receipt after confirming every other control. Never broadly reset control hashes or rerun a synthesis-first command to recover a bookkeeping failure. Avoid concurrent shared-registry writers.

When reusing an accepted overview adapter, first inspect its source/voice/mix constants, exact retention policy, protected-target guards, run namespace and focused generator/verifier/installer tests. Exercise the adapted tests and guarded installation dry run against the new target before replacement; an accepted book-specific adapter is not a generic runner. Treat an installer whose guards bind the previous canonical hashes as single-use: after replacement, use acceptance readback for verification rather than rerunning an installer whose preconditions no longer hold.

## Reporting shape
For George, keep the final answer concise:

- list the generated files and durations;
- state the verification evidence;
- include the final coverage result;
- avoid long implementation details unless there was a blocker.
