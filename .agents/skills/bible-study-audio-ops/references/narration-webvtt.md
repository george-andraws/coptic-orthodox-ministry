# Timed narration WebVTT

Own this procedure from `bible-study-audio-ops`. Other skills point here. Do not restate a competing artifact set.

## What ships

For every **new or regenerated** narration, write `<stem>.vtt` in the same folder as the final `<stem>.mp3`, with the same stem. UTF-8, LF, under 5 MB.

Cue text is the written sentence as the study page shows it: Markdown, links, HTML, and footnote markers removed, wording unchanged. Keep `St. Athanasius` and `John 1:14`. Do not write the spoken forms `Saint` or `verse`. Headings are cues. One cue per spoken sentence, in order. Leave out what staging does not speak, including Greek script and terminal sections such as `Sources and further reading`. Escape `&`, `<`, and `>`.

Do not put the VTT path in frontmatter `audio.transcript`. That field stays the staged-script path. The site finds the `.vtt` beside the MP3.

Narration published before this rule may have no `.vtt`. That absence is **transcript backfill pending**. It is not missing audio and not a stale mark. Never regenerate or stale-mark audio because a `.vtt` is missing.

## VTT-only backfill: audio is immutable

Generating a VTT reads the **existing final MP3** and writes only the VTT and transcript metadata fields (plus an optional scratch verification report). Never run an audio filter, ffmpeg encode/tag pass, debreathing, normalization, remix, or audio regeneration as part of VTT generation. Take a SHA-256 of the final MP3 before alignment and again immediately before publishing the VTT, after staging/readback. If they differ, stop **without replacing the VTT or changing metadata**; preserve any existing published VTT and investigate the audio change. The script rejects any output/metadata/report path that aliases the audio and stages the VTT before atomic replacement. Missing VTT alone is not permission to rewrite audio.

## Intentional changes to *published* audio

This is a separate, explicitly authorized correction/repair/remix/tempo/regeneration workflow, not VTT generation. Do not rewrite a published final MP3 for a re-encode, re-tag, or normalization alone. When a real speech or sound change is necessary, preserve the prior master/hash as evidence, apply the smallest justified correction, and in the **same run**:

1. Produce and verify the new final MP3; record old and new SHA-256 and duration. Rebuild a sentence-timed same-stem `.vtt` against **that new final MP3**, with `audio-sha256` exactly equal to its new hash. A previously valid VTT is now stale.
2. In the source note's existing `audio:` frontmatter map, set a **fresh** `cache_version` as a short reason plus date, using only lowercase letters, digits and hyphens, e.g. `correction-20261003`. Check the old value and prior publication history; never reuse or remove an old value. John 1:35–51 already has `correction-20260929` for the Andrew-line repair and its corrected MP3/VTT were published together. Preserve that value until a future audio change, then use a distinct value. Preserve `audio.transcript` as the staged-script path, not the VTT path.
3. Update the sidecar's actual final-audio hash field (`final_sha256` where used, otherwise the schema's final-master `sha256`), `duration_seconds`, and all `transcript_vtt` fields (`transcript_vtt`, `transcript_vtt_sha256`, `transcript_vtt_cues`, `transcript_vtt_flagged_paragraphs`). Update other dependent final-audio fields such as size and narration-only hash when applicable. Verify exact MP3 hash, duration, VTT header/hash, source frontmatter version, and metadata readback as a set before publication. Stop if any member is missing or mismatched.
4. Handoff each changed narration with the exact phrase **`audio changed: publish MP3 + VTT together`**, the new `audio.cache_version`, and old/new audio hashes. In the vault, leave the MP3/VTT as normal-stem `<stem>.mp3` and `<stem>.vtt`; never create versioned vault files. The site sync lowercases `cache_version`, replaces characters other than letters, digits, `.`, `_`, and `-` with `-`, and creates `<slug>.v-<cache_version>.mp3` plus matching `.vtt` in `content/audio`. The version changes media URLs so browser, CDN, and podcast clients fetch the changed pair. The sync accepts a VTT only when its audio hash matches the MP3 being published. Never ship a new MP3 with an old VTT or manually upload versioned names via `rclone copyto`.

For VTT-only backfill, leave the audio and `audio.cache_version` untouched and update only transcript metadata. An older narration missing a VTT is not stale audio.

### Grok character timing as an anchor source

