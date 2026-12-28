# Grok / SuperGrok TTS entitlement and voice-roster checks

Use this reference when deciding whether a Grok subscription covers TTS, which voices an account can use, and whether a cost estimate belongs to subscription quota or metered API billing.

## Current official baseline

As of 2026-08-11, xAI's official Hermes announcement states that Grok subscriptions can be used directly in Hermes Agent, including Grok Text-to-Speech, and that connecting Grok to Hermes is available on every subscription tier:

- https://x.ai/news/grok-hermes
- https://hermes-agent.nousresearch.com/docs/guides/xai-grok-oauth

The Hermes OAuth route reuses the SuperGrok / X Premium+ bearer for TTS. It is not the same billing route as an `XAI_API_KEY`.

## Entitlement workflow

1. Resolve the intended production credential route without exposing secrets. Use the active Hermes-managed runtime for `tools.xai_http`; if an older checkout's venv can import the module but fails on `pm` during credential resolution, check the installed managed runtime instead of installing into the old venv or falling back to an API key. Resolve credentials in the exact interpreter that will submit TTS, not just one that imports `tools.xai_http`: `venv` and `.venv` can coexist with different dependencies. Probe `resolve_xai_http_credentials()` and print only `provider`. Use a separately verified existing interpreter for local Whisper when needed; successful recognition does not prove the OAuth resolver works there.
2. Require the resolver to report `xai-oauth` when the job is meant to use subscription quota.
3. Check the signed-in Grok plan page when the user asks what their subscription includes. Record the plan name and displayed price, but never copy account identifiers into research artifacts.
4. Call authenticated `GET /v1/tts/voices` through the same OAuth route.
5. Treat the returned list as the account-specific built-in roster, not a complete inventory of resolvable legacy voices. If a previously verified ID is absent, query authenticated `GET /v1/tts/voices/{voice_id}` and then preflight that exact ID and language through `/v1/tts` before declaring it unavailable. For a regional-accent audition, distinguish a voice-detail locale (Henry `f15c6a6a` reports `en-GB`) or the official accent description (Leo: British) from the request’s language code (`en` for catalog British voices; it does not force arbitrary voices into a British accent). Do not invent premium tiers or infer accents from voice names.
6. Run a short `POST /v1/tts` preflight with the intended voice, language, codec, sample rate, and speed. Require HTTP success and non-empty playable audio before production.
7. Preserve a sanitized entitlement artifact containing provider class, HTTP status, voice IDs, plan class, and check date. Never save bearer tokens, JWT claims, client IDs, or account/team identifiers.

A voice-list success does not replace the production-path preflight: the account may list a voice while a later request encounters quota, rate, or authorization limits.

## Billing classification

Keep these routes separate in every report and cost model:

- **`xai-oauth`:** uses the Grok subscription entitlement/quota. Do not apply the public per-character API rate to successful subscription-quota calls. The exact TTS character/minute allowance may be unpublished; describe the constraint as an account quota unless xAI provides a numeric limit.
- **`XAI_API_KEY`:** uses xAI API credits or invoiced billing. The public rate observed on 2026-08-11 was $15 per 1M TTS input characters; verify current official pricing before recalculating.
- **Extra Usage Credits:** a consumer-account add-on that may create spend after subscription quota. Do not enable, consume, or auto-top-up these credits without George's approval.

If OAuth quota is exhausted, stop and report it. Never silently fall back to an API key, OpenRouter, another TTS provider, or consumer Extra Usage Credits.

## Built-in roster verified on George's account

On 2026-08-11, authenticated `GET /v1/tts/voices` through the live subscription route returned all 26 documented built-ins:

- Male: Altair, Atlas, Castor, Cosmo, Helios, Helix, Kepler, Leo, Lumen, Lux, Naksh, Orion, Perseus, Rex, Rigel, Sal, Sirius, Zagan, Zenith
- Female: Ara, Carina, Celeste, Eve, Iris, Luna, Ursa

Treat this as dated evidence, not a permanent immutable roster. Re-list voices before a new book, large batch, or cast change.

## Bible-study casting guidance

Keep the three-layer audiobook structure: commentary narrator, Scripture/evangelist narrator, and distinct voices only for direct dialogue. Voice identity should do most of the work; speech tags should remain restrained.

Good first auditions:

- Jesus: Rex versus Lux
- Saint John / Scripture: Sal versus Orion
- John the Baptist / prophet: Leo
- Peter / senior apostle: Atlas versus Castor
- Gentle female dialogue: Carina versus Luna
- Mature female dialogue: Celeste versus Ursa

For the Gospel of John, do not replace the approved Kore commentary baseline merely because Grok TTS is included. Use Grok first where character separation adds value.

## Speech-tag restraint

Useful defaults for reverent narration:

- `[pause]`, `[long-pause]`
- `<soft>`, `<slow>`, `<emphasis>`
- rare `<build-intensity>` when the text clearly warrants it

Do not use `[breath]` or `[sigh]` in production. Real pause files carry the silence; audible inhales should be replaced with equal-length silence after synthesis.

Test supported performance tags through the final production cleaner, not only staging. Preserve both `<emphasis>` and `</emphasis>` delimiters and their `>` characters; an optional-slash negative lookahead can backtrack and strip the closing tag. Require balanced tags and exact Scripture-word preservation on the actual payload sent to the provider. See `references/spoken-scripture-refs-and-debreath.md`.

Avoid routine laughter, crying, mouth sounds, singing, exaggerated loudness, or stacked emotional tags. Generate clean and restrained-tag auditions from the same excerpt, then compare accuracy, reverence, consistency, and whether the tags clarify meaning or merely add acting.

For a standalone narration comparison, check the current `/v1/tts` schema rather than borrowing system instructions from Grok Voice realtime or `speech_metadata.style` from Gemini. The documented TTS transport steers through tags in `text`, voice selection and numeric `speed`, not a free-form director field. A prose direction in `text` is not a separate instruction channel. Re-list account voices and evaluate Liora and Aurora alongside familiar Ara when their catalog descriptions fit, without inferring undocumented accent or treating availability as approval.

For a matched-provider audition, prefer a proven existing narrator clip, align its complete transcript to the public or authorized clean source, and synthesize only the challenger takes. Use a same-voice plain/tagged pair to isolate the requested control; match presentation loudness only in separate audition copies if levels materially differ, and verify constant gain, unchanged timing/words and peak headroom without touching masters. Report speech-to-text checks and measured timing separately from naturalness judgments, and do not infer a fixed tag duration or long-form preference from one take.

## Custom voices

Do not conflate built-in voice access with custom-voice entitlement. xAI documents console creation and separate enterprise-gated API creation. Verify custom-voice access independently, obtain explicit consent, and never infer that a successful built-in roster check authorizes cloning.