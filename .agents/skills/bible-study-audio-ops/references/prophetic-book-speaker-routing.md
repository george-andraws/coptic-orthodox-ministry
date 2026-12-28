# Prophetic-book speaker routing

Use this reference when a character-cast TTS retrofit assigns a prophet as the principal Scripture voice and a distinct voice to the Lord.

## Core distinction

A prophet can be both the literary carrier of the book and an explicitly quoted character. For Isaiah, George approved Isaiah/Leo as the default voice for prophetic proclamation. Treating Isaiah only as text following formulas such as “Then said I” produces an obviously underrepresented lead voice. The generic Scripture narrator belongs only to true narrative frames or other explicitly approved material.

When a prophetic book is written as a first-person vision or memoir, the prophet's approved voice owns that first-person literary narration, not merely the prophet's quoted replies. This includes clauses such as `I saw`, `I heard`, `I looked`, `the word came to me`, `he said to me`, and action reports performed or perceived by the prophet. A neutral Scripture voice is reserved for genuinely editorial, third-person, or otherwise non-prophetic framing. Apply this distinction before synthesis and add fixtures for both first-person prophet narration and true neutral framing; do not wait for a listener to notice that the narrator and prophet have been split into two identities.

Do not generalize Isaiah's exact cast to another prophetic book without approval. Generalize the routing method.

## Stateful divine-speech routing

Direct divine speech is a span, not merely an attribution line.

1. Parse Scripture at clause granularity while retaining verse, paragraph, and chapter context. Verse-level routing alone cannot represent an attribution and its utterance inside one verse.
2. Detect a source-supported opening formula, including forms such as “the Lord said,” “thus saith the Lord,” or “the word of the Lord came.”
3. Parse nested messenger formulas from the outside inward. Keep the complete carrier frame with the prophet or named messenger through the last reporting verb and attribution punctuation. Switch to the Lord only at the first word of the actual divine message.
4. Carry `lord` state across subsequent clauses, verses, and paragraphs while first-person divine discourse continues.
5. Close that state only at a source-supported transition: narrator resumes, prophet answers in his own person, another named speaker begins, or the quoted oracle clearly ends.
6. Do not infer a nested voice merely from an embedded formula. A prophet delivering `Thus saith the Lord` remains the carrier until the message starts; an antagonist saying `Thus says the king` remains the antagonist unless the production explicitly performs the quoted king and the source boundary is clear.
7. Treat terminal attributions separately from opening frames. When divine words end with a reporting formula such as `saith the Lord`, keep the utterance with the Lord and render the terminal formula with the prophet; the formula identifies the source but is not itself the Lord's spoken message.
8. Route named-human speech by syntax, not by addressee or embedded title. Isaiah narrates `Hezekiah prayed ... saying`; Hezekiah voices the prayer. A messenger or antagonist voices an explicit command even when it contains `Lord`, `king`, or another title.
9. Apply exact, source-reviewed ledger entries before generic formula or first-person heuristics. Broad leading-formula rules can consume nested human dialogue, while `I`, `my`, and `me` occur in prophetic, communal, servant, and divine speech.
10. Leave genuinely ambiguous boundaries with the prophet or Scripture narrator until reviewed. Do not maximize Lord counts for their own sake.

## Cross-reference and review gate

“Exact” attribution requires more than regexes and role totals.

- Compare opening and closing boundaries against the canonical biblical text used by the project.
- Consult the guide's own speaker attribution and, where ambiguity remains, a reliable translation layout or textual commentary.
- Produce a review ledger listing each Lord speech run with chapter/verse start, chapter/verse end, opening cue, closing cue, and reviewer status.
- Manually inspect every boundary verse, plus samples from the middle of long runs.
- Flag disputed or multi-voice passages rather than silently guessing.

## Regression fixtures

Tests should cover:

- attribution and speech on the same verse;
- speech continuing for several verses after one opening formula;
- chapter or paragraph continuation without a repeated formula;
- prophet response that ends divine speech;
- narrative resumption;
- another human speaker taking over;
- nested quotations;
- poetic first-person language that resembles divine speech but is not;
- every verse-label serialization used by the source, including HTML superscripts and visible `chapter:verse` prefixes near role tags. Feed fixtures through the same raw-text normalization path as production; a hand-normalized fixture can pass while real guide lines never match.

## Safe production sequence

1. Snapshot the existing canonical audio triples and hash every control artifact.
2. Derive the exact requested session set from the live source folder; record expected count and stems before delegating audits.
3. Build one machine-actionable boundary ledger per source with exact opening text, exact closing text, carrier frame, utterance role, continuation/closure cue, uncertainty, and current staging mismatch. Merge and count the ledgers programmatically; do not rely on truncated subagent summaries.
4. Resolve every timeout or missing ledger before implementation. Re-run only the missing partition with a smaller local-only scope rather than silently continuing with incomplete coverage.
5. Convert reviewed ledger entries into deterministic routing overrides and regression fixtures. Put exact ledger overrides ahead of generic formula handling, and keep source text byte-identical apart from internal role markup.
6. Snapshot the prior staging, manifest, and canonical artifact hashes before running any prepare command that overwrites them. A comparison path that the prepare step rewrites is not a baseline and can falsely report zero changed sections.
7. Normalize only the matching view of each line before applying ledger prefixes: strip every supported verse-label representation, including HTML superscripts and visible `chapter:verse` labels, but preserve the original synthesis text. Exercise real raw guide lines through this function in regression tests.
8. Build corrected staging and manifest without publishing. Run routing tests, balanced-marker checks, leakage checks, and a diff that proves every ledger correction appears in staging. Inspect per-role counts per guide; unexpected zeros or sharp changes are triage signals, not acceptance evidence.
9. Compute changed-section scope from the immutable old snapshot and new manifest using normalized spoken text, role/voice, provider settings, and segment boundaries. Report changed segment count, word count, and estimated duration before synthesis.
10. Reuse only fragments whose complete content-addressed identity is unchanged. Regenerate changed fragments, then reassemble each affected guide with the established high-quality encode/mix path; never concatenate incompatible MP3 bitstreams by position.
11. Render replacements into a quarantine output root while the canonical triples remain intact. If a shared parser, normalizer, or routing helper changes after any render begins, invalidate that replacement set and rerender the entire requested corpus from newly prepared staging; a spot rerender cannot prove that other guides were unaffected by the same systemic bug.
12. Verify all final, narration-only, and metadata artifacts; reconcile manifest role counts; run beginning/middle/end STT on every final MP3 and targeted STT across every changed boundary. Prove untouched controls remain hash-identical.
13. Replace published audio only after the whole requested corpus passes. A completed audit, passing routing tests, or launched render is a progress milestone, not completion of an audio-update request.

Role totals establish structural plausibility but never exact attribution. The boundary ledger and textual cross-reference remain the acceptance gate before claiming exactness or replacing published files.

A staging leakage check must not mistake legitimate closing role syntax such as `[/voice]` for an image marker beginning with `![`. Test leakage regexes against representative staged role tags.