# Support Index — conserved operational rules

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

## Coverage blocks

- A381–A406: original lines 381–406

<!-- CONSERVED A381-A406 BEGIN -->
## Support files

- `references/narration-webvtt.md` — sentence-timed WebVTT beside every new or regenerated final MP3; missing `.vtt` on older narration is transcript backfill pending, not a regeneration or stale trigger.
- `scripts/make_narration_vtt.py` — build and fail-closed verify that VTT. Tests: `scripts/test_make_narration_vtt.py`.
- `references/spoken-scripture-refs-and-debreath.md` — rewrite spoken Scripture citations so TTS cannot say "colon", omit breath/sigh tags, and replace leading audible inhales with equal-length silence before assembly.
- `scripts/spoken_refs_and_debreath.py` — canonical `unsay_scripture_colons` and `debreath_mp3` helpers for every future narration pipeline.
- `references/published-corpus-missing-audio-audit.md` — distinguish literal audio-less pages from current studies and diagnose a single missing narration across canonical artifacts, generated content, deployed objects, live UI, and tracker bookkeeping before regenerating.
- `references/old-testament-character-cast-retrofit.md` — selectively retrofit approved character voices into an existing Old Testament corpus while preserving unchanged narration, routing only explicit direct speech, partitioning parallel runners safely, reconciling metadata/manifest counts, and verifying every final file plus every routed fragment.
- `references/prophetic-book-speaker-routing.md` — make an approved prophet voice the principal proclamation voice, route continuing divine-speech spans with stateful verse-level attribution, cross-reference every speech boundary, and keep corrected renders unpublished until corpus verification passes.
- `references/reverent-spoken-word-sound-design-and-mastering.md` — research-backed podcast/audiobook mastering baseline for reverent Bible study: mono/stereo choice, LUFS/true peak, dynamics, Scripture-first music policy, silence/fades, ambience risks, accessibility, licensing, three restrained treatments, and a fair 75-second A/B/C pilot scorecard.
- `references/selective-audio-revision-verse-labels-and-pacing.md` — revise only named sessions/roles, suppress spoken Scripture verse labels without altering commentary, apply pitch-preserving role-specific tempo changes, regenerate only text-dependent chunks, and prove control sessions remained hash-identical.
- `references/multi-character-scripture-casting-and-auditions.md` — inventory direct-speaking roles across canonical sessions, design restrained audiobook casting, audition only the first production session, and require explicit approval before full generation; includes the Gospel of John 1–2 reference case.
- `references/voice-cast-registry-discipline.md` — reconcile registry approval scope, actual production metadata, canonical session order, and passage-specific speaking roles; format cast reports and preserve candidate/auditioned/locked/historical-only states.
- `references/xai-oauth-openrouter-gemini-cast-auditions.md` — compare role-matched Grok OAuth and OpenRouter Gemini auditions, enforce strict provider-route checks, convert Gemini raw PCM correctly, verify transcripts/style-tag handling, and capture exact per-generation costs.
- `references/grok-tts-preflight-and-credit-gate.md` — short live `/v1/tts` entitlement/credit gate before long preparation or batch work; preserves resumable staging and prevents unapproved provider substitution after account-limit responses.
- `references/grok-supergrok-tts-entitlement-and-voice-roster.md` — separate SuperGrok subscription quota from API-key billing, discover the account-specific built-in roster safely, preserve sanitized entitlement evidence, and apply restrained Gospel-character casting and speech tags.
- `references/openai-longform-tts-fallback.md` — validated explicit fallback from blocked Grok/xAI to chunked OpenAI narration, real-silence insertion, safe MP3 joining, STT spot checks, and verified delivery.
- `references/openai-api-vs-chatgpt-voice-tts-rights-and-billing.md` — distinguish API Speech from non-commercial ChatGPT Voice output; classify the live API-key/gateway/OAuth route without exposing secrets; run bounded cross-model auditions with full-take STT and repeated-tail detection; verify separate API billing, unsupported Batch/caching assumptions, custom-voice consent, disclosure, and account-level rights before distributed production.
- `references/split-chapter-grok-psalms-tts-audio.md` — captured Genesis 16/17 precedent for split-chapter active-source filtering, Python regex quoting, and long-running Grok monitoring.
- `references/stale-audio-policy-regeneration.md` — captured Letter of Jeremiah precedent for regenerating present-but-stale audio when existing artifacts do not satisfy current Grok/Psalms bed, pause, hash, and 2-second pre-roll policy.
- `references/parallel-grok-batch-and-watcher-pattern.md` — safely accelerate large Grok/Psalms batches with non-overlapping runners, artifact-triple progress monitoring, zombie-aware liveness checks, and a single automatic final verifier.
- `references/joshua-bed-grok-audio-for-book-batches.md` — captured Numbers precedent for using the approved Joshua bed assets, staging pause policies, suppressing listener-invisible visual material, safely using a late-subset helper runner, and verifying full-book Grok/xAI audio triples.
- `references/kings-chronicles-overview-grok-joshua-audio.md` — captured Kings/Chronicles overview-audio precedent: re-scan exact active stems across root/`Audio/`/`audio/`, distinguish overview targets from session counts, preserve each book's output-folder convention, and verify Joshua-bed Grok audio before patching frontmatter.
- `references/new-testament-words-of-christ-grok-voice-routing.md` — route semantic words-of-Christ spans to a distinct Grok voice, preflight every production voice, use Rex as a verified respectful American default when appropriate, and verify exact role coverage without HTML leakage.
- `references/dual-voice-grok-lesson-audio-and-pcm-mix.md` — route direct Scripture in clean adult-lesson Markdown to a British male voice, assemble real pauses, avoid MP3 concat timestamp errors, and produce an exact two-second Psalms-bed pre-roll through finite PCM masters.
- `references/john-sessions-9-11-dry-production-verification-2026-09-04.md` — validated resumable mixed-provider batch and deterministic verification pattern for John Sessions 9–11, including manifest/status reconciliation, metadata/hash/frontmatter checks, exact semantic-role coverage, and nine local STT spot checks.
<!-- CONSERVED A381-A406 END -->

