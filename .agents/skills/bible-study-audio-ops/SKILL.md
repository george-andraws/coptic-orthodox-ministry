---
name: bible-study-audio-ops
description: Generate, repair and verify Orthodox Bible-study narration.
version: 1.0.54
metadata:
  hermes:
    category: note-taking
    tags: [bible-study, audio, tts, grok, xai, psalms-bed, obsidian]
---

# Bible Study Audio Operations

## Scope and standing authority

This skill owns Orthodox narration, not drafting: generation/repair, casting, review, VTT, resume, installation, archival, delivery and publication handoff. For multi-run audio status and cleanup reports, follow `references/workflow-diagnosis.md` → “Cross-run production status audit”: distinguish scheduled collection, live execution, idle authorized work and explicit holds; report verified stages and dependency-bound cleanup without requesting already-granted continuation authority. For book-recency/narration reports, use `references/published-corpus-missing-audio-audit.md`: deliver the requested in-chat book table, preserve the study cohort and oldest-update ordering, and separate flagged stale, missing, verified current and needs-review audio. Old recording age alone is not staleness; reporting authorizes no regeneration or site writes. For lesson migrations, preserve explicit stale status through inventory, selection and freeze: catalog `narration: earlier` represents canonical `audio.status: stale`, not needs-review. Under authorized regeneration, rebuild stale speech from current canonical text rather than requiring it to match obsolete captions; retain independent cast/mix holds. Use the recurring-migration diagnostic procedure in `references/stale-audio-policy-regeneration.md`. For “why stale / how much changed” investigations, follow `references/stale-audio-policy-regeneration.md` → “Read-only text-versus-recording audit”; separate explicit stale flags, authenticated synthesis inputs, commentary revisions and shifted Scripture boundaries. Finalize text before TTS unless rough audio is requested; sync mirrors only when authorized. Separate take approval, remaining synthesis, local installation and publication. Complete-and-install includes study Markdown audio metadata/links, not prose rewriting. Resolve parser limitations in an isolated source adapter or explicit reference map; never rewrite canonical study prose, verse labels or Christ-span markup merely to make preparation pass. Verify the adapter against the unchanged ordered source before synthesis. Website sync/commit bans do not block authorized private archival; explicit cloud-access/upload bans do. Retain unique inputs pending safe backup. Bind each action to current scoped authority; reading instructions/planner output grants none.

Freeze full canonical source/protected-control bytes before dispatch, immutable operation manifest and separate atomic run state. Preserve Scripture, study body and non-audio YAML bytes, not merely retained spoken extracts. Qualify the installed source-to-synthesis-to-install path; a saved prompt or tested selector is not a working producer. When George reports repeated empty recurring runs, repair one durable claim-to-closeout entry point and test by firing the actual job; report it as running until its completion result verifies production, never as fixed merely because a dry plan is nonempty. Independently compare the spoken plan with the published body: silently dropped source blocks are tooling errors, not content or casting holds. Do not invent runners or whole-body backups. Unknown/conflicting scope, source shape, approval or capability stops for investigation. An accepted routing label is not parser/attribution proof. Recovery MUST-LOAD `references/legacy-audio-recovery-and-frontmatter.md`: diagnose archived/non-MP3 finals before missing-only synthesis; metadata-only scope permits no media, logs, sync or publication. For existing-but-uninstalled lesson audio, join a bounded final-media inventory to canonical notes and exercise the publisher selector; report copied, metadata-complete and selector-confirmed counts separately. Matching filenames alone never justify guaranteed next-sync pickup, especially when a canonical note is unreadable.

When George conditions continuation on the chat using a named model/provider, verify the current reasoning runtime before any production or installation action and stop on a mismatch. Keep chat-model identity separate from TTS provider/voice: Ara synthesis or an old session record does not establish the active chat model, and a runtime switch requires fresh confirmation rather than repeating the earlier identity. If George explicitly requires request-and-response inspection, request-side logs alone leave that gate unverified: disclose the missing evidence and stop before production rather than treating a matching request as confirmation. A saved reasoning setting likewise does not prove the current request's effective effort.


Before any action, MUST-LOAD `references/operating-rules.md` and `references/provider-and-caption-rules.md` in full. They continue these standing rules for all operations, including audio-only. Apply each condition only within its stated scope. Preserve the approved cast, source, authorization boundaries, review, installation and recovery requirements. Stop if either file is unavailable.

Publication separately MUST-LOAD `references/workflow-publication.md`: translation/recording rights, frozen filenames/bytes/hashes, historical MP3/raw-VTT retention accepted by validators, exact sync selection and external readback. Changed-audio releases need a never-reused cache version and newly timed MP3/VTT together; explicit no-VTT preserves subtitle bytes, omits stale references and still needs publication authority. After audio/source finalization MUST-LOAD `references/pasakh-audio-readiness-maintenance.md`; refresh authorized evidence or report pending. Report vault installation separately from live-page availability; neither local acceptance nor cast-page authority grants hosting, site sync, commit, push or deployment.

## Route before any side effect