For Grok TTS with `with_timestamps: true`, separately pin the actual provider waveform, request and returned `audio_timestamps.graph_chars`/`graph_times`. Verify character identity against the submitted string after the supported `replace` expansion; speech tags are returned as graphemes but must not create lexical anchors, and a phonetic replacement must project back to its original written source word. Reject missing/mutated graphemes, unexpected tokens and invalid/nonmonotonic timings. Rebase anchors on decoded PCM sample counts, actual inserted gaps and measured music pre-roll, not rounded MP3 container durations. Use the existing builder’s written-unit, render and structural checks; independently test the exact saved mix at opening/middle/ending and selected role transitions with source-blind local ASR. Provider graph text verifies timing provenance, not what was acoustically pronounced. Keep separate receipts for a disputed spelling, selective retake and adopted final, regenerate its VTT and preserve unaffected requests by hash. Exercise tag/replacement projection, an incorrect graph, and a wrong-master VTT binding with real probe files before batch use.

### Site publication handoff

After the verified vault MP3/VTT/frontmatter/metadata set is ready and George has authorized publication, run from `/Users/ga/code/coptic-corpus/stgeorge-lessons`:

```sh
SYNC_REUSE_LOCAL_AUDIO=1 npm run sync  # or plain npm run sync
rclone copy ./content/audio r2:logos-audio/audio --progress
npm run check-remote-audio          # must say "remote audio OK"
npm run build-podcast
```

The sync itself generates the versioned MP3/VTT files under `content/audio`. Do not create them in the vault or use `rclone copyto` for a manually named version. `npm run audio:upload-and-verify` may replace the separate upload and remote-check steps: it uploads, checks remote objects, and runs verification sync in one step. A failed `check-remote-audio` means **not ready to publish** because a site/feed audio URL is missing from the media server or differs in size from the local published file. Leave commit and push to George. Plain `npm run sync` now probes each published MP3 for duration, even when old metadata has no `duration_seconds`; `SYNC_REUSE_LOCAL_AUDIO=1` only makes sync faster by reusing unchanged published copies, and still detects a changed vault MP3 whose VTT matches it. It is not needed to preserve durations.

## How to build it

Use `scripts/make_narration_vtt.py`. Per-book scripts call it. Do not reimplement timing.

For new production, reconcile source views before synthesis: extract the builder's written units with `extract_written_units`, compare their ordered normalized text against staging's retained written units, and report missing, extra or reordered source identities. Check exclusions against `references/workflow-source-policy.md`; a builder/parser mismatch does not authorize narrating a visual-only section. Use a reviewed shared retained-unit view when the source shape needs additional filtering. The existing `written_unit_exclusions` mechanism permits heading exclusions only; do not use it to conceal omitted substantive paragraphs. If the installed builder cannot represent the legitimate retention policy, resolve and test that capability before production. Regression-test retained units beginning with lowercase conjunctions or negations through staging and `extract_written_units`, both with and without Greek display text. Greek-removal cleanup must preserve meaningful English even when no Greek was removed; unconditional leading-word stripping can silently corrupt a Scripture continuation. Preserve the failing exact-word fixture while qualifying a fix, rather than deleting expected words to make extraction pass. Keep the canonical Markdown unchanged and preserve the full excluded-unit rationale in the operation manifest.

```sh
python3 scripts/make_narration_vtt.py \
  --source /path/note.md \
  --audio /path/stem.mp3 \
  --assembly /path/assembly.json \
  --output /path/stem.vtt \
  --metadata /path/stem.tts-metadata.json \
  --expect-sha <sha256 of the final MP3>
```

Assembly JSON:

```json
{
  "narration_offset_seconds": 0.0,
  "paragraphs": [
    {
      "pause_after_seconds": 1.0,
      "fragments": [
        {"path": "/abs/chunk.mp3", "pause_after_seconds": 0.0, "tempo": 1.0}
      ]
    }
  ]
}
```

- Offset is `0` for dry audio. With a music bed it is the pre-roll or intro the mix actually applied, normally `2.0`.
- `tempo` is an ffmpeg `atempo` factor applied after the probed file. Leave it at `1.0` when TTS speed is already in the saved fragment. Effective duration is `ffprobe(path) / tempo`.
- A pause on a fragment sits inside a multi-chunk paragraph window. A pause on the paragraph sits between windows.
- Probe each fragment as concatenated. The rebuilt timeline must match the final MP3 within `0.5 s`. If planned pauses are absent from the audio, drop them and say so. If no reconstruction lands within `0.5 s`, align the whole final MP3 as one window and say so.
- Preserve a leading heading/paragraph silence as a measured fragment in the first written unit's window, while keeping `narration_offset_seconds` equal to the actual music preroll. Attach later measured pause files to the preceding unit's `pause_after_seconds`; probe the post-debreath concatenated fragments, not the originally requested clip durations. This preserves source-unit count and reconstructs the real assembly without silently folding paragraph silence into the music offset.
- Verify the inclusive end of the final master, not a fixed-length sample that stops before its last words. When intro/outro music causes sparse broad-window STT, retain that diagnostic result and retry a shorter inclusive final window; a retry with `no_speech_threshold=None` still needs independent written-token overlap against the last cue. Do not treat merely nonempty STT as evidence that the ending was verified.
- Do not change the audio to fit the transcript.

