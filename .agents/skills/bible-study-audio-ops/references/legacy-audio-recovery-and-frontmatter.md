# Legacy Audio Recovery and Frontmatter

Use this reference for historical audio-frontmatter restoration, unchanged reuse, and authorized recovery of archived finals, including non-MP3 recordings invisible to a publisher. Metadata restoration does not authorize media recovery or freshness claims.

## Historical audio-frontmatter restoration

1. Parse only the named report section or explicit page list; deduplicate programmatically and assert the requested count before opening a write lane. Resolve each page through its parsed `source_path` to the current canonical vault file, rather than treating its site slug as a vault filename. Check the live path and exact identity; generated source paths can be relative to the lesson-library root rather than the vault root.
2. Freeze each target's complete original bytes and stage proposed bytes outside the vault. Keep the report, archive, Git checkout, other vault notes and all media read-only. Do not add a daily log or change dates/indexes when the authorized delta is audio metadata only.
3. Read the user-authorized historical version with `git show '<revision>:content/<slug>.md'` or an exact cold-archive predecessor. Copy its complete raw `audio` object, including URLs or other fields when that historical source is explicitly authorized; do not replace it with a minimal duration/status example or merge invented fields. Preserve raw YAML rather than round-tripping the whole document: YAML parsers can coerce unquoted colon-form durations and change scalar types or formatting.
4. If that version has only a stub, search earlier ancestry with `git log --format=%H <revision> -- content/<slug>.md` and read candidate versions until a filled object is found. If the route changed, inspect `git log --follow --format=%H --name-status <revision> -- content/<slug>.md` and read the earlier filename at the corresponding commit. A reported `A` without detected rename is not proof of a new study: inspect the prior book tree and join candidate predecessors by exact canonical `source_path`, not merely chapter numbers, similar titles or route names. Preserve the literal reported slug; record the predecessor separately rather than silently normalizing the target.
5. Check cold-archive manuscript snapshots for unresolved targets, preferring accepted-canonical or pre-revision source copies over TTS staging. Confirm identity before copying. Treat unreadable archive bytes as unavailable evidence, not an empty audio object; use another verified predecessor or report the unresolved target rather than deleting on that basis. A status-only object, empty duration and blank links are a stub; substantive duration, recording URL or other real narration metadata establishes a filled object. Remove the entire `audio` key only after the available predecessor evidence establishes that no filled object existed.
6. Stage a replacement of only the top-level audio block. Preserve its historical fields and raw layout, changing or adding only the specifically requested status such as `audio.status: stale`. Do not add `audio_status: legacy`, stale opt-in, a new cache version, notice or any other unrequested field. Preserve surrounding blank lines, all other YAML and the body byte-for-byte. For a removal, leave no `audio:`, null object or empty stub.
7. Before the single canonical write pass, assert unique exact targets, valid staged YAML, expected object equality with only status overridden, and equality of all bytes outside the audio block. Check every live target still matches its frozen original; do not overwrite a concurrent change or silently refresh the baseline. Apply once, then freshly read every canonical file and verify the same preservation checks and installed hashes. Do not regenerate or publish merely to test this metadata repair.
8. Derive restored and removed counts from the verified per-target manifest and reconcile their sum to the requested set. When George requests counts and stop, report those totals and preservation/commit boundaries concisely, then stop.

## Reuse existing audio as-is

1. Resolve the exact queue target and canonical study before selecting its incumbent final MP3; distinguish the final from narration-only companions. Treat explicit reuse as a target-local no-synthesis decision, not permission to regenerate, remix, recast, repair, relocate or publish.
2. Record source and media hashes, byte sizes, measured duration and existing metadata/VTT inventory. Run `ffmpeg -nostdin -v error -xerror -i <exact-final.mp3> -f null -` and `ffprobe -v error -show_entries format=duration -of csv=p=0 <exact-final.mp3>`. Report decode success as technical readability, not a listening review or proof of source equivalence.
3. Preserve the study, MP3s and any subtitles byte-for-byte. Retain existing stale/legacy labels when current-text equivalence is unverified; do not add a new legacy field merely to record reuse. Missing VTT does not authorize subtitle generation or prevent the requested unchanged reuse, but it prevents claiming a newly verified production triple.
4. Persist the decision in the existing queue/state mechanism under its established ownership lock and atomic-write discipline, binding the exact target, source/media hashes, reuse-only status and no-synthesis authority. Read back the disposition and confirm protected hashes remain unchanged. Keep it distinct from installed/current acceptance so missing-audio selectors and later resumptions cannot regenerate the target or inflate completion totals.
5. Notify any active qualifier/sender of the changed target scope before its next consequential action. If no worker remains live, rely on the persisted selector exclusion rather than assuming a failed steering call delivered the instruction. Continue other eligible targets under their existing authority.
6. Report the retained recording and meaningful limitation briefly: existing recording reused unchanged, regeneration excluded, and stale/current relationship unverified where applicable. Do not reopen the reuse decision as a new audition.

