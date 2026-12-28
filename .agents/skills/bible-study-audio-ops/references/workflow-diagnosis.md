# Diagnosis — conserved operational rules

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

## Coverage blocks

- A285–A313: original lines 285–313

<!-- CONSERVED A285-A313 BEGIN -->
## Legacy dry-versus-mixed edition checks

Before moving a legacy mixed master into the publisher-selected audio folder, bind both its final and narration-only SHA-256 fields to actual files. A matching dry-master hash proves the mix input; a shared basename or duration does not. Compare exact consumed staging and bounded actual-audio excerpts before replacing a different published take. Resolve the producer's hash contract: legacy `script_hash` can bind the tagged staging Markdown rather than `plain_script` text. Preserve both originals and never replace expected hashes to make a check pass.

For an edition switch with no prior VTT, inspect whether the existing speech includes teaching/reference appendices excluded by the current subtitle policy before starting whole-book recognition. Do not alter retention policy, invent timing or regenerate accepted narration merely to satisfy a music-only switch. If the normal MP3/VTT pair cannot be prepared without a content decision, obtain an explicit audio-only/no-VTT release exception or hold canonical selection and publication. An unanswered exception prompt is not approval.

## Required coverage and currency check

When a published narration disappears, diagnose each publication layer before regenerating anything:

1. Resolve the exact canonical source note, canonical production triple, generated site note, generated/deployed asset URL, live page, and project tracker rows. Do not infer one layer from another.
2. Read the canonical source note and generated site note separately; the generated copy is disposable and may hide the owning metadata.
3. Inspect the source `audio` block and run the installed publisher's eligibility check. Do not assume that `audio.status: stale` suppresses the player: current unchanged study routes normally retain narration with a previous-version notice. Check explicit opt-outs and retired-route exceptions separately.
4. Verify the canonical final MP3, narration-only master, and metadata directly. Check nonzero size, duration, provider/model, script hash, final-vs-master hash, and mix/pre-roll policy before deciding the artifact is healthy.
5. Probe the live page for its audio element and exact source URL. Probe that deployed URL with a normal request and a small range request; confirm status, `audio/*` content type, total bytes, non-empty audio bytes, and recognizable container/header. Object availability and UI visibility are separate facts.
6. Compare the current note against the narration metadata `script_hash`, generation timestamp, duration, and title/content identity. A substantial source correction can legitimately make a healthy MP3 semantically stale.
7. Treat Status/Index rows as bookkeeping, not availability evidence. If the canonical triple and live player are healthy but the tracker says `not started` or `not generated`, repair only those stale rows, preserve the audio, and verify the edited table rows from disk.
8. If George directs restoration despite a source/metadata mismatch, remove only the `status: stale` field, restore the verified duration and standard transcript/Spotify keys, and preserve the existing MP3. Do not regenerate or overwrite audio unless he asks.
9. Run the owning content sync and verify the regenerated page/index when deployment is in scope. A canonical source edit alone does not restore the production player until the site is rebuilt and deployed.
10. When chapter pages expose healthy audio but the book summary or narration-progress page is stale, inspect the aggregate narration-coverage data separately from the audio manifest. Run the audio/content sync before regenerating coverage, then assert programmatically that every published audio-manifest entry is marked narrated and that the built book and progress pages report the same count and duration. Do not repair aggregate Markdown by hand; stale generated coverage can leave every leaf player working while summary surfaces still report zero.

Explain the strongest supported cause, not merely the latest propagation event. Distinguish clearly among `file missing`, `live player missing`, `metadata suppressed`, `audio no longer matches revised text`, and `tracker drift`. If current evidence proves only that all delivery layers are healthy now, say that a prior live failure cannot be reconstructed rather than inventing one.

For each active source note, require all three artifacts:

- `audio/<stem>.mp3` or the book-local convention such as `Audio/<stem>.mp3`
- `audio/<stem> - narration-only.mp3` or the book-local convention
- `audio/<stem>.tts-metadata.json` or the book-local convention

Those three files are the missing-audio gate. A missing same-stem `.vtt` is transcript backfill pending, not missing audio, and must not by itself regenerate or stale-mark the MP3. New or regenerated narration still writes the `.vtt` in the same run. See Timed WebVTT transcripts.

