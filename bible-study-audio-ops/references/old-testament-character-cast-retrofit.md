# Old Testament character-cast retrofit

Use when an existing narrated Old Testament book has approved commentary and Scripture voices, and George approves additional voices for unambiguous direct speech.

## Governing principle

Treat this as a selective downstream audio revision, not a new dramatic adaptation. Preserve approved narration whenever its spoken text, voice, pacing, and mix policy are unchanged. Replace or regenerate only Scripture/direct-dialogue segments whose role changes, then reassemble the affected guides. Reuse a fragment only when a content-addressed key covers normalized spoken text, semantic role, voice ID, language, speed, normalization mode, codec, sample rate, and bitrate; never reuse a positional file such as `part 017` merely because its index still exists. Validate a cached fragment with `ffprobe` before reuse because a key match does not prove a prior interrupted write completed.

Keep the source-fragment record immutable. Give each fragment a stable source ID plus original cleaned text, original token interval `[0, N)`, path, and hash. Build requested pieces as separate range records that reference that source. Reuse the whole file only for the exact original range `[0, N)` with the same voice. For any strict subrange, even one whose desired voice is unchanged, perform a verified cut; never shorten the source record's text in place and then compare the requested piece to that shortened text, because that can falsely authorize whole-file reuse and duplicate adjacent speech during assembly. Assert that ranges are ordered, disjoint, gap-free, and consume each source token exactly once.

Before rerunning any staging-preparation command, copy the exact pre-correction staging files to a dated immutable work directory. The cache cannot prove a fragment is unchanged once those old role/text bindings are overwritten. If the current pipeline cannot splice safely at stable segment boundaries, regenerate the smallest affected guide and report that honestly rather than claiming byte-level reuse.

### Forced alignment for selective cuts

Use text-constrained alignment only to locate boundaries in a known immutable source, never as proof that the waveform says the supplied text. Recover the authoritative cleaned source text and verify both its hash and the source-audio hash before alignment. Partition long audio at sentence boundaries that independent ASR actually recognizes, keep each forced-alignment window within the aligner's tested duration, and refuse proportional or invented timestamps when no safe anchor exists.

Track every canonical token by its original position. If normalization, punctuation removal, or compound-token handling filters ASR words, retain a separate token-to-original-timed-word index map; indexing the filtered token list back into the unfiltered word list silently shifts cut locations. For repeated text, select the intended occurrence by immutable token position plus surrounding context, not first string match.

For each accepted cut, decode the source to PCM once, slice by sample index, write the cut, decode it again, and require byte equality with the corresponding source PCM slice. Then independently transcribe the words immediately before and after each edited boundary. Do not make perfect whole-fragment ASR a prerequisite for preserving untouched interior audio: unrelated recognizer errors must be reported separately rather than forcing correct waveform regeneration. Conversely, never accept a synthesized replacement because forced alignment places it correctly; require replacement-clip ASR, voice/text/hash identity, and assembled-join QA. Reuse a previously verified replacement across sessions only when normalized spoken tokens, semantic role, exact voice, synthesis settings, and artifact hash all match.

## Source-derived routing

Use three layers:

1. commentary narrator;
2. Scripture narrator for biblical text, narrative frames, and ambiguous attribution;
3. character voices only for direct speech whose speaker is explicit in the canonical source.

Do not assign a voice merely because a character appears in the passage. Do not force approved-but-unused roles into ambiguous material. Keep introductions such as “Thus says the Lord” or narrative speaker labels with the Scripture narrator unless the source boundary clearly places them inside the utterance. Split transitions inside a verse at the actual speech boundary: for example, Isaiah says “Thus saith the Lord,” in Isaiah’s voice, then the Lord’s quoted words begin in the Lord’s voice. Determine first-person speakers from the passage context rather than pronouns alone; in Isaiah 49–50, the Servant’s first-person testimony must use the approved Servant voice, not the Lord’s voice.

Build a segment manifest in source order with at least: guide stem, segment index, role, source text, source locator, voice ID, script hash, generated-fragment path, and assembly status. Record zero-count approved roles in the book-level cast map, while per-guide metadata should carry the complete approved `role_voices` map even when a role count is zero.

## Approval and durable records

Before full generation:

- audition representative lines through the live production route;
- deliver samples as inline WebUI players;
- wait for explicit cast approval;
- write a dated book-local cast map under `Audio Production/`;
- preserve the prior canonical triples in a dated backup before replacing affected files;
- record the conservative routing policy and the provider/voice IDs in metadata.

The cast map distinguishes **approved voices** from **voices actually used**. Never imply every approved role appeared in the active source set.

## Archived production assets

Treat reusable beds and other approved production assets as read-only inputs when their original workspace has been cold-archived. Resolve the live file before synthesis; do not silently substitute a different bed when a retired workspace path fails. George's canonical preserved `Still Waters, D minor` bed is currently at `/Users/ga/Library/CloudStorage/GoogleDrive-georgeandraws@gmail.com/My Drive/HermesAI/Cold Archive/02-Bible-Study/03-Audio-Production/psalms-tts-work/music-bed-samples/psalms-bed-01-still-waters-d-minor.mp3`. Keep new fragments and logs in the active book workspace, never in the archived Psalms workspace.

## Production launch and concurrency

