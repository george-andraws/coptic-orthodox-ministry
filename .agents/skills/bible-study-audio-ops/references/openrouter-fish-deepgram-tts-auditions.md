# OpenRouter Fish S2.1 Pro and Deepgram Flux TTS Auditions

Use this reference when comparing new OpenRouter speech providers against an approved Bible-study voice baseline or when testing Fish voice cloning.

## Validated production-path findings

- OpenRouter model routes tested successfully:
  - `fish-audio/s2.1-pro-free:free`
  - `deepgram/flux-tts:free`
- Do not infer the audio container from the requested format or model marketing. Inspect the response `Content-Type` and decode exactly what was returned.
  - Fish returned raw signed 16-bit little-endian mono PCM at 44.1 kHz.
  - Deepgram Flux often returns a WAV (RIFF) body even when Content-Type says `audio/pcm;rate=24000;channels=1`. Detect `RIFF`/`WAVE` and decode as WAV. Treating that body as raw s16le PCM turns the header into a click at t=0 on every Flux take.
- Convert raw PCM explicitly before audition delivery, for example with FFmpeg using the returned rate, one channel, and `s16le` input.
- Verify every take with `ffprobe` plus full local STT. The audition set in this case was word-perfect and had no spoken control-tag leakage.

## Fish instant voice cloning through OpenRouter

Fish's native API supports persistent clones (`reference_id`) and instant clones (`references`). The OpenRouter Fish speech route was validated with an instant-clone payload containing:

```json
{
  "model": "fish-audio/s2.1-pro-free:free",
  "input": "Target text",
  "references": [
    {
      "audio": "<base64-encoded reference audio>",
      "text": "Exact transcript of the reference clip"
    }
  ]
}
```

The route returned non-empty 44.1 kHz mono PCM, and local STT confirmed the requested target text. This proves that inline reference audio can pass through this OpenRouter route; it does not by itself prove subjective clone fidelity. George must hear and approve the A/B result.

For better cloning:

- use clean, mono, single-speaker reference audio;
- provide the exact transcript;
- aim for at least 10 seconds, with one to two minutes preferable for stable identity;
- compare against both the source voice and the approved project baseline using identical text;
- check current privacy/data-use terms before sending unpublished material or a reusable voice identity through a free route.

Persistent Fish model creation remains a native Fish API operation requiring Fish credentials. Do not claim that a successful OpenRouter instant clone created a persistent private voice model.

## Fish Lord-voice continuity (validated 2026-08-18)

The Fish default echo voice is not a locked identity across isolated OpenRouter requests. On Malachi 4, three first-person Lord quotes were generated independently. The third ("Remember the Law of Moses, My servant…") drifted in register from the first two even though the model string did not change. Loudness also jumped between Lord takes (−14.0, −24.9, then −16.3 dB mean).

Prevention for any Fish role that must stay one person (especially the Lord God):

1. Accept the first Lord take by ear. That file plus its exact transcript becomes the session anchor.
2. Generate every later Lord chunk through the OpenRouter instant-clone `references` payload, using that anchor audio and transcript. Do not send later Lord lines as bare default-voice requests.
3. Reject a clone take that fails STT or that lands more than about 8 dB away from the anchor mean without listening. Prefer another clone draw over makeup gain.
4. Do not split one divine speech across more isolated default-voice calls than necessary. If a quote must be split, still clone from the same anchor.

The Malachi 4 generator now stores the first accepted Lord fragment and passes it as `references` for later Lord chunks.

## Model-role fit learned from the audition

- **Gemini Kore:** retain as Gospel of John commentary baseline unless George explicitly approves a replacement. A lower-cost clone is an audition candidate, not an automatic migration.
- **Fish S2.1 Pro:** strongest candidate when durable voice identity or cloning matters. Require privacy review, subjective A/B approval, and a live availability check before production.
- **Deepgram Flux:** optimized for conversational/agent speech. Audition it for supporting dialogue or crowd roles; do not assume it fits long-form reverent narration merely because diction is clean.

## Fair comparison protocol

1. Use the same finalized 30–60 second excerpt for each provider and role.
2. Keep text, punctuation, and requested delivery intent identical.
3. Record model ID, route, voice/reference, content type, sample rate, duration, and generation identifier when available.
4. Convert only as required for comparable playback; do not add mastering that hides model differences.
5. Run full-take STT for omissions, substitutions, repeated tails, and spoken tags.
6. Deliver each sample as a no-space standalone `MEDIA:` path with explicit provider/voice/role labels.
7. Separate three conclusions: technical validity, subjective voice quality, and production suitability (terms, privacy, SLA, cost, and availability).

## Volatile facts

Free-route pricing, availability windows, fair-use limits, data-use terms, and model IDs can change. Re-check OpenRouter and provider documentation immediately before a production decision. Never promote a free experimental route to the sole production lane without a fallback.