The concat demuxer drops files whose codec does not match the first entry. A list that interleaves MP3 speech with a PCM WAV silence will silently omit the pauses. Trust the measured final duration, not that list.

For productions whose fragment cache was pruned but ordered staging and a complete generation status remain, use the script's `--manifest MANIFEST --generation-status STATUS --session N --report REPORT` mode instead of `--assembly` (and omit `--metadata` until the verified VTT is published). This maps canonical written sentences through the staged manifest to word timestamps recognized from the **final MP3**. Require global alignment, per-sentence coverage, source wording, exact final audio SHA, and first/middle/last spot checks. Preserve Scripture blockquote verses as separate written sentences, omitting unspoken `<sup>` verse numerals and Markdown `>` markers. Do not substitute a scratch WAV for the published MP3: identical duration is not identical hash. A changed fragment requires a verified new final master and a newly timed VTT in the same publication.

Inside each window, run faster-whisper (`medium.en` if available, else `small.en`) with `word_timestamps=True`. Align recognized words to the written sentences by token sequence alignment: lowercase letters and digits, insertions and deletions allowed, `st` equivalent to `saint`, Latin diacritics folded for alignment only. The recognizer supplies times, never cue text. For sentence timing, do not require the source/manifest coverage threshold (85%) as an exact-token threshold: proper-name and transliteration variants can lower lexical alignment while the remaining recognized words still locate sentence starts. Use word-anchored partial alignment when at least 70% of the paragraph's written tokens align; preserve each sentence's written cue text and derive times from recognized matching-word timestamps. Keep global source/staging coverage thresholds unchanged.

Treat timing accuracy as its own gate, separate from lexical agreement. For every cue, report whether its first matched word is an early anchor (one of the first three written tokens), a late anchor, or absent with estimated/interpolated start; include the first-anchor token offset and preserve this evidence in the builder report. A late anchor is not a validated near-onset boundary. Do not treat a paragraph-level 70% alignment score as proof every sentence start is close. Allow a minority of estimated starts, but disclose their count and identities; never accept character-proportional timing for an entire paragraph as verified timing. Keep cue order/bounds and final-cue coverage hard. The operational target is most cue starts within about one second of audible sentence onset; a suggested calibration target is >=90% within +/-1.0 s on a manually annotated representative set. This is a target to validate, not an established builder guarantee or a per-file acceptance claim until the calibration set and measured results are recorded. Until calibrated, report only mechanically measured facts and limitations. Keep first/middle/last text spot checks as transcription evidence, not as a measurement of start-time error; validate boundary accuracy separately on a representative sample or with hash-bound listening/annotation evidence.

Every cue stays inside its paragraph window. Cues move forward and do not overlap. Times are `HH:MM:SS.mmm`.

## Verify, or do not publish

Fail closed. Do not write the VTT into the canonical audio folder, and do not update metadata, unless all of these pass:

- The file parses as WebVTT. Cues are numbered `1..N`, move forward, and do not overlap.
- The last cue ends within `1.5 s` of the final MP3 duration.
- Every spoken written sentence has exactly one cue, in order.
- `audio-sha256` equals the SHA-256 of the final MP3 as saved, and the MP3 hashes before and after VTT generation are identical. If the hash changes, do not write/replace a VTT or update metadata.
- Spot-check the first, a middle, and the last cue: decode the final MP3 with `-ss` after `-i` for the cue length, transcribe it, and require at least 70% token overlap with the cue text. This is a text-overlap check only; it does not verify that the cue start is within one second of the audible onset.
- Report direct word-anchor versus estimated/interpolated sentence-start counts and identify the unanchored cues. Do not claim a measured within-one-second rate unless the start offsets were checked against a manually annotated or otherwise independently verified reference set.
- To establish a corpus-level timing claim, maintain a representative, manually annotated calibration set across books/voices/source forms; compute the fraction of cue starts within +/-1.0 s using code, report sample size and coverage, and revise the target only from measured evidence. The suggested >=90% target is provisional until this evaluation exists.

On success, set these metadata fields and no others unless the run already owns them:

- `transcript_vtt`
- `transcript_vtt_sha256`
- `transcript_vtt_cues`
- `transcript_vtt_flagged_paragraphs`

## Tests

From the skill `scripts/` directory:

```sh
python3 -m unittest test_make_narration_vtt.py
```

The suite covers sentence splits (`St.`, `cf.`, `v.`, `vv.`, `e.g.`, `i.e.`, verse references, quotations), alignment of `1:14` against `1 verse 14` and dropped Greek, dry / `2.0 s` pre-roll / intro offsets, multi-chunk paragraphs, tempo scaling, dropped planned pauses, escaping, and the no-audio-write regression: mid-run MP3 hash changes fail before VTT/metadata publication and never remove an existing VTT.
