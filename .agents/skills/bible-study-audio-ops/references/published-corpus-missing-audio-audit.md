# Published-Corpus Missing-Audio Audit

Use this pattern when George asks which published Orthodox Bible studies lack audio in a generated website/corpus rather than in the canonical Obsidian source tree.

## Two separate scopes

Report both scopes when they differ:

1. **Literal audio-less pages:** every published Markdown page in the requested corpus subtree lacking both an `audio:` frontmatter block and an embedded `<audio>` player.
2. **Current Bible studies:** the literal set after excluding project-support and superseded material using frontmatter and canonical index evidence.

Do not call every Markdown page a Bible study. Common exclusions include `status`, `series-status`, `reference`, `resources`, `superseded-bridge`, index/readme pages, and notes explicitly marked archived, replaced, superseded, or unpublished. A `chapter-study` title containing “Research Notes” may still be support material, so inspect its role rather than trusting type alone. Conversely, general introductions and book overviews can be valid study pages when published as `chapter-study` and not marked support/superseded.

## Follow the publisher contract

Before counting, inspect the project's synchronization/publication code to learn how audio is attached and named. In the St. George Lessons publisher:

- auto-audio applies to document kinds `chapter-study` and `lesson`;
- source audio discovery checks publishable audio subfolders and same-folder MP3s;
- accepted stems include the exact Markdown basename plus known narration-only suffix variants;
- the generated page receives an `audio:` frontmatter block and an embedded audio player when a match is found;
- the generated public MP3 is stored under `content/audio/` using the slug-derived filename.

Therefore, for the generated corpus, absence of both generated markers is the primary page-level signal. A public-asset cross-check is secondary and must use the publisher's actual slug function, not an improvised filename guess. A page that has audio but no `.vtt` is not audio-less. That gap is transcript backfill pending under `references/narration-webvtt.md`, not a reason to regenerate.

## Verification and reporting

- Derive the candidate inventory from the live requested subtree.
- Parse frontmatter; do not classify solely from filenames.
- Keep excluded support files in a separate audit section so the count is explainable.
- Aggregate counts programmatically by book/folder and verify their sum equals the final list length.
- Check whether any listed page has a matching generated audio asset; report attached-vs-orphaned assets separately.
- Deliver a readable Markdown list and a sortable CSV for large results.
- Lead with the filtered Bible-study count, then mention the broader literal count if it differs.

## Book-recency and narration dashboard

1. Freeze the report's as-of date, timezone, active-guide inventory and book grouping. Rerun against live canonical sources rather than copying earlier table values. Exclude support/superseded notes using the rules above, retaining valid introductions and overviews.
2. For George's oldest-update view, define each book's date as `min(active study updated dates)` and sort ascending. Apply the requested age threshold to that aggregate, state the cutoff and inclusive/rolling convention, and label the column **Oldest study update**. This identifies books with at least one old study; it does not prove every study, or the book's most recent revision, is old. Disclose missing study dates instead of silently treating them as current.
3. Preserve that exact cohort when adding narration evidence. Inspect the publisher's lookup in `scripts/sync-content.mjs`: resolve `audio.source_basename`, root MP3s, local `Audio/` versus `audio/` conventions and accepted suffixes. Deduplicate resolved directories on case-insensitive filesystems. Missing frontmatter audio alone does not mean missing recording. Join canonical frontmatter titles or explicit source identities to website entries; filename stems can differ from titles through punctuation and session numbering. Verify membership, not just equal counts.
4. Read the existing `data/audio-status.json` and classifier `scripts/audio-status.mjs`; do not call the generator or sync during read-only reporting. Show the snapshot's checked time separately from the live source scan. Retain four states: **flagged stale**, **missing final audio**, **verified current**, and **needs review**. Preserve `recorded-unpublished` as a publication gap, not missing local audio. Explicit stale flags may conflict with newer production evidence; report the discrepancy before recommending regeneration. `allow_stale` permits playback, not freshness.
5. Use current supported receipt schemas to assess source-to-recording identity. A final MP3 matching its sidecar hash proves artifact identity, not spoken-content freshness. Raw-source mismatch alone is inconclusive because frontmatter edits change those bytes. Remote availability evidence does not prove remote byte identity; respect its classifier expiry. Missing VTT or narration-only master is a separate artifact gap, not missing final speech.
6. Compute oldest **recorded generation date** from companion `generated_at` or `generated_date`; parse numeric Unix timestamps as numbers and preserve date-only precision. Include dated-recording coverage, using existing recordings as the denominator. Do not substitute file mtime, canonicalization, publication/feed dates, repair, remix or installation timestamps. Incomplete coverage makes the minimum the oldest known date, not a certified oldest recording. Generation metadata can survive repair or assembly with reused fragments, so it does not establish the current master's last change or every fragment's age.
7. Aggregate statuses and percentages programmatically against the same active-guide denominator; show counts alongside percentages. Keep stale, missing and unknown separate rather than presenting an unqualified percentage up to date. An optional `(flagged stale + missing) / active guides` is an action-backlog measure, not a freshness score; reconcile contradictory/mutually exclusive states before summing.
8. Deliver one readable in-chat table sorted by oldest study update, with book, oldest study update, age, oldest known narration date, flagged stale, missing and needs-review counts. For an insight-oriented view, add the count and percentage of guides meeting the same text-age cutoff: a single old guide can otherwise make a mostly revised book resemble a wholly old one. Compact stale/missing into an explicitly labeled action-backlog column only when its breakdown remains visible; keep needs-review separate and distinguish targeted text catch-up from broad review and narration production priorities. Preserve the age filter unless George expands it, and disclose that recently revised books with audio work are outside that cohort. Highlight stale/missing books and put date-coverage caveats beside the table. A report is complete only when the table is delivered; progress updates or pending child results are not the deliverable. Do not claim complete listening or semantic comparison from metadata-only inspection.

