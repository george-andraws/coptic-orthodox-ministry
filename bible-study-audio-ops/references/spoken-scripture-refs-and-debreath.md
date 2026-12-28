# Spoken Scripture references and debreath

Use this on every future Bible-study narration, including overviews, dry dual-voice sessions, and music-bed books. Do not wait for George to re-request it.

## Why

TTS reads `Romans 1:1-5` as the word "colon," which is awkward in Scripture citations. Grok voices, especially Ara, also insert audible inhales at the start of some clips after a pause. George wants the pause length kept and the breath sound removed.

## Spoken Scripture citations

Rewrite citations in the spoken staging text before synthesis. Keep the printed Markdown source unchanged.

| Written form | Spoken form |
|---|---|
| `Romans 3:25` | `Romans 3 verse 25` |
| `Romans 1:1-5` | `Romans 1 verses 1 to 5` |
| `Romans 1:18-3:20` | `Romans 1 verse 18 to 3 verse 20` |
| `Romans 1:18-32:` as a teaching-caution label | `Romans 1 verses 18 to 32.` |

Apply the same pattern to every book name, not only Romans.

Rules:

- Before the verse rules, normalize source-confirmed clock times in the spoken view (for example, `3:00 PM` becomes `3 PM`); preserve the following sentence punctuation and keep the printed time in the note and captions. Test a clock time and a real verse in the same sentence, plus a time at a sentence break. A post-transform scan for colons alone misses errors like `3 verse 00 PM`.
- Convert `chapter:verse-chapter:verse` first, then same-chapter `chapter:verse-verse`, then single `chapter:verse`.
- After those rewrites, turn a leftover label colon after a book-plus-reference into a period.
- Fail staging if `\d+:\d+` remains in spoken text.
- Expand the edition abbreviation `LXX` to `Septuagint` in every final routed spoken payload before synthesis, including parenthetical alternate Psalm numbering. For example, `Psalm 63:9 (LXX 62:10)` becomes `Psalm 63 verse 9 (Septuagint 62 verse 10)`. Preserve both numeric identities and leave the written study unchanged; raw abbreviations can produce invented spoken words. Include this case in the staging audit alongside numbered-book and cross-chapter fixtures.
- Do not strip rhetorical colons in ordinary prose (`apostleship: obedience`) unless George asks; the required fix is Scripture citations.
- Verse numbers inside Scripture *bodies* still stay unspoken. This rule is for spoken *references* and in-prose citations, not for restoring verse labels in the reading itself.
- Never apply a bare leading-number stripper to a reference label: `3 Kingdoms` and `1 Kings` contain book identity, not a verse number. Exercise the final production cleaner with the complete label before synthesis and require that the book numeral survives.
- Do not speak `A reading from Genesis 1:1-5.` Use `A reading from Genesis 1 verses 1 to 5.`

Canonical helper: `scripts/spoken_refs_and_debreath.py` (`unsay_scripture_colons`).

Pitfall (lesson-series staging): `unsay_scripture_colons` also applies a label-colon rule that turns any lead-in such as `saying: ‘Blessed…’` or `avoid: the poor…` into a sentence break (`saying.`), corrupting quotations and lowercase continuations. For lesson prose, apply only the three chapter-verse regexes (`CHAPTER_VERSE_CROSS_RE`, `_RANGE_RE`, `_RE`) and convert a colon before an opening quotation to a comma; keep the label-colon rule for bare citation labels only. Also drop trailing ellipses inside quotations, capitalize the clause after a heading colon, skip a first heading that merely repeats the announced title, and treat a configured inline-Scripture quote already covered by a routed blockquote as a false alarm in the unrouted-quote check. Exercise the helper on the actual source shape before reuse: a broad label-colon rewrite can also turn a quotation lead-in such as `saying: ‘Blessed…’` into an unintended sentence break. If that occurs, use the helper's ordered `CHAPTER_VERSE_CROSS_RE`, `CHAPTER_VERSE_RANGE_RE`, and `CHAPTER_VERSE_RE` substitutions without its broad label pass, then apply only source-qualified label cleanup. Regression-test reference labels, ordinary prose colons and quotation lead-ins separately; inspect final per-voice payloads, not only the combined transcript.

Apply this helper to heading payloads and each voice-routed subpart, not only commentary paragraphs. Preserve chapter-range endpoints before removing numbered-list labels: `Genesis 1–2. Humanity…` must retain both chapter numbers. Identify list numbering from source list structure or anchored list items; a broad `number + period + capital` regex also matches a valid reference ending a sentence and can silently delete its endpoint. Regression-test chapter ranges ending a sentence, numbered biblical books, cross-chapter verse ranges, and actual numbered-list labels separately. Convert section notation such as `§§3–5` to `sections 3 to 5` in the spoken view rather than letting the model interpret symbols. Compare numeric identities after normalization, not merely token similarity, because losing one endpoint changes the citation.

## Other punctuation and saint-name pronunciation

In all spoken staging, not only Scripture citations, distinguish display typography from speech. `St` or `St.` immediately before a saint's name is `Saint` (not “state”), including `St Cyril`, `St John`, and `St Athanasius`. Chapter ranges without verse colons such as `John 13-19` become `John 13 to 19`; do not pronounce the dash. For Greek lexical entries such as `μαρτυρέω (martyreō, bear witness) and γράφω (graphō, write):`, stage a readable phrase such as `martyreō, bear witness, and graphō, write.`, without speaking “parenthesis” or “colon.” Use the romanization as a pronunciation cue and preserve Greek letters and punctuation in the printed study. Scan the full staging transcript for these forms and independently transcribe affected audio chunks before publication. Clean staging alone cannot prove the TTS did not speak a punctuation name.

