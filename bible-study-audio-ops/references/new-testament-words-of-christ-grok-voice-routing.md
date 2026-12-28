# New Testament words-of-Christ voice routing with Grok TTS

Use this pattern when a finalized New Testament guide contains semantic `<span class="words-of-christ">...</span>` markup and George asks for a distinct voice for Jesus.

## Voice policy

- Treat the semantic spans as the authoritative routing boundary. Do not infer additional words of Jesus from commentary, patristic quotations, angelic speech, apostolic questions, or repeated phrases.
- Preserve every enclosed word while removing the HTML from the final staged script.
- Use the ordinary narration voice for text outside the spans, including the narrative frame inside a Scripture block.
- When George requests a respectful American voice and does not name one, `rex` is a proven default: xAI describes it as “Confident and clear.” It produced successful live `/v1/tts` audio in July 2026. Re-check the current official xAI voice roster before relying on this default because the roster can change.
- Avoid theatrical delivery merely because the speech is Christ's. Distinction, clarity, calmness, and reverence matter more than exaggerated authority.

## Preflight

Preflight every production voice through the same resolved credentials, base URL, codec, sample rate, language, and Hermes xAI user agent used for the real run. For a two-voice guide, require non-empty audio from both the narration voice and the Christ voice before generating the guide.

The authenticated `GET /v1/tts/voices` endpoint may be less dependable than the documented public roster or direct TTS generation. If voice-list discovery is rejected, inspect the official xAI Voice Overview table and then validate the selected voice with a short live `/v1/tts` request. The production-path TTS preflight, not a successful list request, is the entitlement and availability gate.

## Staging and segmentation

1. Parse each Scripture block while the semantic spans are still present.
2. Emit explicit role segments such as `[normal]...[/normal]` and `[christ]...[/christ]`.
3. Remove verse markers, Markdown, URLs, footnotes, emojis, and residual HTML after role boundaries are captured.
4. Preserve source order exactly. A verse may legitimately switch normal → Christ → normal → Christ.
5. Do not merge across role boundaries. Short fragments can occur when the source markup isolates a word or clause; preserve fidelity unless the source itself is corrected.
6. Count semantic Christ spans during staging and require the generated Christ-role count to match.

## Guide-content filtering

For a complete study-guide narration, retain the substantive guide through Spiritual Fruit, but remove:

- Teaching Notes and terminal source/citation sections;
- embedded images and captions;
- visual-only iconography or map sections;
- URLs, footnote references, and reader-only markup.

Do not remove surrounding theology merely because a nearby image was omitted.

## Required verification

In addition to the standard Bible-study audio checks, require:

- zero `words-of-christ`, `<span`, or role-tag leakage in the spoken script;
- semantic Christ-span count equals generated Christ-voice segment count;
- metadata records both voice IDs and the voice-routing policy;
- final and narration-only files are non-empty and have different hashes;
- final duration exceeds narration-only duration by about two seconds when the standard music pre-roll is used;
- source frontmatter contains exactly one `audio:` key with verified `duration`, empty `transcript` when no transcript is published, and empty `spotify`.

## Proven example

Acts 1:1–11 used `ara` for narration and `rex` for five explicit words-of-Christ spans. The generated metadata recorded five Christ segments, the Still Waters bed, and an exact 2.0-second final/narration duration delta. This is a pattern, not a requirement to reuse the same voices for every book.
