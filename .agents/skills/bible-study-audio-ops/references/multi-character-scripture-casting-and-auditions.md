# Multi-character Scripture casting and auditions

Use this pattern when George wants Bible-study audio in which direct Scripture dialogue has distinct voices.

## Goal

Make speakers audibly recognizable without turning Scripture into a radio drama. Character distinction should come mainly from voice timbre, pacing, and restrained delivery, not effects or exaggerated acting.

## Workflow

1. **Confirm the exact canonical sessions.** Read the canonical book index and source notes rather than inferring session boundaries from filenames alone.
2. **Inventory speaking roles across the requested horizon.** For each session, separate:
   - study narrator;
   - Scripture narrator or evangelist;
   - direct-speaking named characters;
   - direct-speaking groups;
   - present-but-silent characters.
3. **Do not invent speakers.** Do not assign voices to silent figures. Keep a divine message quoted inside a human witness's testimony in that witness's voice unless the source itself presents a direct divine speaker and George explicitly approves how to handle it.
4. **Define a restrained casting brief before choosing IDs.** For each role, record accent, warmth, age impression, authority, tempo, emotional restraint, and exclusions such as “not theatrical” or “not shouting.”
5. **Use a three-layer audiobook structure:**
   - study narration;
   - Scripture narration/evangelist;
   - character voices only for direct dialogue.
6. **Freeze the explicitly requested audition horizon and alternatives.** Default to voices needed for the first production session when George has not requested a broader listening set. An explicit whole-remainder or all-candidates sample request overrides that default: persist every requested role/variant and audition the authorized slate, retaining later choices as candidates rather than production approvals.
7. **Use representative source excerpts.** Compare candidate voices on identical canonical dialogue for the role, long enough to reveal pacing and tone. Derive the spoken excerpt from current Markdown, removing verse-label mechanics and formatting without changing the words. For source-membership checks, normalize blockquote prefixes, HTML verse superscripts and whitespace on both sides; test the cleaned spoken text, not a payload containing provider performance tags.
8. **Preflight every audition voice through the production endpoint.** Use the same credentials, language, codec, sample rate, and output format planned for production. Resolve a requested locked voice from the current scoped registry before choosing IDs. For elongated consonants or other special delivery, use only provider-supported controls and preserve canonical spelling; phrase-level slowing is an experiment, not proof of consonant-level control.
9. **Verify each sample before delivery.** Require a non-empty file, positive duration, readable codec/rate/channel metadata, recorded hash and speech-to-text comparison against the clean excerpt. When extracting FFmpeg `loudnorm` measurements from stderr, isolate the JSON object with `json.JSONDecoder().raw_decode(stderr[stderr.rfind('{'):])`; trailing FFmpeg diagnostics can make `json.loads()` reject an otherwise valid measurement. Preserve successful HTTP/audio receipts independently of a later measurement-parser error, because that error is not synthesis failure. Check that performance tags were not spoken. Inspect individual word disagreements even when aggregate similarity passes: possessives, plural endings and archaic verb endings can be ASR ambiguity or a real pronunciation defect. Report unresolved listening questions rather than calling similarity alone an accuracy or performance guarantee. Hash-check delivery copies against canonical samples and deliver individually labeled inline MEDIA players.
   For age-characterization variants, add a separate source-blind audio-model pass after decode and transcription. Attach the complete sample without the target age, voice name, expected wording or requested accent; ask for perceived age range/confidence, audible age cues, restraint, sighs, laughter and restarts. Bind the raw assessment to the final audio hash. Treat inferred age as qualitative evidence rather than an exact measurement, and report a missed age effect separately from passing lexical checks. A recognizer's familiar-name spelling does not establish source-name pronunciation; preserve any unresolved acoustic question.
10. **Resume verification without repeating successful synthesis.** If synthesis completed but downstream verification failed, inventory the expected sample set and validate its source/payload provenance before retrying only the failed verification stage. Keep synthesis and verification separately runnable, and write a manifest binding source, role, provider/voice, clean text, payload, audio hashes and verification evidence. Persist each sample's hash, decode result and whole-clip transcription immediately after that stage completes, before starting the next sample; an end-of-loop write loses completed evidence on timeout. Resume only missing hash-bound checks with the same recognizer settings. Select the primary local recognizer once for the short audition slate rather than restarting the whole slate with a larger model; reserve another model for source-mapped exception clips. Do not rerun a synthesis-first script merely to recover a missing final manifest, because that spends quota and replaces takes unnecessarily. A forbidden-old-audio request still permits verification of takes generated within the current authorized fresh run, not pre-request recordings.
11. **Close a partial audition run with an honest, recoverable listening set.** Reconcile the complete requested manifest into available and unavailable items; keep unavailable paths/audio hashes null. Report generated, mechanically checked, whole-clip-transcribed, source-blind-reviewed and user-selected counts separately, because these stages overlap rather than forming additive totals. Older comparison clips do not complete the revised slate. Preserve frozen sources/payloads, selected audio, raw sanitized provider/review receipts, holds and resumable runner state in durable project storage before scratch expiry; exclude unfinished work from completion cleanup. On a genuine quota/account block, deliver verified available previews with unresolved lexical and performance holds beside the affected players, list every missing alternative and state the exact recovery requirement without launching automatic retries.
12. **Package every requested available comparison reproducibly.** Give each physical take a stable sample ID and label earlier, revised-attempt and previously approved identity evidence separately; an approved earlier passage does not demonstrate a new age/accent direction or a different same-title historical person. Create no-space inline-player copies and assert byte identity. For a downloadable ZIP, use relative audio paths in the manifest and notes, check every note link against archive members, run `zipfile.ZipFile.testzip()`, and hash each archived MP3 against its source; merely including an unmodified vault note can ship broken private-path links. Derive delivered totals and role coverage programmatically from that same listening slate.
13. **Wait for explicit approval before generating the full session.** Record approved voice IDs and delivery notes in the cast map and production metadata. Audition approval is not chapter production, VTT or publication approval.

