# John Sessions 3–7 cast survey and OpenRouter auditions (2026-08-18)

Session-specific evidence for the class-level multi-character Scripture casting workflow. This is an audition record, not an approved voice registry. George explicitly chose **not to lock the cast yet** and will respond after listening.

## Production state at the gate

- John Sessions 3–7 were publication-ready and had no audio.
- Full-session audio was not generated because cast approval was still pending.
- Existing approved continuity: commentary `Kore` at 1.1x; Evangelist/St. John `Cedar` at 1.0x; St. John the Baptist `Ash` at 1.0x.
- Proposed voices below remain candidates until George explicitly approves them in the canonical voice registry.

## Direct-speaking-role inventory

| Session | Passage | Direct speakers | Present but silent |
|---|---|---|---|
| 3 | John 1:35–51 | Evangelist, Baptist, Jesus, Andrew, Philip, Nathanael, two disciples | Peter |
| 4 | John 2:1–12 | Evangelist, Mary, Jesus, master of the feast | servants, bridegroom |
| 5 | John 2:13–25 | Evangelist, Jesus, temple authorities | sellers, disciples |
| 6 | John 3:1–21 | Evangelist, Nicodemus, Jesus | — |
| 7 | John 3:22–36 | Evangelist, Baptist, John’s disciples | Jesus has no semantic words-of-Christ span in this session |

Do not create a separate Father voice for John 1:33. The Father’s quoted words are spoken within the Baptist’s testimony and remain in the Baptist lane.

## Successful audition matrix

All ten requests returned HTTP 200, valid PCM, were converted to MP3 using the response content type, passed `ffprobe`, and were transcribed with local faster-whisper `small.en`. Transcript content was correct; punctuation/casing differences are not synthesis defects.

| Candidate role | Route / voice | Actual Scripture excerpt |
|---|---|---|
| Jesus | Deepgram Flux `flux-cliff-en` | John 1:50–51 |
| Jesus comparison | Kokoro `am_michael` | John 1:50–51 |
| Jesus comparison | Kokoro `am_fenrir` | John 1:50–51 |
| Andrew | Flux `flux-cole-en` | John 1:41 |
| Philip | Flux `flux-wes-en` | John 1:45 |
| Nathanael | Flux `flux-drew-en` | John 1:49 |
| Mary | Flux `flux-alexis-en` | John 2:3 |
| Master of feast | Flux `flux-rufus-en` | John 2:10 |
| Temple authorities | Flux `flux-jack-en` | John 2:18 |
| Nicodemus | Fish S2.1 Pro free default | John 3:2, 4 |

Canonical audition copies were saved under the NT project’s `Audio Production/Auditions/2026-08-18-John-S3-S7-Auditions/` directory. The workspace copies were delivery artifacts only.

## Dated provider findings

These are dated observations and must be rechecked before future production:

- The live OpenRouter speech catalog’s free routes were Deepgram Flux and Fish S2.1 Pro Free. Do not generalize this roster beyond the date of the check.
- Kokoro was inexpensive but not free. Its own voice documentation graded most American male voices below its top female voices and warned that very short utterances can perform poorly.
- Deepgram documented Flux as conversational/agent TTS with speed and expressivity controls. It was useful for distinct supporting human characters but should not be assumed to provide sacred “otherness” or audiobook acting depth.
- Fish documented `s2.1-pro-free` as a temporary free window with no SLA and possible training-data use. Recheck dates, privacy terms, and production rights before relying on it.
- A live xAI/X-search route returned a spending-limit response during review research. Treat that as transient account state. Run the normal short Grok production-path preflight rather than recording Grok as unavailable.

## Approval and status discipline

At an audition gate, separate three states:

1. **Surveyed/proposed:** speaker inventory and candidate table exist.
2. **Auditioned:** samples passed technical verification and were delivered.
3. **Approved/locked:** George explicitly selected the voice and the canonical registry was updated.

Do not call a proposed voice “locked,” mark the production task complete, or generate full sessions while the state is only surveyed or auditioned. If George says he will listen and reply, preserve the samples and leave cast approval and full production pending.