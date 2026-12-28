# OpenAI API TTS vs ChatGPT Voice: Rights, Billing, and Production Guardrails

Use this reference when evaluating or producing distributed Bible-study audio with OpenAI.

## Non-negotiable route distinction

- Use the API Speech endpoint (`POST /v1/audio/speech`) for downloadable or distributed narration.
- Do not record, export, or repackage ChatGPT Voice conversations as production audio. OpenAI's Service Terms state that ChatGPT Voice Output is for non-commercial use only and may not be distributed or repackaged as a standalone audio recording or other sound file.
- API output is governed by the applicable API/business agreement. OpenAI's Services Agreement grants API customers output rights subject to law, policy, contract, and third-party rights. Do not generalize that grant to ChatGPT Voice Output.

## Billing distinction

- ChatGPT subscriptions and OpenAI API billing are separate.
- Codex may authenticate through a ChatGPT subscription or an API key, but that does not make arbitrary API calls part of the ChatGPT allowance.
- Before production, confirm that the API organization/project funding `/v1/audio/speech` has an active payment method, prepaid credit, grant, or enterprise contract.
- A successful TTS response proves only that the resolved route authorized the request. It does **not** prove which subscription, credit grant, or payment arrangement funded it.
- A dashboard showing zero prepaid credits is not enough to classify the route. Record the resolved API base URL, whether a managed gateway was selected, and the credential class without printing any token. A direct `api.openai.com/v1` request authenticated by a project API credential is API-platform traffic, not evidence that Codex OAuth paid for TTS.

## Empirical route and model-comparison probe

Use this when the billing route is disputed or when comparing OpenAI speech models:

1. Resolve the production TTS runtime before synthesis and record only non-secret facts: base URL, managed-gateway flag, model, voice, and credential class. Never print the credential itself or enough of its prefix to identify it.
2. Select a finalized source excerpt expected to produce 30–60 seconds. Use a second, similarly sized excerpt when the user explicitly requests different content rather than a same-text A/B test.
3. Keep the voice explicit for every request. For `gpt-4o-mini-tts`, include the approved performance instructions. For legacy `tts-1` / `tts-1-hd`, omit `instructions` unless current documentation and a live preflight confirm support.
4. Require a non-empty file and verify duration, codec, sample rate, channels, bitrate, SHA-256, and cloud-upload state when the audition belongs in the Obsidian production record.
5. Run local STT against the **entire** sample, not only beginning/middle/end clips. Save the transcript and word-level edit count, but label WER as an STT-assisted check rather than proof of spoken correctness.
6. Detect repeated tails, missing endings, and instruction leakage explicitly. A short sample can look technically valid while duplicating its final sentence. If duration is outside the requested range or the transcript shows a likely synthesis defect, discard or clearly quarantine that take and regenerate a better-bounded excerpt before presenting the comparison.
7. Save both accepted MP3s, exact source excerpts, route facts, hashes, format metadata, and STT results in one comparison manifest. Link the audition note or manifest from the project-local Audio Production index.
8. Interpret the result narrowly: model authorization and route classification are proven; the ultimate charge source still requires the API project’s usage/billing activity or contract.

## Current API facts to verify before each major batch

- Documented speech models: `gpt-4o-mini-tts`, `tts-1`, and `tts-1-hd`.
- `gpt-4o-mini-tts` uses token-based text and audio pricing. OpenAI does not publish a guaranteed dollars-per-minute conversion. Any per-minute cost in a project model must be labeled as an estimate and tied to measured usage.
- OpenAI's current model pages and Batch guide do not document `/v1/audio/speech` as Batch-supported. Do not apply the Batch API's discount to TTS projections.
- Prompt caching and durable Responses Background mode are not documented for `/v1/audio/speech`. Client-side async I/O and streaming are different from a durable queued server job.
- The speech guide has contained an internal 11-versus-13 built-in-voice inconsistency. Use the current API reference/model-specific list and a live audition rather than relying on the headline count.

## Custom voices

- Access is limited to eligible customers and may require Sales enablement.
- Creation requires a consent recording and a matching voice sample.
- Public documentation does not establish the eligibility criteria, onboarding timeline, setup fee, surcharge, or consent/sample retention terms. Treat those as account-specific until confirmed in the enabled organization and contract.
- An API consent flow is not a substitute for talent releases, employment or union permissions, publicity rights, or other applicable law.

## Data and disclosure

- OpenAI states that API data is not used to train models by default unless the customer opts in.
- Standard abuse-monitoring retention and any approved Zero Data Retention configuration are account-specific operational checks.
- Clearly disclose to listeners that the voice is AI-generated.

## Production checklist

1. Confirm the route is `/v1/audio/speech`, not ChatGPT Voice.
2. Confirm API billing and effective usage tier.
3. Pin the chosen model snapshot when available and appropriate.
4. Run a short production-path voice preflight.
5. Label modeled per-minute costs as estimates unless calculated from measured API usage.
6. Preserve voice-owner consent and external legal permissions for custom voices.
7. Recheck current documentation and terms before a large batch or annual provider review.

## Official sources checked in the 2026-08 evaluation

- https://developers.openai.com/api/docs/guides/text-to-speech
- https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create
- https://developers.openai.com/api/docs/models/gpt-4o-mini-tts
- https://developers.openai.com/api/docs/guides/batch
- https://developers.openai.com/api/docs/guides/your-data
- https://help.openai.com/en/articles/8156019
- https://help.openai.com/en/articles/9039756-billing-settings-in-chatgpt-vs-platform
- https://openai.com/policies/services-agreement/
- https://openai.com/policies/service-terms/
- https://openai.com/policies/usage-policies/