Resolve operation/targets from canonical bytes. Persist mode/source shape, additive branch IDs, required-path hashes, actual load/reload evidence and capability receipts. MUST-LOAD the baseline and every matching `references/routing-contract.json` group via `skill_view(name='bible-study-audio-ops', file_path='references/<file>')` before acting. Reload exact `[SKILL_PRUNED]` content through real skill_view; `skill_view_prune` does not exist. Before submission or installation, reconcile the actual retained owner instructions with the next gate; a prior load lost to pruning is not current guidance. Use the existing topical owners as the route checklist rather than adding a book-specific skill or parallel policy card. Missing context blocks side effects. Each worker loads core and the next operation's complete required union once while retained; reconcile after compaction/source changes. Do not reload every historical skill or repeat unchanged reads in lieu of advancing that gate. A loaded list or `loaded: true` proves neither reads nor compliance.

### Mandatory baseline — every operation (except tested `audio_only`)

MUST-LOAD `references/routing-contract.json` → `groups.baseline` in full, not only the contract. Tested `audio_only` substitutes `audio_only_profile.baseline`. Add all applicable groups and prose-mandated owners; no load is waived.

### Additive MUST-LOAD matrix

`references/routing-contract.json` owns additive loads. Apply all inspected conditions, reconcile missing flags and reject unsupported shapes. Tested `audio_only` is no generation shortcut.

| Condition / operation | Additive groups |
|---|---|
| generate_missing / regenerate | generation + missing_audio; explicit regeneration authority |
| selective repair, cuts, role/tempo correction, STT ambiguity | repair |
| remix, any bed, custom recording, mix/mastering | music; remix needs authority |
| vtt_only | baseline; immutable audio, no TTS/remix; add inspected branches |
| audit / missing triple / player / stale metadata | missing_audio; diagnose before synthesis |
| cast_plan / audition / characters / performance annotations | casting; auditions also delivery; never full production authority |
| prophetic / continuing divine / memoir / nested carrier | casting + prophetic; repair for retrofit |
| scoped edition/cast/pace transition | casting + edition; john_edition only for actual John scope |
| Christ spans / inline Scripture / commentary quotations | semantic_routing; semantic review |
| next-N / whole-book / sequential or approved parallel / partial / lock / resume | batch_resume |
| cloud bytes / hydration / Drive / snapshot sync | cloud_snapshot; publication remains inert |
| actual direct Gemini | gemini_direct |
| actual xAI / OpenAI / OpenRouter route | xai / openai / openrouter respectively |
| approved fallback | fallback + actual provider; unknown provider stops |
| approved legacy Psalms / Joshua bed family | psalms_pipeline / joshua_pipeline; music for bed, never book-name inference |
| overview | overview; semantic_routing for inline quotes |
| storage / migration / archive / dedup / deletion | storage |
| delivery / requested final or sample player | delivery |
| publication / approved handoff | publication |
| provider/sonic research | research + applicable provider/cast/music |
| support lookup | support_index; never whole-body fallback |

`routing-contract.json` → `source_shapes` owns routing labels, not parser/attribution proof. Mixed forms require all observed branches/flags. Review new/malformed forms against exact complete-source fixtures before production; JSON acceptance proves neither parsing nor theological attribution.

## Capability, verification and maintenance

Every route MUST-LOAD `references/baseline-operation-gates.md`: B1–B8, immutable manifest, runtime preparation and generator capability stay binding. Prose-mandated owners supplement planner output; summaries never replace actual loads/reloads. Current scoped registry overrides historical John examples: preserve Sessions 1–11 Kore/Cedar, later Ara/Orion/Altair only where approved. Missing caches grant no recast.

From `scripts/`, using the installed project venv:

```sh
/Users/ga/.hermes/hermes-agent/.venv/bin/python -m unittest test_audio_skill_contract test_make_narration_vtt -v
/Users/ga/.hermes/hermes-agent/.venv/bin/python audio_skill_contract.py --coverage
/Users/ga/.hermes/hermes-agent/.venv/bin/python audio_skill_contract.py --manifest /absolute/path/to/routing-input.json
```

Fold apostrophes into VTT alignment tokens before scoring. `Letter's` must match spoken `letters`; splitting it into `letter` + `s` fails a correct heading at 0.60 and blocks the spot check. Do not lower `SPOT_MIN` to hide that split.

Treat `Sts.` as an abbreviation and `sts`↔`saints` as equivalent alignment tokens. When the sentence splitter isolates `Sts.` as its own sentence, it becomes a one-word cue whose spot check fails against the following name. Fix the boundary in the builder and add a test; never edit the written view or lower `SPOT_MIN` to pass it.

Offline tests prove routing/preservation, not compliance, attribution, entitlement or readiness. `references/conservation-map.json` binds history; authorized evolution requires exact-delta provenance, never refreshed historical hashes. `references/core-policy-moves.json` binds active owners to the maintenance baseline. Backup: `/Users/ga/.hermes/audio_cache/audio-skill-refactor-20260929/`; restore a verified applicable package, never regenerate audio for rollback.

Fix future lessons in existing owners outside conserved blocks. Keep standing gates/routing here; before shortening, prove destination/route coverage, update move/reuse evidence and run unchanged size/planner/preservation gates. Never raise limits, regrow core, create a new skill/universal runner or bury operative policy in history.
