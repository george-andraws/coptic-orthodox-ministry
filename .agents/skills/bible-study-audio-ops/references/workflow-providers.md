# Providers — conserved operational rules

## Current Gemini-only override

For future Gemini TTS use direct Google with the validated AI Studio key, preserve approved model/voice assignments, and prefer true Batch for appropriate authorized non-urgent production. MUST-LOAD `references/gemini-direct-tts-and-batch.md` even for audio-only routes. It supersedes historical OpenRouter-Gemini transport guidance only; all non-Gemini provider rules below remain unchanged.

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

## Coverage blocks

- A038–A073: original lines 38–73

<!-- CONSERVED A038-A073 BEGIN -->
## Grok/xAI preflight gate

Before preparing a long guide, launching chunk generation, or starting a book batch, send a short `/v1/tts` request through the exact credential resolver, endpoint, and output settings the production run will use. Inspect the resolver's actual non-secret route field rather than assuming a generic schema key: the shared xAI resolver reports the route in `provider` (for example, `xai-oauth`) alongside `base_url` and the secret bearer. Preflight every selected production voice, not merely the principal narrator, and validate each response as non-empty decodable audio at the intended codec and sample rate. A configured credential or successful voice-list call proves neither TTS entitlement nor that every selected voice renders.

Fail closed on credential class: when the run is authorized for `xai-oauth`, assert that the resolver's `provider` is exactly `xai-oauth` and refuse API-key, metered, or alternate-provider fallback unless George explicitly approves it. Require every voice probe to pass before the expensive run. On a credit or monthly-spending-limit `403`, stop early, preserve any existing staging/manifest, report the exact account remedy without exposing credentials or team identifiers, and never substitute another provider without George's approval. Retry the short preflight after the account is funded because the prior failure is transient account state rather than a durable tool limitation.

Full procedure: `references/grok-tts-preflight-and-credit-gate.md`.

### SuperGrok subscription entitlement and voice discovery

For `xai-oauth`, distinguish subscription quota from metered API-key billing before estimating cost or choosing a fallback. xAI now officially documents Grok TTS inside Hermes for Grok subscriptions on every tier, but a live route check is still required because account/backend limits can return authorization or quota failures.

When George asks which voices his plan includes, require the resolver to report `xai-oauth`, inspect the signed-in plan without recording account identifiers, call authenticated `GET /v1/tts/voices`, and treat the returned roster as the account-specific list of usable built-ins. Then run the normal short production-path TTS preflight. Do not invent per-voice premium tiers, apply the public API-key character price to successful subscription-quota calls, or silently consume Extra Usage Credits. If subscription quota is exhausted, stop and ask before using an API key or any paid fallback.

The exact subscription TTS allowance may remain unpublished. Report that uncertainty as a quota limit, not as proof that TTS is excluded. Re-list voices before a new book, large batch, or cast change because the roster can evolve. Preserve only sanitized entitlement evidence, never OAuth tokens, JWT claims, client IDs, or account/team identifiers.

Current workflow, dated roster evidence, route classification, casting suggestions, and speech-tag restraint: `references/grok-supergrok-tts-entitlement-and-voice-roster.md`.

## Explicit OpenAI fallback lane

If Grok/xAI cannot be authorized or funded and George explicitly approves OpenAI TTS as a fallback, do not keep an OAuth device poller running indefinitely. Confirm the xAI flow did not complete, stop the bounded waiter, run a short OpenAI production-path probe, then generate from the same final narration staging. Split at paragraph boundaries below OpenAI's 4,096-character cap, convert reflective stage directions into real silence, and re-encode the final MP3 join rather than stream-copying chunks. Finish with duration/hash checks plus beginning-middle-ending local STT samples before delivery.

Validated details: `references/openai-longform-tts-fallback.md`.

### OpenAI commercial-distribution and billing guardrail

For downloadable, published, or otherwise distributed Bible-study narration, use OpenAI's API Speech endpoint and never substitute captured ChatGPT Voice output. ChatGPT subscriptions and API billing are separate, and OpenAI's Service Terms restrict ChatGPT Voice Output to non-commercial use and prohibit repackaging it as a standalone audio file. Do not apply Batch discounts, prompt caching, or durable Responses Background-mode assumptions to `/v1/audio/speech` unless current official documentation explicitly adds that support. Label per-minute estimates as planning assumptions when the provider publishes only token pricing.

When George questions whether OpenAI TTS came from Codex subscription allowance, do not infer billing from request success or a zero-credit dashboard. Resolve and record the non-secret runtime facts first: API base URL, managed-gateway flag, credential class, model, and voice. For model comparisons, use finalized 30–60-second excerpts, keep the voice explicit, omit unsupported legacy-model instruction fields, transcribe the entire take, and reject or quarantine repeated-tail or out-of-range samples before delivery.

For the full rights, billing, custom-voice, disclosure, route-classification, model-comparison, and preflight checklist, see `references/openai-api-vs-chatgpt-voice-tts-rights-and-billing.md`.

# Free OpenRouter TTS audition findings (2026-08-17)

Dated research only, not a casting assignment. Full notes: `references/openrouter-free-tts-audition-findings-2026-08-17.md`.

<!-- CONSERVED A038-A073 END -->

