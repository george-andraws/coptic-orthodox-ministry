# Pasakh audio-readiness maintenance

## Source of truth and authority

Canonical site checkout: `/Users/ga/code/coptic-corpus/stgeorge-lessons`; dashboard: `https://orthodoxbiblestudy.com/pasakh/audio-status`. Read the live checkout's `SETUP.md` Audio readiness dashboard section and `scripts/audio-status.mjs` before maintenance because receipt adapters may evolve. Load `orthodox-bible-study-site-updates` for site work. Do not hand-edit `data/audio-status.json`, `quartz/static/pasakh/audio-status.json`, or generated `content/pasakh/audio-status.md` to mark an item done. Fix or refresh verified underlying evidence instead.

Audio generation/repair approval does not grant site publication, sync, commit, or push permission. For authorized narration-only work, finish canonical artifacts and include dashboard refresh pending in the handoff. For authorized publication, include refresh and verification as part of that workflow, preserving unrelated checkout edits. Keep this unlisted maintenance page out of public Updates. Auditions/candidate cast changes alone do not change readiness.

## Finalization sequence

1. Accept the exact final MP3 and requested VTT using the existing audio/VTT gates. Preserve a no-VTT instruction; never backfill just to clear a dashboard row.
2. Complete permitted source frontmatter, metadata and acceptance receipts. Hash the finalized canonical source and final MP3. Keep production-source hash distinct from current published-source hash when frontmatter insertion changed bytes; record exact scope. Harmless metadata changes require dependent receipt refresh and retained-written/spoken identity verification, not TTS regeneration. Do not relabel hashes or clear repair caveats without evidence.
3. Verify a same-stem VTT is discovered by the site's actual `transcriptCandidates()` logic and binds to the accepted final MP3/current source. A `.spoken.txt` transcript is not a timed VTT. Confirm `audio-manifest.json` carries the correct published transcript URL when publication is authorized. Resolve timing caveats through accepted retiming/review before completion; a copied NOTE hash does not prove timing.
4. Use the existing authorized upload/content-sync workflow. Normal sync regenerates readiness automatically. If only dashboard evidence changed and the public inventory is already correct, run `npm run build-pasakh-pages` from the canonical checkout. It scans canonical sources read-only and uses the last synced content index; it does not publish newly added notes or run a new remote scan. Do not full-sync unrelated newer content merely to refresh one row.
5. Parse the exact affected slug in `data/audio-status.json`; verify audio/VTT/category/reason/nextStep against actual artifacts and holds. Assert the internal/public JSON copies match, generated page matches renderer, inventory has no duplicate/omitted study units, and no local paths/private metadata enter public output. Run `npx tsx --test scripts/audio-status*.test.mjs scripts/pasakh-pages.test.mjs`; follow repo build/type-check/publication gates for site delivery.
6. Include generated reports and Pasakh pages with an authorized site commit. Push only with approval; after deployment read the exact live report and affected row, check build commit and parity. A local dashboard refresh is not a live update. Report any pending refresh, publication, evidence gap or explicit VTT hold.

## Interpret statuses without unnecessary production

- `stale` audio requires explicit canonical `audio.status: stale`; missing receipts or raw-byte source differences alone cannot establish spoken-content staleness.
- `needs-review` distinguishes absent evidence, unsupported receipt scope, confirmed raw-source mismatch, malformed VTT and unresolved timing caveats. Inspect the reason before deciding production work.
- Missing VTT on current accepted audio means VTT-only backfill, not audio regeneration. A wellformed VTT with wrong explicit source/audio binding is outdated; absent binding needs review. Current audio plus outdated VTT requests VTT-only regeneration only when authorized.
- Recorded-unpublished is distinct from no recording. Source unreadability must retain the inventory row as review, not omit it.
- The remote coverage receipt proves URL availability and expires after 30 days; it does not prove remote byte identity. Refresh via the established upload/verification workflow when authorized. Checked-at is report generation, not a live media scan.
- A newly completed VTT may not appear until discovery, source/manifest sync, report regeneration and deployment all finish. Inspect those layers before claiming the new subtitles are stale. If the latest accepted MP3 was audio-only repaired after earlier VTT generation, the old VTT remains incompatible even if recently created. Never regenerate forbidden subtitles or publish a preserved stale VTT.