## Reconcile recovery candidates before missing-only synthesis

Use this procedure when an authenticated recovery reader discovers possible historical evidence but leaves candidates held for classification. It establishes bounded recovery evidence, not a live sender binding.

1. Freeze and authenticate the original observation, recursive capture and prior lineage receipts by their existing hashes. Preserve the reader's raw held result. Join candidates by exact object ID and require unique, identical membership across discovery, capture and prior dispositions; equal counts or matching filenames are insufficient.
2. For each joined candidate, compare complete selected metadata, version, parent-chain edges and path, and the exact scoped direct-child census. For historical documents, verify byte size, content hashes and the actual body classification. Keep archive inventory separate from discovery membership. Reject unclassified archives/shortcuts or changed ancestry rather than inheriting a historical label from the name.
3. Compare historical bodies and authorized local receipt inventories against the frozen current request IDs and payload digests. Inspect the scanner's exclusion list before claiming no matches: a size cutoff can omit provider-response or recovery JSON. For an exact authorized list of oversized files, bound paths and sizes, reject aliases, and stream fixed-size chunks with an overlap of `max_marker_bytes - 1` so a marker split across chunks is not missed. Compare descriptor identity, size and modification time before/after reading and against the live path; retain skipped or changed files as unresolved. A negative marker scan supplements provenance checks, not semantic source equivalence or acoustic acceptance.
Before treating a Scripture block as missing, reconcile the exact candidate-ID set screened by recognition against the frozen legacy download inventory. Never restrict by a folder's leading chapter number: a multi-chapter legacy reel can hide the exact later chapter in a later part. A low whole-reel similarity score can also hide a usable contiguous block when the incumbent contains extra passages. Rank complete reels to find candidates, then test block-level ordered text, both natural boundaries and the authorized speaker before reuse or missing-only dispatch. Retain skipped/unreadable candidates as unresolved rather than turning an incomplete census into a negative finding.

4. Recheck approved-reuse selection pins and protected controls, then publish a separate immutable reconciliation receipt binding original observations, per-ID classifications, supplemental scan coverage and remaining gates. Read it back. Preserve both the raw held observation and the historical dispositions; do not rewrite either into a synthetic fresh success or dispatch admission.
5. Before transport, let the actual qualified sender consume the reconciliation through its reviewed adapter and obtain the required fresh authenticated readset under the real ownership/locking contract. A recent capture, historical classification or passing offline probe alone does not prove current source/cast freshness, caller admission or a bound sender. Report those stages separately and do not claim missing audio has been submitted until attempt-bound transport evidence exists.

## Archived recording absent from the player

1. Resolve the exact canonical note, then inspect its media companions and scoped cold-archive inventories before declaring narration missing. Search for completed OGG/Opus as well as MP3 finals; absence from the lesson folder or player does not establish absence of a recording. Generate only after recovery candidates are resolved under the current authority.
2. Verify the candidate's provenance, complete decode and measured duration; compare historical spoken input/transcript with current retained source. An opening title transcription is identity evidence only, not whole-recording acceptance or current-text equivalence. Preserve unverified legacy status and route current-production claims through the normal gates.
3. Inspect the current publisher's actual audio selection, filename, directory, metadata and transcript rules. If authorized installation requires MP3, stage a format conversion outside the vault, for example `ffmpeg -nostdin -y -v error -xerror -i <source.ogg> -c:a libmp3lame -b:a 128k -ac 1 -map_metadata -1 <staged.mp3>` for an appropriate mono speech source. Choose channel count and encoding deliberately; retain the original and record both hashes because lossy conversion does not preserve media bytes. This is conversion, not fresh synthesis or permission to recast/remix.
4. Decode the converted file completely, measure duration, then install at the exact publisher-selected path without overwriting an incumbent. Bind metadata to measured values and evidence; do not infer no-music, voice identity or source currency from a filename. On a partial-write retry, compare the existing destination and metadata with the intended hashes/state instead of blindly repeating the copy.
5. Search for reusable captions bound to the selected recording. Distinguish an absent optional VTT from a failed required caption gate: publisher audio discovery may allow no captions, but that does not waive normal complete-and-install requirements or establish a verified production triple. Never reuse subtitles bound only to a different encoded-file hash without the applicable validation.
6. Exercise the publisher's exact selection logic read-only against the canonical target when feasible. Distinguish verified file installation, verified selector pickup, executed sync/build and live publication. Reading a selection function alone does not verify that the target is selected. If the note cannot be read, preserve it and report metadata/selection verification as pending rather than claiming guaranteed next-sync pickup. A cloud lock is not permission to overwrite the note from a stale snapshot.
7. Report recovered versus generated, installed versus published, and any remaining source/caption/metadata gates. Installation for the next sync does not itself authorize running sync, build, commit or push.

