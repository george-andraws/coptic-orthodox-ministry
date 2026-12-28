# Source Policy — conserved operational rules

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

The original default bed and pre-roll below describe the legacy Grok/Psalms lane only. Do not impose that bed on other books or override an approved dry, Joshua, or custom-music lane. Resolve explicit mix policy before production; the core requires investigation if none is resolved. All other source, pause, filtering, normalization, and artifact rules remain applicable.

## Coverage blocks

The conserved leading-inhale instruction is subordinate to the approved role-scoped, speech-safe treatment in `references/spoken-scripture-refs-and-debreath.md` and `references/workflow-repair-stt.md`. Detection only proposes ranges; corroborate exact word/syllable onsets and waveform context before authorized editing. Preserve ambiguous consonants and approved Scripture-character breaths; no automatic all-fragment silencing.

- A106–A109: original lines 106–109
- A232–A250: original lines 232–250
- A265–A270: original lines 265–270
- A314–A328: original lines 314–328

<!-- CONSERVED A106-A109 BEGIN -->
Build and freeze the canonical source manifest before assigning voices. Derive it from the live book index plus source frontmatter, assign any parallel role-audit workers explicit non-overlapping basenames, persist their findings in machine-readable batches, then deduplicate and count programmatically. Reconcile the collected source count, chapter/range coverage, and final speaking-role inventory against the requested corpus before casting; duplicate coverage can otherwise conceal omitted late-book studies. Treat delegated free-text summaries as leads, not proof of complete coverage.

Byte-read every exact source note before declaring the manifest frozen; a cloud-backed path can exist, report its logical size, and still be an unreadable File Provider placeholder. If a bounded retry still cannot hydrate a source, fetch that exact object through the OAuth-backed Google Drive API into the isolated run snapshot rather than editing or moving the canonical note. Disambiguate duplicate Drive names with canonical parent/path evidence plus size, checksum, and modified time; never select the first name match blindly. Verify downloaded bytes against Drive metadata, record the Drive file ID and checksum in the source manifest, and parse only the immutable snapshot so later hydration or sync changes cannot alter the run silently.

<!-- CONSERVED A106-A109 END -->

<!-- CONSERVED A232-A250 BEGIN -->
## Default policy

Unless George says otherwise:

1. Search the target book or lesson set for missing audio first.
2. Generate only missing items.
3. Use Grok/xAI TTS when requested or when following the newer Baruch/Genesis-style pipeline.
4. Use the Psalms bed `psalms-bed-01-still-waters-d-minor.mp3` / `Still Waters, D minor` unless another bed is named. Resolve and validate the exact approved bed before launching synthesis: require the file to exist, be non-empty, decode successfully, and match the intended asset identity. If it is missing, preserve the clean manifest and stop for an explicit choice; never silently substitute another available bed or publish a dry mix. If George names the Joshua music bed, treat that as an already-approved bed family and use the established Joshua assets without a new sample-selection round; see `references/joshua-bed-grok-audio-for-book-batches.md`.
5. Add real `1.0s` pauses before H1/H2/H3 headings.
6. Add real `0.5s` pauses before paragraphs.
7. Treat repeated blank lines or line breaks as one paragraph pause, not stacked pauses.
8. Start the music bed `2.0s` before narration by delaying narration, then verify final duration is narration-only duration plus about two seconds.
9. Do not narrate embedded images, listener-invisible visual material, classroom-only teaching directions, reader-only source appendices, source lists, or URLs. Remove image embeds, source/caption lines, visual-only sections, instruction paragraphs/bullets such as “Show: Use ...” or “Use the map/chart/schematic...”, and in-body `Lesson guide` / `Teaching note` blocks. Stop narration at terminal reference-section headings regardless of minor wording or heading depth, including `Sources`, `Source Notes`, `Sources and Further Reading`, `References`, `Bibliography`, `Works Cited`, `Further Reading`, `Teacher's Notes`, `Reference Terms / Glossary`, and `Translation and Source Notes`; omit the heading and the complete section body rather than filtering only obvious link lines. In retained substantive prose, preserve meaningful Markdown link anchor text but strip the destination, and remove bare URLs, autolinks, domain-only citations, and URL fragments before paragraph coalescing. Fail staging if any URL scheme, `www.` host, Markdown-link destination, autolink target, or recognizable domain path remains. Apply line-level filters before paragraph coalescing, then scan every final staged script across the whole requested manifest; filtering after lines are merged can leave excluded material embedded inside otherwise valid narration. Preserve substantive theology near an image or citation while removing only listener-invisible descriptions and source mechanics. Inspect complete heading-bounded sections and mixed paragraphs before filtering: reader directions and substantive theology can share one paragraph, so standalone-line filters alone do not establish retention correctness. Record the exact source-derived spans retained and excluded; do not select theology by a positional heuristic such as keeping only the last sentence, because sentence position does not establish meaning. Add a complete-section fixture that proves the next substantive heading and its body survive, the reviewed theological spans remain verbatim, and image-directed prose plus captions are absent from both written and spoken staging. Add RED/GREEN fixtures for every new heading alias, bare URL, autolink, Markdown link, and mixed prose-plus-link shape. If a staging-policy correction changes script hashes after production has begun, compute the exact affected manifest set; regenerate only fragments whose cleaned spoken text changed, repair any independently proven corrupt fragment, reuse all other fragments only after receipt identity checks, and reassemble/reverify every affected final. Never retain audio whose metadata points to a superseded script.

