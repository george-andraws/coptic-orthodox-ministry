# Selective Bible-study audio revisions: verse labels and role-specific pacing

Use this pattern when George approves the overall cast but requests a narrow audio revision, such as removing spoken verse numbers or adjusting only one role's pace.

## Scope discipline

1. Identify the exact session and role being changed.
2. Preserve every unrequested session and role. Record SHA-256 hashes for control-session final audio, narration-only audio, and metadata before the revision, then confirm the same hashes afterward.
3. Preserve the prior target-session artifacts in a clearly named revision-backup directory before overwriting canonical files.
4. Do not regenerate accepted performances when a deterministic post-process can make the requested change.

## Spoken verse-number policy

Visible Scripture verse numbers belong in the Markdown source, but do not narrate labels such as `Verse 1`, `Verse 2`, and so on unless George explicitly requests them.

Strip verse labels only at Scripture staging boundaries. Do not remove natural commentary prose such as “Verse 3 places the Word…” because that sentence is part of the study explanation, not a Scripture announcement.

A safe staging transformation is:

```python
re.sub(r'^Verse\s+\d+\.\s*', '', scripture_segment).strip()
```

Apply it only to segments already classified as Scripture or direct Scripture dialogue. Do not run it globally over commentary.

## Role-specific pace adjustment

When the voice performance is approved but one role is slightly slow, prefer pitch-preserving tempo adjustment over spending credits to regenerate that role. FFmpeg `atempo=1.1` is appropriate for a requested 1.1x increase:

```bash
ffmpeg -v error -y -i input.mp3 -filter:a atempo=1.1 -ac 1 -ar 44100 output.wav
```

Use distinct cache filenames such as `-atempo-1.10.wav`; otherwise a previously cached normal-speed WAV can silently defeat the revision. Apply the filter only to the named role and session. Keep Scripture or character voices at 1.0 unless separately requested.

Regenerate only text-dependent chunks whose spoken text changed. In the validated John 1:1-18 revision, the Scripture chunks were regenerated without verse labels while the accepted Kore narration chunks were reused and accelerated during assembly.

## Approved ongoing Gospel of John standard

The Session 1 evaluation settings are now the production baseline for **every Gospel of John session**:

- Kore narrates study commentary and is assembled at pitch-preserving `1.1x`.
- Scripture narration and all character/dialogue voices remain at `1.0x` unless George explicitly changes a role.
- Visible verse numbers remain in canonical Markdown, but Scripture and direct-dialogue audio never announces `Verse N`.
- Natural commentary references to verses remain untouched.
- The current John production uses no music or sound effects.

Apply these rules on the first production pass for future sessions rather than treating them as later repairs. Metadata must record the role-specific speeds and `spoken_verse_labels: false`.

## Verification gate

Require all of the following before delivery:

- regression test proves verse labels are absent from Scripture staging but legitimate commentary references remain;
- every revised Scripture chunk is transcribed individually;
- no transcript contains `verse` followed by a number or number word;
- Scripture chunk hashes match the revision manifest;
- measured original-narration duration divided by adjusted-narration duration is within tolerance of the requested speed, for example 1.1 ± 0.015;
- metadata records role-specific playback speeds and `spoken_verse_labels: false`;
- final MP3 is decodable, non-empty, and matches its metadata hash;
- beginning, middle, and ending full-audio transcript spot checks pass;
- control-session hashes are identical before and after;
- source frontmatter duration, status/index notes, and daily assistant log are updated only after verification.

## Validated reference cases

### John 1:1-18

Removing labels from 18 Cedar Scripture chunks and applying pitch-preserving 1.1x tempo only to Kore commentary reduced the final duration from 23:23 to 21:16. Chunk-level transcription detected zero spoken verse labels, measured narration speed was 1.10007x, and John 1:19-34 remained byte-for-byte unchanged during that scoped revision.

### John 1:19-34

The same standard was then applied to Session 2. Thirty Scripture/direct-dialogue chunks across Cedar, Ash, and Sal were transcribed; zero spoken verse labels were detected, aggregate WER was 0.93%, and measured Kore tempo was 1.09998x. Final duration decreased from 26:01 to 23:37, while Session 1 remained hash-identical. George then confirmed Kore at 1.1x is the standing standard for all Gospel of John sessions.
