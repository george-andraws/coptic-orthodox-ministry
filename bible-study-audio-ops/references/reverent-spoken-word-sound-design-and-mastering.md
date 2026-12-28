# Reverent spoken-word sound design and mastering

Use this reference when selecting or auditing a restrained audiobook/podcast treatment for Bible-study narration. These are podcast-first recommendations; make a separate ACX master when Audible delivery is required.

## Delivery baseline

- Podcast/RSS master: target **-16 LUFS/LKFS integrated, ±1 LU** and no more than **-1 dBTP**; use **-2 dBTP** for a conservative lossy-codec ceiling.
- Keep a 24-bit WAV archive. For RSS, Apple accepts mono and stereo and recommends 64–128 kbps mono or 128–256 kbps stereo at 44.1/48 kHz; AAC is preferred over MP3 at the same bitrate.
- Use mono for entirely dry spoken word. If a motif or transition has meaningful width, deliver a stereo file with all speech centered and verify mono compatibility. Keep channel format consistent across the series.
- Do not conflate LUFS with ACX RMS requirements. A separate ACX master should meet -23 to -18 dB RMS, peaks under -3 dB, noise floor no higher than -60 dB, 44.1 kHz, and 192 kbps+ CBR MP3.
- Loudness normalization governs programme average, not constant within-program level. Preserve natural vocal dynamics; use LRA only as a full-episode production diagnostic. EBU cautions against LRA on programmes under one minute.

## Diagnose headroom before proposing gain changes

1. Freeze the exact selected lossless and encoded master hashes, then measure both before proposing processing. For a measurement-only FFmpeg pass, run `ffmpeg -hide_banner -nostats -xerror -i AUDIO -af loudnorm=print_format=json -f null -`; retain stderr and the `input_i`, `input_tp` and `input_lra` fields. The null output writes no replacement audio; output-side normalization statistics do not describe the unchanged input.
2. Distinguish native sample peaks, reconstructed intersample peaks and audible distortion. Positive dBTP establishes a headroom risk, not proof of audible clipping or proof that attenuation repairs existing waveform damage. Preserve independently measured evidence and the exact toolchain rather than inferring listening quality from a number. For corroboration, count full-scale rail samples in native integer PCM and decode the encoded master to floating-point PCM (`ffmpeg -nostdin -v error -xerror -i AUDIO -ac 1 -ar 24000 -f f32le -` for a matching mono 24 kHz source), recording maximum absolute amplitude and samples above unity; integer decoding can hide overs by clipping them. Zero rail/over-unity samples does not refute a reconstructed intersample peak. To locate an explanatory sample, retain the frame-peak log from `ffmpeg -hide_banner -nostats -v verbose -xerror -i AUDIO -af ebur128=peak=true:framelog=verbose -f null -`, select a reported FTPK window, and extract surrounding complete speech from the unchanged lossless source. Bind the excerpt to parent frames/hash and give a clip-relative peak time; label it unprocessed and explain that listening illustrates possible harshness, not a true-peak measurement.
3. Base a gain-only proposal on the measured lossless source, intended delivery ceiling and encoding margin, not a fixed attenuation copied from another recording. State the expected integrated-loudness change alongside headroom: gain reduction lowers LUFS by approximately the same dB amount, so a peak-safe candidate may fall below the podcast loudness target. Do not call that tradeoff full mastering compliance or silently add compression/limiting to compensate.
4. Resolve any missing processing authority separately from already accepted wording. Once authorized, derive a new immutable candidate from the original lossless source rather than repeatedly transcoding MP3; verify actual encoded true peak, loudness and unchanged timeline before promotion. Keep the proposed gain and predicted ceiling labeled unverified until that candidate has been rendered and measured. Carry occurrence-specific wording approvals forward without reopening the same sounds, while binding final VTT and installation evidence to the new master hash.

## Execute and verify authorized gain-only changes

