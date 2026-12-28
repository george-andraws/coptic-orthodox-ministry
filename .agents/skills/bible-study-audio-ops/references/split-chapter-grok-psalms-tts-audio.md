# Split-chapter Grok/Psalms TTS audio workflow

Captured from the 2026-06-27 Genesis 16/17 audio generation session.

## Trigger
Use this when generating or verifying missing Grok/xAI TTS audio for a Bible-study book where old combined studies may have been superseded by split chapter studies.

## Key lessons

- Do not derive the source set from filenames alone. Genesis had all three of these at once:
  - active `Genesis 16 - ...md`
  - active `Genesis 17 - ...md`
  - archived `Genesis 16-17 - ...md`
- Treat notes with `publish: false` or frontmatter `type` beginning with `archived` as inactive for missing-audio coverage, even if matching audio artifacts exist.
- Confirm the canonical project index when a split/merge happened. In the Genesis session, the index explicitly marked Genesis 16 and 17 as active and the combined 16-17 note as archive-only.
- Coverage should compare only active source-note stems against required artifacts in `audio/`:
  - `<stem>.mp3`
  - `<stem> - narration-only.mp3`
  - `<stem>.tts-metadata.json`
- Do not add `.vtt` to this missing-audio comparison. A missing `.vtt` is transcript backfill pending under `references/narration-webvtt.md`, not a reason to regenerate.
- If a prep/verify script includes all top-level `*.md` notes, patch it to skip inactive notes before running the batch.

## Script pitfall
When patching Python regex strings that include both quote types, use double-quoted raw strings, for example:

```python
if re.search(r"^type:\s*[\"']?archived", fm, re.M | re.I):
    return False
```

Avoid single-quoted raw strings containing an unescaped `'` inside a character class.

## Long-running generation monitoring

- The Grok generator may produce no parent-process stdout until a child process completes.
- Empty per-file logs at startup do not prove a hang because subprocess stdout is written only after the generator process returns.
- Check the process tree for child `generate_ezra_grok_tts_with_pauses.py` processes and check `audio_fragments/<slug>/` for part files before interrupting.
- Final verification remains mandatory: run the book verifier to confirm zero missing-after coverage, 2.0s preroll delta, differing final/narration hashes, expected pause counts, no staging leakage, and patched source frontmatter durations.