For an **only missing audio** request, report absent exact-basename MP3s separately from policy-stale artifacts lacking the production triple. Generate only absent files unless George authorizes refreshing stale audio.
10. Strip approved semantic display markup while preserving enclosed words. For example, `<span class="words-of-christ">“Come and see.”</span>` should narrate as `“Come and see.”`; the staged or final narration input must not contain `span`, `class`, or the CSS class name.
11. Normalize spoken text per `references/spoken-scripture-refs-and-debreath.md`: `St` before saints → `Saint`; `John 13-19` → `John 13 to 19`; do not voice punctuation, `[^footnote-id]` markers, footnote bodies, or citation keys. Preserve the cited sentence; scan final TTS payload and transcribe affected clips.
12. Do not send `[breath]` or `[sigh]` tags. After synthesis, replace leading audible inhales with silence of the same length and keep the pause plan. See `references/spoken-scripture-refs-and-debreath.md` and `scripts/spoken_refs_and_debreath.py`.

<!-- CONSERVED A232-A250 END -->

<!-- CONSERVED A265-A270 BEGIN -->
11. Some book guides use standalone inline Brenton quotations instead of blockquoted Scripture, for example `"..." (Deuteronomy 12:2-3, Brenton)`. Treat those standalone quote paragraphs as Scripture voice blocks in staging, with a parsed Scripture reference, rather than failing `no Scripture blocks staged` or narrating them as commentary. Do not modify the source notes just to add voice markers.
12. Save final MP3s in the book-local audio folder using the exact source-note basename.
13. Save `<stem> - narration-only.mp3`, `<stem>.tts-metadata.json`, and, for new or regenerated narration, `<stem>.vtt` beside the final MP3. A missing `.vtt` on older narration is not a reason to generate audio.
14. Patch source frontmatter after audio verification with `audio.duration`, `audio.spotify: ""`, and `audio.transcript`. Use the stable book-local transcript path when a transcript artifact exists; leave the value empty only when the production has no transcript. Normalize away prior inline and block audio forms so exactly one `audio:` key remains.
15. Append a brief entry to the canonical daily assistant log for active Bible-study audio work.

<!-- CONSERVED A265-A270 END -->

<!-- CONSERVED A314-A328 BEGIN -->
## Active source filtering

Exclude from source coverage:

- book indexes
- resource notes
- status notes
- archive/superseded notes
- notes with `publish: false`
- notes whose frontmatter `type` begins with `archived`

Do not exclude a published `chapter-study` merely because the canonical index lists it under `Maintenance-discovered notes`. That label may describe discovery history, not supersession, and such notes still count when George asks for every Bible study in the book or reports missing exact-basename audio. Exclude a duplicate only when the note itself or the index explicitly marks it archived, superseded, unpublished, or replaced. When duplicate chapter ranges exist, inspect the canonical book index and frontmatter together rather than treating either filename heuristics or section placement alone as authoritative.

For a session-based book batch, derive the manifest from notes whose frontmatter identifies an actual session and sort numerically by that `session` value. Treat a missing session field as a classification question, not a sortable default: explicitly exclude verified overview/index/resource notes, but fail the manifest gate on any remaining ambiguous note so an overview cannot enter production and a real study cannot be silently skipped. See `references/split-chapter-grok-psalms-tts-audio.md`.

<!-- CONSERVED A314-A328 END -->

## Active policy details

### Queued-source reconciliation

Use this procedure when an immutable queue's full-source hash differs from the current canonical note but its body hash is available. Reconciliation clears only the source-version mismatch; it is not synthesis, recovery, cast, acceptance or installation authority.

