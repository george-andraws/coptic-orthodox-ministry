# OpenAI long-form TTS fallback

Use this only after the source text is final and George explicitly approves OpenAI as a fallback from Grok/xAI.

## Validated workflow

1. **Close the Grok lane cleanly.** Check whether the xAI OAuth/device flow actually completed. If it remains pending beyond the bounded authorization window, stop the waiting process. Do not treat a device-flow URL or running poller as successful authorization.
2. **Run a short OpenAI probe first.** Call Hermes TTS with `provider="openai"`, a short sentence, the production speed, and the same delivery instructions. Require `success: true` and a non-empty MP3 before generating the lesson.
3. **Prepare listener-only text.** Strip frontmatter, teacher notes, citations, URLs, image captions, and Markdown. Keep headings, Scripture, substantive prose, conclusion, and closing prayer.
4. **Stay below OpenAI's input cap.** Split at paragraph boundaries to no more than about 3,600 characters per request, leaving margin below the 4,096-character provider limit. Never rely on Hermes's automatic truncation for production narration.
5. **Keep voice settings identical.** Use the same provider, configured voice, speed, and voice-design instructions for every chunk. A validated lesson setting was `speed=0.92` with a warm, calm, reverent adult-teaching delivery.
6. **Turn stage directions into audio operations.** Do not send text such as `[18-second reflective silence]` to TTS. Split at the cue, synthesize the surrounding text separately, and generate an actual silence segment with ffmpeg.
7. **Join safely.** Insert a short silence (for example, 0.75 seconds) between chunk files. Re-encode the final concatenation once at the source format (validated: MP3, 24 kHz, mono, 128 kbps) instead of stream-copying MP3 chunks; stream-copy concatenation can emit non-monotonic DTS warnings at boundaries.
8. **Verify before delivery.** Require every chunk to be non-empty, formats to match, final duration to equal the sum of chunks plus inserted silences within tolerance, and save SHA-256, duration, size, source hash, transcript hash, and part metadata.
9. **Content-integrity spot check.** Extract beginning, middle, and ending samples and transcribe them with local faster-whisper. Confirm that they align with the opening thesis, a central theological section, and the conclusion/prayer.
10. **Deliver and verify.** Send the final MP3 through the configured messaging tool and require a success response with a message ID.

## Practical output set

Keep:
- final MP3;
- cleaned narration transcript;
- TTS metadata JSON;
- optional sample-transcription JSON for auditability.

Record the fallback provider honestly in metadata and the final report. Do not label OpenAI output as Grok audio merely because the original task preferred Grok.