1. Bind the processing approval to the selected source/assembly hashes, target set and ceiling. Measure siblings individually and leave compliant masters unchanged; authorization for affected masters does not mean attenuate the whole collection. Retain source full-scale-sample findings as separate observations, not proof of audible distortion and not cleared by lowering gain.
2. Derive each candidate once from protected lossless PCM. Use `factor = 10 ** (gain_db / 20)` with strictly negative gain; preserve sample rate, channels, frame count, ordered speech extents and exact pause lengths. For 16-bit input archived as 24-bit PCM, verify decoded signed samples equal `round(input_sample * 256 * factor)` throughout and original zero pauses remain zero. Higher bit depth reduces new quantization error; it does not restore lost source precision. Test signed extrema, zeros and rejection of nonnegative gain before processing real masters.
3. Before auditing assembly joins, inspect each WAV's sample width, channels and sample rate independently; gain-adjusted archive PCM may be 24-bit while its source is 16-bit. Compute bytes per frame as `getsampwidth() * getnchannels()`, never a hard-coded two bytes. Walk the frozen timeline in frames: require each next start minus the previous end to equal the declared pause, read exactly that pause and speech extent using the current file's bytes per frame, verify declared digital-zero pauses where applicable, and require the final end to equal the complete frame count. Measure native rail samples against the original integer source's own bit depth, not the attenuated archive; otherwise changed containers can invalidate byte counts or hide the source observation.
4. Encode a new versioned delivery file, then measure both lossless and encoded outputs with `ffmpeg -nostdin -hide_banner -nostats -v info -xerror -i AUDIO -af ebur128=peak=true -f null -`. Preserve the final summary's integrated LUFS and true peak with media and meter-log hashes. Allow a small explicit headroom margin for rounding/codec reconstruction and bound any retry; derive every retry from the original PCM, not the previous encode.
5. Decode the delivery file to floating-point PCM and verify finite samples, content-frame coverage, alignment and per-speech-unit similarity to the scaled lossless source. Correlation is an encoding-integrity diagnostic, not lexical or listening acceptance. Inspect encoder padding explicitly: accept only a bounded, measured, near-silent end-only tail under the selected format's policy, never by truncating unexplained extra frames or tolerating missing content. If one encoder fails this proof, test another encoder from the same verified WAV and re-run the complete proof; do not weaken checks to fit its output.
6. Write a per-master receipt with original and candidate hashes, actual gain, before/after peaks and loudness, sample/timeline proof and unchanged independent findings. Preserve source takes and prior wording approvals. Bind VTT work to the new MP3 hash and continue authorized finalization without another generic approval; processing approval alone grants no installation or publication authority beyond the existing task scope.

## Source-rail listening diagnostics

1. If a source-rail observation remains an actual unresolved listening gate, extract contextual clips from the exact selected delivery MP3, not an earlier source or superseded encode. Retain the original rail frame indices separately, map them to the decoded delivery timeline using the verified alignment, and clamp excerpts to real content bounds. A rail sample alone is not grounds to reopen accepted audio.
2. Bind each clip to the parent MP3 hash, decoded frame extent, clip hash and all clip-relative event offsets. Combine nearby rail samples into one contextual question rather than presenting every sample as a separate defect.
3. When making a short review reel, record each clip's cumulative start frame including separator silence, derive reel-relative event times programmatically, and read back the reel to prove each inserted clip is byte-identical to its standalone PCM. Deliver a timestamped guide with stable labels and say what sound to assess, such as a brief crackle or harsh edge, without calling numerical saturation proven audible distortion.
4. Preserve prior wording and gain approvals; ask only about the distinct unresolved sound and keep unaffected studies advancing. Approval of this reel clears only its bound occurrences, not unrelated commentary, VTT, installation or archival gates.

## Scripture-first sound policy

- Default to **no music beneath Scripture**. Fade the bed fully out, leave 0.5–1.0 s of dry space, then begin the passage. After the final word, retain about 0.75–1.25 s before commentary or music returns.
- This is an editorial/accessibility house rule, not a platform requirement. WCAG 2.2 SC 1.4.7 calls for no background, user-switchable background, or background at least 20 dB below foreground speech for prerecorded speech-first audio. BBC guidance likewise recommends cutting/fading music during speech where possible.
- Avoid lyrics, pseudo-liturgical chant, whispered overlays, or emotional sound cues beneath biblical text. Research on concurrent music and cognitive tasks finds lyrics especially disruptive to verbal processing.

## Silence, fades, room tone, and ambience

- Useful audiobook file convention: 0.5–1.0 s clean room tone at the head and 1–5 s at the tail. A restrained series house style may narrow the tail to 1.5–3 s.
- Suggested internal pacing: 0.35–0.6 s paragraph pause; 0.8–1.2 s new section; longer Scripture transition as above. Treat these as starting points, not rigid timing rules.
- Capture 30–60 s of clean room tone in each recording setup. Use it to repair edits; do not use it as decorative ambience.
- Avoid digital-black holes, clicky hard edits, aggressive noise-reduction artifacts, reverberant rooms, fans/HVAC, traffic rumble, literal church ambience, bells, page turns, birds, fire, or other scene-setting effects unless narratively essential.
- Check every final mix in mono, on a phone speaker, on earbuds, at low level, and in a mildly noisy environment. Turning up a masked mix does not necessarily restore intelligibility.

