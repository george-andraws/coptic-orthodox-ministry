# Free OpenRouter TTS audition findings (2026-08-17)

> Research findings only. These are dated observations from live auditions, not approved castings and not instructions. Do not treat a voice or recall below as a production assignment or a policy change until George explicitly approves it and it is recorded in the voice registry.

Verified 2026-08-17 on the OpenRouter `/api/v1/audio/speech` endpoint with the live key. Both routes return **raw PCM, not MP3**, regardless of the `format` requested; convert per content-type:

- `deepgram/flux-tts:free` → Content-Type is often `audio/pcm;rate=24000;channels=1`, but the body is frequently a **WAV (RIFF/WAVE)** container, not raw PCM
- `fish-audio/s2.1-pro-free:free` → `audio/pcm;rate=44100;channels=1` (44.1 kHz mono)
- `google/gemini-3.1-flash-tts-preview` (Kore baseline) → raw `audio/pcm;rate=24000;channels=1`

Inspect the first bytes. If they are `RIFF....WAVE`, let FFmpeg read the file as WAV. If you decode that WAV as `-f s16le`, the header becomes a loud click at the start of every Flux clip (Mary, Jesus, master of the feast, and every other Flux role). Gemini Kore has been true raw PCM and does not have this click.

Convert true 24 kHz PCM with `-f s16le -ar 24000 -ac 1`; 44.1 kHz with `-ar 44100`. Do not save raw PCM with an `.mp3` extension.

## Deepgram Flux free (`deepgram/flux-tts:free`)

- Free route on OpenRouter; conversation/streaming-native agent TTS, not longform-audiobook tuned.
- 36 preset English voices, cataloged in the `supported_voices` field of the OpenRouter speech model list. Select with the `voice` field using `flux-{name}-en` (e.g. `flux-cliff-en`). All auditioned samples transcribed word-perfect with clean delivery and no tag leakage.
- Live candidates walked through 2026-08-17 (see registry): `flux-cliff-en` (mature American male, deep/calm, plausible Jesus), `flux-jack-en` (British storyteller, plausible Pontius Pilate), `flux-donovan-en` (American thoughtful figure, plausible healed-man/paralytic/blind roles), `flux-miles-en` (calm male narrator), `flux-sienna-en` and `flux-alexis-en` (warm/caring women, St. Mary candidates), `flux-bree-en` (mature-sweet, Elizabeth candidate).

## Fish Audio S2.1 Pro free (`fish-audio/s2.1-pro-free:free`)

- Voice-cloning-native: no preset voice names; you supply `reference_id` (persistent clone) or inline `references` (instant clone: array of `{audio: base64, text: transcript}`). Native cloning via `POST https://api.fish.audio/model` and inline references need a Fish account API key, which is not configured.
- Through the OpenRouter route the instant-clone `references` payload is accepted and honored. Verified by passing a Gemini-Kore MP3 as the reference audio and getting back a word-correct take in a Kore-like timbre. This is a usable path to a persistent, provider-neutral voice identity without a Fish key, but note the free-tier caveat below before betting a series voice on it.
- Free-tier caveats: free window currently stated through 2026-08-31, no SLA/latency guarantee, and free-tier requests may be used to improve the model. That data-use term matters for unpublished canonical Scripture and for cloned voice identities; re-check Fish's privacy policy before production.
- Observed: Fish default voice carries an audible reverb/chamber echo baked into the synthesis. Ffmpeg post-processing (`afftdn`, `agate`, high-pass + `afftdn`) only moved the speech-end/reverb tail energy ratio from about 5.0 to 4.6-4.7, effectively inaudible, so the echo is not removable in post. Address it at synthesis.

## Gemini 3.1 Flash TTS Preview (comparison baseline)

- `google/gemini-3.1-flash-tts-preview`, Kore voice, remains the approved commentary-narrator baseline and is held as the comparison reference in these auditions. It is paid (no free tier); the audition samples above used the same endpoints for apples-to-apples comparison.

## Verification note

Every sample in this round and the prior round was verified: HTTP 200, valid PCM, correct sample-rate conversion, `ffprobe` duration, word-perfect local STT (faster-whisper small.en), and no spoken style tags or director instructions.