1. Verify the frozen queue's own expected hash, exact target row and canonical source path, then byte-read the current note and its independently frozen source snapshot. Require the current bytes to match that snapshot before treating its production plan as applicable; never rewrite the queue or replace an expected hash merely to pass preflight.
2. Split frontmatter using the queue producer's exact byte convention and hash the retained body, without decoding/re-encoding or normalizing newlines first. Require equality with the original queue body hash. Check relevant parsed frontmatter separately, including book, publication eligibility, update value and audio state. Matching body hashes establish unchanged body bytes, not the contents or harmlessness of unavailable predecessor YAML; do not claim to have reconstructed a metadata diff without both versions.
3. Verify exact canonical index membership by parsing both wikilinks and ordinary Markdown links. Remove wikilink display aliases; for Markdown targets, remove optional angle brackets, URL-decode the path with `urllib.parse.unquote`, separate query/fragment with `urlsplit`, and resolve relative paths against the index directory. Compare the resolved canonical source identity, allowing extensionless wikilinks. Do not search only for `[[<basename>` or conclude that no studies are indexed from an empty wikilink extraction: an index may use percent-encoded `.md` links exclusively. Keep site slugs as separately mapped identifiers, not substitutes for canonical paths. Pin the current index, selected incumbent media in frozen order and metadata; report unreadable inputs as remaining blockers rather than borrowing historical observations as fresh evidence.
4. Write a separate immutable receipt containing exact target, original/current source hashes, body hash, queue pin, current source/snapshot pins and observed index/media pins. Keep dispatch, adoption and installation authority explicitly false. Read back the receipt and recheck protected input pins.
5. Exercise the unchanged selector with the real receipt and only observations actually collected. Assert the specific source-mismatch refusal disappears while missing recovery/cast/qualification evidence still refuses. A transition to a later fail-closed reason is successful source-gate reconciliation, not a passed production preflight; never fabricate the remaining receipts to obtain a green result.

### Independent printed-verse inventory

Before attributing speakers or qualifying a new source shape, derive a read-only verse inventory independently of the producer ledger:

1. Hash the complete immutable source bytes. Scan all Scripture verse markers in source order, including multiple `<sup>N</sup>` markers on one blockquote line; delimit each verse at the next marker rather than treating the line as one verse.
2. Preserve the study chapter, exact printed label, enclosing heading, source line and UTF-8 byte extent of each raw verse span. Use an occurrence-aware identity such as `(canonical source path, study chapter, printed label, occurrence ordinal)`. Repeated printed labels can be legitimate where study and Septuagint chapter boundaries differ; never require global label uniqueness or renumber the source to satisfy a parser.
3. Assert each recorded byte slice reconstructs its raw span exactly, identities are unique, and the ordered inventory reconciles with independently established edition/range coverage. Do not require a single gap-free `1..N` sequence without first resolving the source's chapter frames. A filename chapter is a study locator, not proof of every quotation's Scripture chapter.
4. Classify non-numbered blockquotes by complete source context. Patristic quotations, prayers and teacher callouts are not automatically Scripture, and a blockquote marker alone establishes neither retention nor speaker attribution.
5. Persist the inventory and compare exact ordered span membership with the production plan. A short exact-word voice preflight verifies only those sampled payloads and transport; it does not clear full-study retention, attribution, assembly or installation gates.

### Distinguish inline glossaries from terminal appendices

Before using a stop-at-heading extractor, inspect the complete remainder of the retained study. If a glossary is followed by a substantive same-level section, exclude only the glossary span from the paired staging view. Compare the exact before/after heading and paragraph identities, require the full substantive suffix to survive into the outgoing speech and written cues, and verify the prior units and Scripture positions are unchanged. Record the original glossary range and digest; do not rewrite the source or narrate the glossary to make extraction pass.

### Audit vocabulary and references after the written extractor

Scan the **actual spoken requests** for vocabulary terms and references that the subtitle extractor or reference cleaner transformed. When a written Greek word has a source-supplied romanization, narrate that romanization once and check that removing the paired Greek script did not strand appositive punctuation. When the Greek word is the only lexical subject or object (for example, “uses [Greek term]” or “a form of [Greek term]”), hold only the affected payload until a reviewed romanization is bound to that exact occurrence. An exact alignment against a projection that dropped the word cannot clear the loss. Preserve the canonical text and audit the separately derived cue view; do not insert guessed Greek into Scripture. Check numbered book names and range endpoints in the outgoing request as well as the display transcript. Expand citation ordinals and ranges in speech only when the source identity is unambiguous; verify actual endpoint words locally. Keep historical returned speech and its raw diagnostic evidence, and rerender only where the source loss or acoustic error is established.

### Decorative symbols in the consumed TTS payload

