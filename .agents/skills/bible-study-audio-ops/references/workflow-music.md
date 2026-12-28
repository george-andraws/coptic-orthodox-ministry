# Music — conserved operational rules

MUST apply these instructions when this branch is selected. This is a lossless move from the original core, not an optional historical archive. The compact core controls scope, authorization, and book-specific policy precedence; no branch relaxes its gates. Read the applicable linked procedure before using it.

## Coverage blocks

- A196–A209: original lines 196–209
- A224–A227: original lines 224–227

<!-- CONSERVED A196-A209 BEGIN -->
## Custom music beds and corpus-wide remix releases

Treat the composition and the sound recording as separate rights objects. Before mixing a third-party recording into distributable audio, verify that the exact performance and recording permit synchronization, adaptation, redistribution, and the intended commercial or public use; a public-domain composition, free download, stream, or archive copy does not establish recording rights. Record the work and movement, performer/ensemble, source URL, license text or grant, attribution requirements, and source-file hash in the production metadata. When George explicitly states that the recording is used with permission and directs publication, treat that as supplied authorization for the requested release unless contrary evidence exists; record the authorization and flag only genuinely missing scope or attribution details rather than inventing an unresolved clearance gate after publication. A private audition may use a non-production source only when it is clearly labeled private and never promoted into canonical or published masters.

Translate George's mix direction into an explicit timing contract before batch work: music start, narration start, music stop, gain, ducking, fade-in, fade-out, loop policy, and whether the stop is abrupt. His explicit contract overrides the default two-second pre-roll and intro/outro policy. Do not silently add ducking, fades, normalization, or limiter behavior that changes the requested balance. Screen the exact candidate recording for source fidelity before spending time on the mix: verify codec, sample rate, channels, bitrate, and duration, then listen to representative quiet and loud passages for archival noise, distortion, room defects, and compression damage. Prefer a clean modern performance over a historically important but audibly degraded recording when the music supports contemporary narration.

Render and verify one representative licensed sample first when the requested full-level overlap could mask narration; report the intelligibility risk plainly, but do not substitute a different mix without approval. For a full-level/no-ducking audition, mix without normalization, measure the raw overlap peak, and apply no gain change when adequate headroom remains; if clipping would occur, stop and present the measured conflict rather than silently attenuating either source. Verify narration onset with local word-timestamp STT, probe short windows immediately before and after every hard music cut, and report the actual timings. A technically correct timing contract does not excuse poor source quality: if George rejects the recording quality but approves the rest of the sample, keep the narration and mix contract fixed and replace only the music source.

For a corpus-wide remix and reupload, gate the batch on the current canonical narration corpus, not merely the existence of MP3s. Require every requested session to pass the owning structural, role-attribution, metadata/hash, duration, and STT checks before remixing; quarantined or failed sessions block publication rather than falling back silently to stale masters. Freeze narration-master hashes, derive the exact requested session manifest, apply the same licensed source and timing contract deterministically, then verify every final with timeline probes at music start, narration onset, and music stop plus beginning/middle/end STT. Upload only after the output count equals the manifest count, then verify remote object count, bytes, checksums, public range responses, and player URLs.

When revised audio replaces bytes previously served under stable media URLs, assume intermediary caches may retain the old object. Prefer immutable object keys derived from the verified final hash or an explicit release version, upload those aliases, and update source frontmatter, generated manifests, player URLs, and podcast enclosures to the same key in one release. Rebuild every dependent artifact, then verify both storage-side checksums and public ranged responses against the local file size and container signature for the entire requested manifest. A cache-busting query is a useful diagnostic probe, not a durable publication strategy.

Update source frontmatter only after the final mix verifies. Preserve the book-local schema and record the exact music credit, performance/source, license, timing contract, mix policy, duration, transcript, and final hash in the canonical metadata record; refresh dependent source hashes and rerun the corpus verifier after metadata changes. Never write a recording credit or license inferred only from the composition title.

<!-- CONSERVED A196-A209 END -->

## Reconstruct an accepted mix before adapting a runner

1. Read the exact target's accepted metadata and the implementation that produced it. Use adjacent recordings only as implementation references, not authority for the target's mix. Resolve any disagreement before synthesis; distinguish configured defaults from the effective durations recorded for the accepted output.
2. Hash and probe the exact bed with `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 <bed>`, then require full decode with `ffmpeg -v error -i <bed> -f null -`. If the historical path moved, establish byte identity by hash rather than filename. Compute source-duration caps explicitly: a nominal thirty-second outro can actually be shorter because the recording ends earlier.
3. Freeze the effective intro/outro durations and gains, fade positions, narration delay, loop policy, `amix` duration/normalization behavior and limiter. Preserve these explicitly in the adapted runner; do not inherit a neighboring chapter's zero-preroll treatment or the generic runner's longer outro. Check the measured final-minus-narration duration against the preserved offset without changing speech tempo.
4. Once George confirms rights for the exact recording and intended synchronization/distribution scope, record that supplied authorization bound to the bed hash. Resolve only genuinely missing scope or attribution, not the same clearance question again; rights approval does not independently authorize a wider release.
5. Before any live provider request, run a no-network dry-run over the frozen source, reviewed payload hashes/cast, bed hash/decode, exact mix contract, scratch-only output paths and preservation controls. Preserve reviewed payloads verbatim when only the production adapter is changing. A dry-run validates staging, not synthesis, listening quality or canonical acceptance; keep old canonical bytes protected until the required final-artifact gates pass.

<!-- CONSERVED A224-A227 BEGIN -->
## New-series sound-design and mastering research

When George asks to design, compare, or audit the sonic treatment for a new reverent Bible-study podcast/audiobook, use `references/reverent-spoken-word-sound-design-and-mastering.md`. It distinguishes podcast LUFS/true-peak delivery from ACX RMS mastering; recommends dry, unmasked Scripture; covers mono/stereo, dynamics, silence/fades, room-tone and ambience risks, accessibility, licensing, and a controlled A/B/C pilot. Treat its numerical pacing and LRA bands as provisional house style rather than platform mandates. Do not retroactively replace an already approved book-specific bed, voice, or no-music baseline without George's direction.

<!-- CONSERVED A224-A227 END -->

