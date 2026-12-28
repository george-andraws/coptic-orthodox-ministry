# Multi-provider cast auditions: xAI OAuth and OpenRouter Gemini TTS

Use this reference when comparing Grok/xAI and Gemini voices for a multi-character Bible-study audiobook before production.

**Current Gemini-only transport override:** MUST-LOAD `references/gemini-direct-tts-and-batch.md`. Future Gemini TTS goes directly through the validated Google AI Studio key, preserving the approved exact model and voice. Prefer real Batch for suitable non-urgent production; historical OpenRouter sections below document past behavior, not the current default or fallback authorization. Preserve xAI and every non-Gemini route. Model-specific 3.8 structured styles supersede legacy tag examples only for 3.8; this is not permission to upgrade existing 3.1 casts.

## Core comparison rule

Use the same role-specific excerpts for every provider:

- study narrator: representative commentary prose;
- evangelist/Scripture narrator: a complete Scripture paragraph;
- direct-speaking character: a short line that exposes timbre and conviction.

Keep each provider/voice/role in a separate file. Approve the **voice-role pairing**, not merely the provider.

## Strict xAI OAuth verification

A successful model call and a successful TTS call are separate gates.

1. Run an explicit Grok sentinel through provider `xai-oauth`.
2. Resolve TTS credentials with `tools.xai_http.resolve_xai_http_credentials()`.
3. Require `provider == "xai-oauth"`; stop if it resolves to `xai`, because that is API-key fallback.
4. Send a minimal `/v1/tts` preflight through the resolved base URL and bearer without printing either credential or authorization header.
5. After successful preflight, generate the requested voices with the same endpoint, language, codec, sample rate, and bit rate.
6. Run a second explicit `xai-oauth` Grok sentinel after TTS. This proves the media request did not quarantine or break the shared OAuth pool.
7. Record only safe evidence: selected provider name, HTTP status, content type, output size/duration, hashes, and sanitized error code/message.

A prior 403 is transient account state until a new strict OAuth preflight proves otherwise. Revalidate after the user changes credits, limits, or entitlement.

## OpenRouter TTS model discovery

Do not infer TTS availability from the unfiltered model catalog. Query the live catalog with:

```text
GET https://openrouter.ai/api/v1/models?output_modalities=speech
```

Use only a model ID returned by that filtered response. Confirm endpoint metadata when needed with:

```text
GET https://openrouter.ai/api/v1/models/<provider>/<model>/endpoints
```

Then call:

```text
POST https://openrouter.ai/api/v1/audio/speech
```

The response is raw audio bytes, not JSON. Save non-2xx JSON bodies as sanitized diagnostics rather than audio.

## Gemini 3.1 Flash TTS through OpenRouter

Validated model ID:

```text
google/gemini-3.1-flash-tts-preview
```

At validation time, OpenRouter's Gemini adapter accepted `response_format: "pcm"` only. The response content type identified raw 24 kHz, mono PCM. Convert it locally before delivery:

```bash
ffmpeg -v error -y \
  -f s16le -ar 24000 -ac 1 -i input.pcm \
  -codec:a libmp3lame -b:a 192k -ar 44100 output.mp3
```

Do not save raw PCM bytes with an `.mp3` extension. Check the returned `Content-Type` for rate/channels before assuming conversion parameters; provider behavior can change. Set input decoding rate and output delivery rate separately: `-ar` before `-i` decodes the provider PCM, while `-ar 44100` after `-i` explicitly resamples the delivery MP3. MP3 encoding alone preserves the input sample rate and can violate the delivery contract. Verify the final rate/channels with `ffprobe` before making and hash-checking delivery copies.

Gemini 3.1 supports inline performance tags. Keep them concise and non-verbal, for example:

```text
[warmly] [reverently] [natural conversational pacing] Transcript...
[softly] [slowly] [with contemplative wonder] Scripture...
[firmly] [with restrained prophetic conviction] Dialogue...
```

Always transcribe the result to confirm those tags were interpreted rather than spoken.

