# Semantic Routing — conserved operational rules

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

## Coverage blocks

Apply the standing adult-meeting lesson convention below when that exact source form and scoped routing govern the target; no redundant reapproval is needed. A request for reading-block dual-voice alone does not recast quotations inside ordinary study commentary. Otherwise retain the physical commentary narrator unless separately routed. Record source-derived quotation boundaries and the applicable convention, not a wording-based character inference; preserve accepted recordings rather than retrofitting them.

- A251–A264: original lines 251–264

<!-- CONSERVED A251-A264 BEGIN -->
### New Testament words-of-Christ voice routing

When George requests a distinct voice for Jesus, do not strip `words-of-christ` spans before routing them. Treat those semantic spans as the authoritative speech boundaries, emit explicit narration/Christ role segments in source order, then remove the HTML while preserving every enclosed word. Do not infer additional Christ speech from commentary, patristic quotations, angelic speech, or repeated phrases that lack the semantic marker.

Do not assume source quotation marks or semantic HTML spans are balanced. For a malformed or unclosed verse, preserve the source exactly, route from the ordered boundaries that actually exist, and fail closed when the observed boundary count differs from the reviewed layout. Add a complete-verse regression fixture for each exceptional layout and require the routed slices to concatenate exactly to the original before synthesis. Keep an embedded quotation with the physical speaker unless the text establishes a genuine performed speaker transition. See `references/direct-dialogue-narrative-frame-segmentation.md`.

Preflight every production voice separately through the same credentials, base URL, language, codec, sample rate, and user agent as the main run. If George asks for a respectful American voice without naming one, `rex` is a proven restrained default, but confirm the current official xAI roster and run a live `/v1/tts` preflight because voice availability can change. A failed voice-list request does not by itself block generation; the production-path TTS request is the real gate.

Verification must require semantic Christ-span count equals generated Christ-role segment count, metadata records both voice IDs and the routing policy, and no `words-of-christ`, `<span`, or internal role tags leak into spoken staging. See `references/new-testament-words-of-christ-grok-voice-routing.md` for the complete staging, filtering, and verification pattern.

### Lesson-wide direct Scripture routing

Adult-meeting lessons may contain clean Markdown without semantic spans or temporary Scripture tags. When George asks for a distinct Scripture voice, route both blockquoted passages and direct biblical quotations embedded inside commentary. Use explicit source-derived quotation boundaries; do not classify every quoted phrase as Scripture because lessons also contain patristic quotations, hypothetical dialogue, and discussion questions. Read back the beginning, a theological midpoint, and the ending, then search the staged transcript for known direct Scripture that still carries the narration role. For the validated dual-voice staging and exact-length music-mix pattern, see `references/dual-voice-grok-lesson-audio-and-pcm-mix.md`.

<!-- CONSERVED A251-A264 END -->

## Source inventory for poetry and cross-chapter readings

Before comparing a producer's routing ledger, derive an independent inventory from frozen canonical source bytes:

1. Resolve study order from the book index, not lexical filename sorting; letter-suffixed studies belong at their indexed position. Capture each reading's complete contiguous Markdown blockquote, exact source-line range, source hash and nearest passage-bearing heading. Keep raw block bytes separate from speech staging so HTML removal cannot conceal a dropped continuation.
2. Inspect all blockquote lines, not only lines beginning `> <sup>`. Poetry wrappers can put a verse marker inside nested spans, while subsequent lines carry words without any marker. One physical line can also contain several verse markers. Scan the entire block and preserve every intervening and trailing word before segmentation.
3. Reconcile printed markers with their parent passage range. A repeated marker at the start of a poetry continuation does not authorize repeating words; an absent individual marker inside a multi-verse range does not authorize dropping words or inventing a spoken number. Record those source shapes explicitly. Physical-line counts, marker counts and unique biblical-verse counts are different quantities; do not label one as another or use numerical agreement as proof of coverage.
4. Resolve chapter context anew from each passage-bearing heading before processing its reading. Do not infer chapter solely from a falling verse number or key a whole study by verse number alone, because a study can cross chapters and reuse the same verse numbers.
5. Preserve the established physical epistle reader through nested quotations unless reviewed source boundaries and scoped casting establish a performed speaker change. Divine first-person wording or a quoted Psalm does not by itself authorize a new character voice. Require ordered raw slices to reconstruct every complete source block exactly, then verify the outgoing spoken words after the separately documented display-markup transformation.

Keep a preliminary line-only inventory explicitly provisional. If fuller inspection reveals omitted continuations, nested markers or duplicated labels, preserve the earlier artifact and write a superseding inventory that states its corrected scope; never carry its totals forward as an exact verse ledger.