Do not rely only on old manifests or index links. Derive the source-note list from the live book folder and filter it deliberately.

Artifact presence alone is not enough when George asks for current Grok/Psalms audio. Treat files as stale and regenerate when metadata/duration checks show they do not match the requested policy: wrong or missing Psalms bed, no `2.0s` music pre-roll, stale script hash, missing/incorrect heading or paragraph pause counts, final hash equal to narration-only hash, or missing `final_differs_from_narration: true`. A missing `.vtt` is not one of these stale conditions. Replace or delete a `.vtt` only when the final MP3 changes or its `audio-sha256` no longer matches. Preserve the book's existing output folder convention (`Audio/` vs `audio/`) when replacing existing audio. Some books use a mixed layout: final mixed MP3s in the book root, narration-only masters under `Audio/`, and metadata JSON beside the root final MP3. In that case, patch cloned runners so metadata records the actual final root path after moving/copying the mixed file, not the temporary `Audio/` output path. See `references/stale-audio-policy-regeneration.md`.

<!-- CONSERVED A285-A313 END -->

## Cross-run production status audit

Use this procedure when George names several audio runs, storage folders or historical size estimates and asks what is done, running, installable or safe to clean up. This is a read-only investigation, not permission to restart workers, change schedules or retire files.

1. Resolve each named item to its exact run root and owning session lineage. Use scoped session search to recover the latest user authority, listening decisions and explicit holds; use manifests and continuation notes as pointers, not current-state proof. Keep overlapping nightly, paid-Batch and pilot lanes separate even when they concern the same book.
2. Build one per-study stage ledger from current artifacts: synthesis returned, master assembled, QA accepted, captions verified, canonical installation verified, archive recorded, remote recovery verified, local retirement completed. Aggregate and deduplicate by stable study/request IDs in code. Distinguish request attempts from unique returned requests and study counts; never subtract across unlike cohorts or treat all admitted requests as currently eligible. Reconcile totals that disagree before reporting remaining work, or report the unresolved count without a derived completion estimate.
3. Check actual execution independently: inspect owned processes, latest log timestamps, saved job state and the completion consumer. A scheduled take collector is not an installer, and a historical background launcher is not evidence of current progress. Classify each lane as actively executing, scheduled, idle with authorized work remaining, or explicitly held. Report the next execution-capable continuation when verified; do not describe an orphaned pipeline as running.
4. Verify installed targets from the canonical notes and exact media paths, checking MP3/VTT presence and applicable metadata; compare installed media hashes against accepted-delivery receipts where available. Reconcile cumulative installation after subset repairs. Label presence-only checks separately from hash-verified acceptance. Archive receipt presence alone proves neither current remote bytes nor a successful restore; explicitly state whether this audit exercised recovery.
5. For cleanup, inspect imports, locks, recovery scans and manifest paths consumed by active senders before calling an old root disposable. Partition completed study-local evidence, held/unfinished inputs and shared runtime dependencies. Report the exact dependency that prevents retirement; do not recommend deleting an entire predecessor root merely because its original production mission ended. Qualify any dependency relocation as separate implementation rather than a proven fix.
6. Reconcile prior listening and processing approvals before identifying decisions needed. Keep wording acceptance separate from mastering, caption and install gates, but do not invent another whole-run approval. A status-only request does not authorize execution; it also does not revoke existing continuation authority. Describe authorized-but-idle work as such instead of ending with a generic request to proceed. Queue only genuinely unresolved cast, sound or explicit hold-release decisions.
7. Present one compact summary table, then per-project **done / running or idle / next required gates / cleanup blocker**. Lead with the consequential result and separate user decisions from agent-executable continuation. Preserve the requested scope; mention adjacent lanes only when they explain duplication or a dependency. Label storage figures as historical, currently measured logical bytes, archive payload or estimated reclaimable bytes. Do not equate folder size, relocation or a successful upload with verified disk savings.

Treat an inferred caption remedy or cloud-hydration workaround as a hypothesis until exercised. Report the evidenced failing gate and the next diagnostic, not an untested repair as established procedure. Reuse existing occurrence-bound acceptance and recognition-recovery workflows rather than lowering alignment thresholds or reopening settled listening questions.