Audit the actual outgoing speech strings for remaining decorative Unicode symbols as well as HTML and Markdown, especially icons attached to headings. A short fixed emoji list can miss a church icon and cause a spoken letter after the heading. Preserve legitimate punctuation, names, and section locators, and preserve the written heading and VTT view. Exercise a literal real-heading regression in the payload cleaner; if the glyph has already produced an audible extra sound, repair only the affected fragment, verify its full wording and adjacent joins, and leave identical-looking healthy performances unchanged.

These are current operating requirements under the existing scope, precedence and authorization gates, not historical evidence.

### Overview callout labels are not quotation bodies

Inspect complete source-bound callouts before reusing an overview extractor: omit a decorative label such as `> [!quote] Gems from the Fathers 💎`, but retain the substantive patristic sentence and attribution after stripping its blockquote marker. Keep that quotation in the overview commentary role unless applicable authority routes it separately. Bind exact source hashes and line spans, and test complete written/spoken retention plus the installed VTT extraction round trip before synthesis; deleting the whole callout to satisfy a markup scan loses teaching.

### Do not narrate long tables

Do not narrate long tables. A multi-row comparison, architecture, glossary, reading-map, or guardrail table sounds awkward when read cell by cell. Omit the table itself. If a heading only introduces that table, omit the heading too. Keep substantive prose before or after the table. Do not convert table cells into spoken sentences or a spoken list. A short inline list of real teaching sentences is not a table and may remain. Record the omitted table headings in the run manifest.

### Fresh regeneration and outgoing retained views

Treat an explicit full-narration regeneration request, including regeneration under the latest skills or instructions, as authorization for fresh production, not a request to redeliver existing accepted masters. Existing acceptance is preservation and rollback evidence, not completion of that new request. Derive fresh written/spoken views from current canonical Markdown, not an old transcript or ASR, and exclude pre-request audio/fragments even when their payload hashes match; start an isolated run directory and new cache namespace. Apply the same fresh-take boundary when George explicitly forbids old audio/fragments. Keep selective repair, remix and fresh-transcript-only requests distinct: they do not by themselves authorize replacing every accepted take. A fresh-transcript-only request does not itself forbid otherwise eligible audio reuse. Resume only fragments generated within this authorized fresh run with matching payload receipts. Keep occurrence-specific acceptance receipts bound to their selected take hashes; do not inherit a prior run's lexical exceptions merely because the new take has the same source words or voice. Reconcile later explicit acceptance against the exact newly disclosed takes, because accepting one recording does not waive accuracy for a fresh regeneration. Historical runners and sanitized mix/cast evidence may inform implementation, but old transcripts, ASR and audio cannot supply narration content. Before synthesis, review source coverage, speaker boundaries and every outgoing chunk; exclude URLs, footnote mechanics/comments, verse labels, emojis and reader-only material while preserving meaningful quotations and numeric content. Apply the spoken cleaner to headings and every routed subpart as well as prose; normalize section symbols to spoken words and remove list labels using structural context. Preserve lexical conjunctions at routed boundaries: a standalone narrative frame beginning `and he said` is prose, not a list label. When a printed verse boundary interrupts one grammatical clause, coalesce the continuation into one reviewed retained written/spoken unit before TTS, rather than synthesizing an incomplete take or inserting a mid-clause assembly pause. Preserve every original verse and exact source locator in the speaker ledger, prove the combined words and verse IDs are complete, and supply the same retained view to the sole VTT builder; never edit canonical Scripture to make this work. Genesis 27:44–45, “anger and rage,” is a tested example, not a universal chapter-specific parser. Before synthesis, assert that the normalized ordered concatenation of cleaned subparts equals the cleaned complete source unit; test this independently of the raw-slice reconstruction. Validate the final outgoing payload hashes against the reviewed transcript, because a clean combined script cannot prove that an unclean heading or stale cached subpart was not sent to TTS. Reconcile the staging parser's ordered retained written units with the VTT builder's source view before spending production quota, not after assembly. Compare normalized text and source-unit identities, not counts alone. Resolve differences through one reviewed retention policy; never restore visual-only or teaching material merely to match the builder's unit count, and never weaken VTT coverage to hide an omission. A successful voice preflight establishes route readiness, not complete source coverage. Derive reported preflight voice counts and role labels from the persisted checks, not copied runner messages; chapter-specific runners can retain a stale success count even when the actual cast and checks are correct. Keep an adjacent chapter requested for transcript assessment read-only, even when the preceding chapter is authorized for generation; report transcript existence, provenance and revise-versus-rebuild efficiency before requesting its production approval.