## Offline whole-book review galleries

- Match role IDs explicitly when constructing casting directions. A prefix such as `pharaoh_*` includes advisers as well as kings; never let it transfer a king's lock, ancestry, accent or coercive acting to advisers. Assert each role's identity/status/style before synthesis.
- Prefer one self-contained offline HTML with hash-verified embedded audio, static readable role evidence, local decisions, exact sample/model/voice/hash exports, and a visible manual fallback. Browser decisions request locks; they do not apply the registry.
- Exercise actual `play()` and advancing `currentTime` for every native player, not only metadata. Verify one-player-at-a-time and pause-all, save/reload/export, storage and clipboard denial, JavaScript-off content, and mobile overflow. Mechanical playback is not human listening approval.
- Preserve rejected takes and receipts separately during targeted corrections. Distinguish all generated takes from current gallery auditions; document standard-API exceptions rather than misreporting them as Batch results.

## Presentation policy

- Recommend intro/outro music only unless George asks otherwise.
- Do not put continuous music under Scripture by default.
- Avoid environmental effects, crowd beds, and theatrical processing.
- A speaking group may use one representative ensemble voice unless the text distinguishes individual members.
- Keep the voice of Christ calm and authoritative, never booming or performative.
- Keep prophetic voices firm and ascetic without shouting.
- Treat expanded-provider roster choices as provisional until a live audition succeeds; public voice descriptions are research inputs, not approval evidence.

## Historical Gospel of John production cast and delivery

The following bindings document the historical Sessions 1–11 edition, not defaults for future John sessions. Resolve the current registry's exact effective scope before use; later explicitly approved sessions may use a different cast. Preserve these historical identities during selective repair:

- **Study commentary:** Gemini 3.1 Flash TTS through OpenRouter, Kore, assembled with pitch-preserving `1.1x` tempo in every session.
- **Scripture narrator / St. John the Evangelist:** OpenAI Cedar at `1.0x`.
- **St. John the Baptist:** OpenAI Ash at `1.0x`.
- **Jerusalem delegation / speaking group:** Grok Sal through xAI OAuth at `1.0x`.
- **Verse numbers:** visible in canonical Markdown, never announced as `Verse N` in Scripture or direct-dialogue audio.
- **Music and effects:** none for the current John production.

Preserve Kore's approved 1.1x assembled pace within that historical edition during selective repair. Do not extend it to later sessions without scoped approval. Preserve Scripture and character pace unless separately approved.

## John 1–2 reference case

For the first five Gospel of John studies, the role inventory was:

1. **John 1:1–18:** Scripture narrator/St. John Evangelist; St. John the Baptist.
2. **John 1:19–34:** Scripture narrator; St. John the Baptist; Jerusalem delegation. The message quoted in John 1:33 remains inside the Baptist's testimony rather than receiving an invented dramatized “voice of God.”
3. **John 1:35–51:** Scripture narrator; St. John the Baptist; Jesus; Andrew and the unnamed disciple together; Andrew; Philip; Nathanael. Simon Peter is present but silent.
4. **John 2:1–12:** Scripture narrator; St. Mary; Jesus; master of the feast. Servants and bridegroom are silent.
5. **John 2:13–25:** Scripture narrator; Jesus; temple authorities. Sellers, money changers, and disciples are silent.

The historical Grok-only first-session audition slate used:

- **Ara:** study narrator, warm natural American delivery;
- **Sal:** Scripture narrator/St. John Evangelist, soft warm American male delivery;
- **Leo:** St. John the Baptist, firm prophetic delivery without shouting.

Those three are retained only as audition history and are superseded by the approved cross-provider production cast above. Later principal candidates were Rex for Jesus and Eve for St. Mary, with supporting voices left provisional pending live auditions. This is a casting precedent, not a permanent provider-roster guarantee.

## Failure boundary

If the live TTS preflight fails because of account entitlement, credits, or spending limits, preserve the cast plan and audition manifest, generate no substitutes, and stop. Resume the same audition slate only after the production path succeeds. Do not describe failed samples as generated or approved.