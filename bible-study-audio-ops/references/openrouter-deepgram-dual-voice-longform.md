# OpenRouter Deepgram dual-voice longform production

Validated on 2026-08-18 while regenerating a current Orthodox Bible-study guide with Deepgram Flux through OpenRouter.

## Scope

Use when George explicitly selects Deepgram voices for a full Bible-study session, especially a female commentary narrator plus a distinct Scripture narrator, and requests a dry/no-music master.

## Production pattern

1. Confirm the canonical Markdown is the latest revised source. If an existing MP3 predates that source, label it stale and back up its full production triple before replacement.
2. Stage by semantic role:
   - commentary, headings, transitions, prayers, and patristic commentary/quotations → commentary narrator;
   - blockquoted biblical passages and clearly source-bounded direct Scripture quotations → Scripture narrator;
   - do not route every quotation to Scripture merely because it is quoted;
   - strip spoken verse labels only inside Scripture segments;
   - omit listener-invisible visuals, tables, teaching notes, sources, and diagram markup.
3. Preflight every selected voice through the exact production route.
4. Respect provider payload limits. Split oversized text at paragraph/sentence boundaries, cache each role/chunk separately, and resume from valid cached fragments rather than restarting a long run.
5. Honor the response content. OpenRouter Deepgram may return raw 24 kHz mono PCM; some responses may include a RIFF/WAV header. Detect/validate the payload before conversion instead of assuming requested MP3. Reject implausibly short/truncated chunks and regenerate only those chunks.
5b. **Loudness/register gate (required).** Flux is conversation-native. OpenRouter `/audio/speech` sends each paragraph as an isolated turn with no cross-turn state, so the same voice can sample a whisper or a different energy on the next request. After each commentary chunk, measure `volumedetect` mean/max. Establish a session baseline from the first two successful narrator takes (Malachi 4: good Sienna was about −22 dB mean / −2 dB max; the whisper take was −29.3 / −5.2). Reject and regenerate any chunk whose mean is more than about 5 dB quieter than that baseline, or whose max is more than about 3 dB quieter. Do not “fix” a whisper with makeup gain; the timbre is wrong, not just the level. One regeneration of the same text is usually enough. Also gate very short isolated headings, which can land quiet for the same reason.
6. Assemble real heading/paragraph pauses. For an explicit dry/no-music request, the final and narration-only MP3 may intentionally be byte-identical.
7. Write the canonical triple beside the source: final MP3, narration-only MP3, and TTS metadata. Record provider/model, exact voices, role counts, script hash, duration, and `mix_mode: dry_no_music` (or equivalent).
8. Patch exactly one frontmatter `audio:` block and record the verified duration.

## Dry verification branch

For `dry_no_music`:

- require both MP3s to exist, decode, and have the same verified duration;
- identical hashes are valid and should be recorded honestly;
- metadata must explicitly say that no music/mix was applied;
- do not force `mix_applied: true`, `final_differs_from_narration: true`, or a two-second duration delta;
- still run beginning/middle/end STT spot checks and inspect at least one full Scripture chunk;
- treat STT as a semantic/error detector, not proof of exact spelling for archaic names or translations.

For a music-bed production, retain the normal differing-hash, mix-applied, and pre-roll checks.

## Fish role continuity when mixed into this pipeline

If a Fish voice is used for a recurring identity (the Lord God, a cloned narrator), do not generate later lines as independent default-voice calls. Lock them to the first accepted take with the OpenRouter instant-clone `references` payload. Details: `references/openrouter-fish-deepgram-tts-auditions.md`.

## Publication state

Local canonical regeneration does not update an existing Google Drive/site link. Mark the remote link stale until the new MP3 is actually uploaded and verified. Do not imply that a vault write refreshed the published object.