After the cast, ledgers, staging, and live voice preflights pass, render one representative guide as a production pilot. Create the run and log directories before invoking a shell command with output redirection, because the shell opens the log before the runner can create its own output tree. Wrap the runner's top level so every exception atomically changes status from `running` to `failed` with the failing guide and phase; a stale `running` file must never survive an exited process.

Require structural checks, metadata/hash checks, duration checks, full-guide STT, and targeted role-fragment STT to pass before advancing to the next guide; this catches assembly, tag leakage, attribution, and voice-route errors before they are multiplied across the book. A pilot report is valid only when its QA label is derived from checks actually executed: transcribe every synthesized wrong-voice span, every cut, and the assembled guide; reconcile assembled duration with the sum of planned parts; and compare the complete ordered cleaned-token timeline against the original. Reject a pilot whose duration or token timeline indicates duplicated whole fragments even if all individual files are decodable.

Default to one sequential generation process for quota-sensitive or shared-state pipelines. A resumable runner must use exact single-guide selectors, write fragments and metadata atomically through same-directory temporary files, and persist enough status to distinguish current, skipped, synthesized, reused, and failed work after interruption. Preserve real pause boundaries in the render plan; adjacent same-role text may be coalesced only when no pause intervenes and the provider character limit remains satisfied.

For a large book, one helper runner may process a disjoint late subset while the main runner handles the remainder only when parallel production is explicitly justified. Use exact, non-overlapping stem lists, separate status files, and separate work/log roots. Stop or repartition if the sets converge. After both exit successfully, ignore per-run counts as the final truth and run one verifier over the live canonical corpus.

A monitoring timeout that reports `process_running: true` is not a generation failure. Continue monitoring artifact and fragment growth, then require a clean process exit before final verification. Transfer ownership of a healthy long-running process without killing and restarting it; before any restart, inspect the process tree and status file to prove there is no live producer. Treat a stale `running` status after SIGTERM as interrupted state, not completion, and record who initiated termination so shutdown warnings are not misdiagnosed as the root cause.

## Verification gate

Derive active guides from the live book folder and apply the normal active-source exclusions. Then verify:

- every active guide has final MP3, narration-only MP3, and metadata JSON;
- no expected triples are missing;
- final/master hash and duration relationships match the declared mix policy: mixed output must differ by the expected pre-roll/mix delta, while explicit no-music output must be byte-identical to the narration-only master with zero pre-roll and `no_music: true`;
- metadata records provider, credential class, commentary voice, Scripture voice, complete role map, role counts, routing policy, source hash, script hash, synthesis settings, fragment hashes, and declared mix policy;
- source frontmatter duration is patched only from the verified final MP3;
- beginning, midpoint, and ending STT samples are checked for every final file;
- every routed character fragment is transcribed, not merely sampled, and scanned for spoken markup, internal role labels, or director instructions;
- character-fragment totals reconcile programmatically with manifest and metadata totals.

Compute expected role totals from the normalized, non-empty synthesis segments after all routing and cleanup, then reconcile that manifest against metadata. Do not count raw opening tags: an empty role span can leave markup balanced while producing no voiced fragment and a false count mismatch. Fail staging validation on empty role spans so this cannot reach synthesis.

Use one explicit `clean_for_speech` transformation for both old and corrected plans before comparing token timelines. Remove supported performance/display markup while preserving enclosed words, then compute both tokens and character slices from that cleaned string. Never run the spoken-token regex directly on raw markup, because tag names such as `emphasis` become phantom spoken tokens; never apply cleaned-text character offsets to the raw tagged source, because the indices no longer identify the intended words. Assert zero tag-name tokens and zero literal markup in every synthesized request, fragment record, and final transcript.

Ordinary biblical phrases must not be mistaken for internal labels. Scan STT for exact leak forms such as `scripture voice`, `slash voice`, `open bracket`, `close bracket`, or the pipeline's literal role tags. Never reject the ordinary word `voice` by itself, because legitimate commentary and Scripture use it.

Save a machine-readable verification report under the book’s `Audio Production/` folder and add it to the local production index. Append a concise daily log entry.

## Google Drive state

A successful canonical filesystem write proves local persistence, not cloud upload. Prefer authenticated Google Drive API verification when available: resolve the exact remote parent and filename, compare remote size and MD5 with the local file, and persist a machine-readable publication report covering every uploaded note, audio artifact, and production record. An uploader result of `unchanged` is acceptable only when that exact remote metadata comparison passed; command exit alone is not verification. If only File Provider metadata is available, check upload state for each newly written durable record. Treat `1`/true as uploaded. Treat `null`, unknown, or unavailable as pending/unverified, state that caveat precisely, and do not claim cloud synchronization until API readback or provider metadata proves it.

## Book-level completion rule

For a request covering a range or the remainder of a book, establish the exact stem count before work begins and reconcile that count at each gate: audit ledgers, corrected staging, generated fragments, assembled guides, canonical triples, verification results, publication records, and delivery copies. Parallelize independent speaker-ledger audits by session, but require one saved machine-readable ledger per requested session and merge/count them programmatically before routing changes begin. If a delegated partition times out or returns only a summary without its promised ledger, treat that partition as missing and recover it before rendering. Snapshot and hash all preexisting canonical triples before any prepare or generation step, then prove artifacts outside the requested range remain byte-identical. Do not call an audit, a renderer launch, or a partial batch an audio update; completion requires the requested assembled files, one verifier over the full requested set, verified remote publication, and one hash-matched no-space delivery copy per requested session.