## Bounded audit of existing-but-uninstalled lesson audio

1. Start with the named lesson library and known completed-run ledgers or archive inventories. Enumerate canonical lesson notes separately from final-media candidates, excluding series indexes unless they are explicitly narrated lesson targets. Do not dump a whole archive or classify every lesson without audio: the requested set is recordings that already exist but are not correctly installed.
2. Join candidates to notes using exact source paths, stored source hashes and generation/assembly provenance. Include completed staged MP3 masters and archived OGG/Opus finals; keep fragments, alternate takes and unrelated Bible-study production outside the recovery set. Resolve title-only or slug-only matches as candidates, not confirmed matches.
3. Build a per-target manifest with canonical note, candidate final, installed destination, source-equivalence evidence, measured duration, media hash, metadata/VTT state and actual publisher selection result. Count and deduplicate programmatically. Report confirmed recoverable recordings separately from ambiguous candidates and genuinely absent narration.
4. On installation authority, preflight the entire target set before copying or patching: sources readable, destinations absent or byte-identical, note identity verified, established metadata schema known, and required caption gates resolved. Reconcile an identical prior copy rather than overwriting it; preserve any different incumbent for explicit resolution. Derive durations from `ffprobe`, not a manually typed label map.
5. Keep note-read failures target-local. An OAuth-backed source read can establish identity or support diagnosis, but a cached download is not permission to replace a locked canonical file. Continue independent safe targets and retain exact pending metadata/selector gates for affected notes.
6. Verify using the publisher's actual read-only selection path where available, not just `exists()`, filename stems or decode success. Report per-target states and aggregate counts for media installed, note metadata complete, captions complete or explicitly excluded, and selector pickup confirmed. A partially installed set must not be summarized as fully ready for the next sync; sync/build/push remain separate permissions.

## Final-MP3 recovery

## Classification

- Compare the historical TTS input or transcript against the current Markdown before treating the audio as reusable.
- If the narration substantially predates the current text, classify it as `legacy`, not `current`.
- Do not infer currency from a matching title, chapter, filename, or valid MP3 alone.

## Bounded recovery

When George names one session or one final MP3:

1. Resolve the exact canonical study note and preserve the book's existing `Audio/` versus `audio/` convention. If no convention exists and George names one, use exactly that folder name.
2. Move only the requested final MP3. Do not also move narration-only masters, fragments, manifests, metadata, or alternate takes unless requested.
3. Verify the target exists and is non-empty, record its SHA-256 and measured duration, and verify the original source path is absent after a true move.
4. Do not modify the study note until George asks for the frontmatter update.
5. When asked, patch only that study's frontmatter. Do not change body prose, dates, status tables, indexes, or other sessions.

## Legacy frontmatter shape

Use the project's established audio block and the measured MP3 duration rounded to `M:SS` or `H:MM:SS`:

```yaml
audio:
  duration: "6:49"
  transcript: ""
  spotify: ""
audio_status: legacy
```

Use `audio_status: legacy` when the file is intentionally retained for an older text version. Never mark it `current` or `audio ready`, and do not claim the current study has current narration.

Before closing, verify:

- exactly one top-level `audio:` key exists;
- the frontmatter duration matches the moved MP3;
- `audio_status: legacy` is present;
- the exact canonical MP3 exists;
- no sibling study frontmatter changed.

This exception does not satisfy the normal production-triple requirement. It is an archival recovery of one known final MP3, not a current production finalization.