## Markdown footnotes are not spoken

Reader-facing studies may attach citations directly to meaningful prose or a patristic quotation, for example `... because of the promise of God."[^irenaeus-abraham-faith-intro]`. Keep the quotation and narrative sentence in the spoken script; remove the entire inline footnote marker, including its `[^`, identifier, and closing `]`, **before** paragraph coalescing, chunking, or voice routing. Exclude footnote definitions (`[^id]: ...`), continuation lines, citation-only blocks, source lists, and URLs from audio entirely. Do not merely remove `[` and `]`: that leaves an identifier that TTS may say as “caret Irenaeus Abraham faith intro.” Do not remove all square brackets indiscriminately: Scripture, useful editorial words, and ordinary Markdown links need their own safe handling. Preserve footnotes and citations in the printed guide; this is an audio-only transformation.

Stage-audit gate: scan the **final payload actually sent to TTS** across every routed voice and chunk for raw `[^...]`, definition lines, leading `^` citation IDs, and spoken spellings such as `caret`/`carat` plus a source identifier. Reject on any residue, and use a regression fixture based on the Genesis general introduction Irenaeus example plus an ordinary footnoted prose sentence. After rendering, listen to or transcribe the affected clips and check that the sentence remains complete but neither the marker nor the footnote body was spoken. A clean script does not prove a previously published MP3 is clean.

## Reader-only symbols and comments

Remove HTML/Markdown comments and decorative emojis from spoken staging before coalescing/chunking; comments and symbols can leak as literal speech or disrupt segmentation. Preserve the meaningful surrounding words, Scripture book numerals and in-prose numeric references. Check every final routed payload, not just the combined transcript, for comment delimiters, URLs, citation residue, verse labels and decorative symbols. Do not blanket-delete bracketed prose or all numbers to satisfy the scan.

## Mentioned words and spoken quotations

In the printed guide, quote terms when speaking *about the words themselves*: `Language insight: “witness”, “right”, and “children of God”`. Carry the distinction into spoken staging with clear phrasing and natural pauses, but do not make the TTS say “open quote,” “close quote,” or other punctuation names. Review the affected audio; typography alone cannot establish how it was spoken.

## Fragment-repair acceptance

- Treat bracketed editorial Scripture words as meaningful prose, not performance instructions. Strip only their editorial square brackets in the actual TTS payload and preserve the words: `[the servant]` becomes `the servant`. Some TTS voices silently omit unknown bracketed spans; verify affected fragments with STT before assembly. Keep written brackets in the source and VTT.
- For ambiguous archaic words, prefer a bounded correction of the affected fragment using supported, balanced emphasis on the exact word. Never alias material substitutions (`smote`/`smoked`, `wilt`/`will`, `ye`/`he`, `no`/`neither`) merely to pass STT. Independently transcribe the same fragment and bind adjudication to its current SHA-256.
- Use narrow pronunciation cues for technical terms only in spoken staging; keep source and VTT wording unchanged. Document equivalence explicitly, and test that a genuinely different term remains rejected. Numeric word/digit and hyphenated-range normalization may fix recognizer formatting differences, but must not accept a missing Scripture book numeral.
- Before selective resynthesis, snapshot all current fragment hashes. After reassembly, assert the changed speech-index set equals the authorized repair set, every other speech/pause fragment is hash-identical, and the existing external control snapshot still matches. Record unique repaired fragments separately from synthesis attempts.

## No breath tags

Do not send `[breath]`, `[sigh]`, or similar mouth-sound tags in production TTS text. Pauses belong in the pause plan as real silence files, not as performed inhales.

## Debreath after synthesis

Apply only approved role-scoped breathing treatment before assembly; no all-role automatic pass. RMS/duration detection proposes ranges, not edits. Corroborate each exact half-open PCM interval against full-word/sentence context, syllable onsets/decays and waveform evidence before authorized attenuation or equal-length silencing. Preserve ambiguous /s/, /sh/ and /h/ onsets and approved Scripture-character breaths unchanged. A classifier or exact ASR alone authorizes neither editing nor retakes.

Leave `_silence_*` files, frame counts and approved pauses unchanged. Prove unchanged PCM outside the authorized ranges and verify the complete processed unit and actual contextual joins under `references/workflow-repair-stt.md` → "Speech-safe sentence-boundary breath attenuation". Do not gate trailing decay or stack extra silence.

`scripts/spoken_refs_and_debreath.py` supplies heuristic `debreath_samples` / `debreath_mp3` transforms, not safe-range or authorization proof; do not apply them automatically to every fragment. Measured 2026-11-29 on 328 Grok fragments: onset sat at 100 to 220 ms, the helper would have zeroed a quiet lead in about 15% of fragments, and the longest leads were soft /s/, /f/, /sh/ starts (zero-crossing rate 0.4 to 0.65, centroid 6 to 8 kHz), not inhales. Silence a lead only when a true gap (about 40 ms near digital silence) separates it from the word; otherwise leave it and report zero changes.

## Verification

- Spoken staging/plain text has no `\d+:\d+`.
- STT of a citation sample must not contain the word `colon`. Accept forms such as `Romans 1, verses 1-5`.
- Pause counts still match the manifest.
- Dry masters remain byte-identical to narration-only after reassembly.
- Report how many fragments were debreath-changed.