## Intro/outro house style

There is no universal platform standard for intro length. For a recurring reverent study series:

- Opening package: 8–15 s total; 2–4 s motif alone; first substantive sentence by about 10–12 s.
- First episode/season opener: up to 20–25 s only when context requires it.
- Outro: 8–15 s, one closing thought or one call to action, with a 3–6 s tail inside that duration.
- Avoid sponsor-like energy, sensational cold opens, or lengthy credits before the teaching.

## Three restrained treatments

1. **Unadorned Lectern** — centered dry narration, tiny sonic signature only, no music under teaching or Scripture. Best control and most audiobook-compatible.
2. **Threshold Motif** — original 6–8 s instrumental identity, fading before narration and fully absent from Scripture; optional return after the closing reflection. Recommended default.
3. **Sparse Chapter Architecture** — same motif plus one- or two-second section cues; any low texture is limited to framing/closing, at least 20 dB below speech, and never under Scripture. Highest overproduction risk.

## Fair 60–90 second pilot

Use one identical 75 s narration edit for A/B/C: 6 s opening, 18 s setup, 3 s transition, 30 s Scripture, 12 s reflection, 6 s close. Keep the same voice, pauses, EQ, compression, file format, -16 LUFS target, and true-peak ceiling; change only sound design. Render all variants in the same stereo container with centered speech, randomize anonymous labels/order, and test on a normal device plus a phone speaker or mildly noisy environment.

Score each 1–5 and weight: clarity 25, reverence 20, Scripture primacy 20, low fatigue 15, pacing/orientation 10, identity 5, device/mono translation 5. Also collect forced rank, distracting-sound note, perceived Scripture start, and less/same/more-music preference. Technical/legal gates: no clipping, masking, unclear words, mono failure, or undocumented assets.

## Licensing

- Prefer a specially commissioned motif with a written agreement covering composition, master, performers, editing/derivatives, worldwide perpetual podcast/RSS/download/streaming/social use, monetization, trailers, and reissues.
- Otherwise use a production library whose actual license explicitly covers permanent RSS, monetized podcasts, and social clips. Do not assume a consumer streaming subscription, track purchase, credit, nonprofit status, or short duration grants rights.
- Composition and sound recording are separate copyrights; a public-domain composition does not make a modern recording public domain.
- For Creative Commons, prefer CC0 or CC BY with verified provenance and TASL attribution. Avoid ND for podcast beds because incorporation is often an adaptation; avoid NC when monetization, donations, subscriptions, or future commercial use are possible.
- Treat SFX as licensed recordings. Maintain a cue-rights register with asset, creator, source URL, license copy, download date, allowed uses, territory, term, attribution, and timestamps.
- Fair use is fact-specific and has no safe number of seconds.

## Authoritative sources

- Apple Podcasts audio requirements: https://podcasters.apple.com/support/893-audio-requirements
- EBU R 128: https://tech.ebu.ch/files/live/sites/tech/files/shared/r/r128.pdf
- EBU Tech 3342 (LRA): https://tech.ebu.ch/files/live/sites/tech/files/shared/tech/tech3342.pdf
- EBU R 128 s2 (streaming): https://tech.ebu.ch/files/live/sites/tech/files/shared/r/r128s2v2_0.pdf
- ACX mastering requirements: https://www.acx.com/mp/blog/mastering-audiobooks-with-alex-the-audio-scientist
- ACX room tone/spacing: https://www.acx.com/mp/blog/dont-fear-the-reaper
- WCAG low/no background audio: https://www.w3.org/WAI/WCAG22/Understanding/low-or-no-background-audio.html
- BBC hearing-accessibility guidance: https://www.bbc.com/editorialguidelines/guidance/visually-and-hearing-impaired-audiences
- WCAG prerecorded audio-only alternative: https://www.w3.org/WAI/WCAG22/Understanding/audio-only-and-video-only-prerecorded
- Background music and cognition study: https://journalofcognition.org/articles/10.5334/joc.273
- U.S. Copyright Office musical compositions: https://www.copyright.gov/circs/circ50.pdf
- U.S. Copyright Office sound recordings: https://www.copyright.gov/circs/circ56.pdf
- Creative Commons licenses: https://creativecommons.org/share-your-work/cclicenses/
- Creative Commons attribution/adaptation guidance: https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution
- BBC permanent-RSS music guidance: https://downloads.bbc.co.uk/radio/commissioning/Indies_Using_Music_in_BBC_Speech_Audio_Content.pdf
- U.S. Copyright Office fair use: https://www.copyright.gov/fair-use/