## Latest-N narrations without installed VTT

Use this read-only procedure for a newest-recordings subtitle-backlog table; do not substitute the book-update ordering above.

1. Resolve the live canonical roots from the publisher's directory configuration before scanning. A readable but empty similarly named or legacy folder does not establish a File Provider failure; verify the consumer's actual source ancestry before entering cloud recovery. Keep canonical, generated-site and deployed subtitle scopes distinct.
2. Inventory active studies by parsed frontmatter and index evidence, retaining valid introductions and overviews. Resolve each final MP3 through the publisher's actual lookup order, including `audio.source_basename`, root files, publishable audio directories and supported suffixes. Search companion metadata in the applicable root/audio locations before calling its date absent. Deduplicate resolved directory identities and final MP3 paths, because case variants and several source pages can identify one recording. Keep excluded support/superseded notes and unresolved joins explainable.
3. Classify **no installed VTT** only after checking the selected MP3's same-stem companion and explicitly referenced source/metadata subtitle paths. Treat zero-byte, invalid and wrong-master VTTs as separate states, not absent files. A canonical-only scan cannot establish that no archived or deployed subtitle exists. Archive recovery is a later production prerequisite, not permission to launch recognition during reporting.
4. Read `generated_at` or `generated_date` from the recording's companion metadata. Parse numeric Unix timestamps numerically and ISO timestamps as aware datetimes before sorting; lexical sorting mixes incompatible representations. Preserve date-only precision and declare the timezone used for display. Never substitute canonicalization, installation, repair, remix, publication or filesystem dates for synthesis. Inspect linked production evidence for undated recent candidates. A date embedded in a run identifier is a **production-run date**, not an exact generation timestamp; label that evidence separately, do not silently assign local midnight, and do not invent within-run order or compare its unstated timezone as an exact instant.
5. Sort dated recordings newest first and select the requested unique count in code. Report the remaining undated count beside the result: undated recordings can outrank dated ones, so incomplete coverage permits only “newest identifiable/datable recordings,” not a certified corpus-wide newest-N claim. Keep run-date-only entries visibly distinct; use an explicit stable tie order rather than implying a known generation sequence.
6. Recheck the selected MP3, metadata and subtitle absence before delivery. Probe selected durations with `ffprobe -v error -show_entries format=duration -of json <audio>` when available; label metadata-only durations if not measured. Derive summed duration and all counts programmatically. Report actual role voices from nonzero role evidence rather than unused planned cast entries, and preserve explicit no-VTT/deferred-production status separately from an unexplained missing companion.
7. Deliver the requested table directly in chat with **Study | Audio generation date/evidence | Duration | VTT status**, ordered by the stated recency rule. Add useful provider/voice or mix details without repeating identical values in every row. For an export, include exact study, MP3 and metadata paths plus date provenance in a CSV outside the vault. State scan time, scope and material date gaps; do not modify notes, logs, media, subtitles or publication state merely to record the lookup.

## Single-page disappearance diagnosis

For one allegedly missing narration, build an evidence matrix rather than starting with regeneration:

| Layer | Verify | Meaning of failure |
|---|---|---|
| Canonical source | `audio` metadata and current content identity | Suppressed or stale source state |
| Canonical artifacts | Final MP3, narration-only master, metadata, hashes, duration | Missing or invalid production output |
| Generated page | Audio block/player and exact public source URL | Publisher/sync omission |
| Deployed object | Normal HTTP plus byte-range response, `audio/*`, total bytes, valid header | Missing or invalid public asset |
| Live page | Page response and rendered audio source | Deployment/UI problem |
| Status and index | Audio state and link agree with verified artifacts | Bookkeeping drift only |

Treat tracker rows as downstream records, never as proof that audio exists or is absent. When every delivery layer is healthy and only Status/Index says `not generated`, update those rows without touching the MP3. If the current audit cannot reproduce the original failure, report the present verified state and the bookkeeping inconsistency as the only established cause; do not claim that stale tracking caused a live outage.

When repairing tracker Markdown, preserve the table's existing link convention, encode spaces and apostrophes in ordinary Markdown destinations, and read back the exact affected rows. Record substantive repair in the canonical daily assistant log, but keep transient probe details out of the project status prose.