Production pitfall: OpenRouter/Gemini can return HTTP 200 with `audio/pcm` content type but an empty body for very short standalone TTS inputs, especially tiny narrator headings such as “Gems from the Fathers.” Do not keep retrying the same tiny segment forever. Merge short narrator headings into the following narrator paragraph before synthesis, keep a real pause after the combined segment, and make cache lookup text-hash based rather than order-only so a restaged run can reuse already-generated chunks after segment numbers shift.

## Useful starting cast for John 1 auditions

These are audition candidates, not permanent assignments:

- `Kore`: study narrator;
- `Sulafat`: Saint John / Scripture narrator;
- `Charon`: John the Baptist.

Compare pace as well as timbre. Directed Gemini performances can become materially longer than Grok on identical text; contemplative delivery can cross into dragging. For a historical-narrator comparison, resolve the exact provider/model/voice and edition scope from the current registry, then synthesize fresh canonical prose for both candidates. Keep both at unmodified synthesis tempo for a timbre comparison and label any different historical assembly tempo separately; native 1.0× does not imply equal durations across providers. A comparator's historical lock is not approval to use it in the new study.

## Verified TTS cost and policy baseline (2026-08-11)

Treat these as a dated comparison baseline, not evergreen pricing. Re-check the official pages before any new purchase or production migration.

- **Direct Gemini 3.1 Flash TTS Preview:** Google publishes 25 audio tokens/second. Paid standard pricing is $1/M text-input tokens and $20/M audio-output tokens, which is approximately $0.030/generated minute. Batch pricing is $0.50/M text input and $10/M audio output, approximately $0.015/generated minute. Sources: <https://ai.google.dev/gemini-api/docs/speech-generation> and <https://ai.google.dev/gemini-api/docs/pricing>.
- **Google data boundary:** paid-service prompts/responses are not used to improve Google products; free/unpaid use has materially different data-use and human-review terms. Do not use the free tier for confidential or unpublished material. Source: <https://ai.google.dev/gemini-api/terms>.
- **OpenRouter Gemini route:** the Gemini 3.1 Flash TTS Preview model page publishes the standard $1/M input and $20/M audio-output prices, with no equivalent Batch discount shown. OpenRouter adds its own routing, terms, and privacy layer, so it is a valuable fallback but not identical to direct Google. Sources: <https://openrouter.ai/google/gemini-3.1-flash-tts-preview>, <https://openrouter.ai/terms>, and <https://openrouter.ai/privacy>.
- **OpenAI TTS:** ChatGPT/Codex subscription billing and API Platform billing are separate. `gpt-4o-mini-tts` is API-billed at published token rates. Custom voices are limited to eligible customers and require consent/sample recordings plus AI-voice disclosure. Sources: <https://platform.openai.com/docs/guides/text-to-speech>, <https://platform.openai.com/docs/pricing>, <https://help.openai.com/en/articles/8156019>, and <https://help.openai.com/en/articles/9039756-billing-settings-in-chatgpt-vs-platform>.
- **xAI Voice TTS:** official pricing is $15/M characters and the voice API documents 26 built-in voices. Custom voices accept a reference clip up to 120 seconds, with roughly 90–120 seconds recommended. Enterprise/API terms require sufficient rights and consent, prohibit voice-right violations, state that foundation models are not trained on User Content, and describe default deletion within 30 days with zero-data-retention options. Sources: <https://docs.x.ai/developers/model-capabilities/audio/voice>, <https://docs.x.ai/developers/model-capabilities/audio/custom-voices>, <https://docs.x.ai/developers/pricing>, and <https://x.ai/legal/terms-of-service-enterprise>.

For route migrations, prefer a matched same-text, same-voice parity test over a new broad audition. Compare transcript accuracy, speaker identity, pacing, prosody, instruction leakage, returned media format, and human listening before moving production.

## Verification gate

For every sample require:

- HTTP 200 and audio content type;
- non-empty playable audio;
- `ffprobe` format, duration, sample rate, and channel verification;
- SHA-256 recorded in the manifest and matched on reread;
- local speech-to-text comparison against expected words;
- no spoken style tags or director instructions;
- provider, model, voice, role, generation ID when available, and exact path in metadata;
- exact per-generation cost from OpenRouter's generation endpoint when cost comparison matters.

Do not produce the full session until George approves each first-session voice-role pairing.