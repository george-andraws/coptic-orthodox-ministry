# Review and placement

## Find the highest-value locations

When asked to audit a library, read the indexes, canonical notes, and existing image captions. Inventory the subjects in each guide, including images that cover a different event in the same chapter. Prioritize image-free guides with a direct passage match, then gaps where an additional visual helps a distinct section. Reuse the approved image at more than one strong location when the user authorizes multiple placements. Keep existing art unless authorized to replace it. Mark missing guides and unsuitable destinations as pending. Respect the project’s image-density limits.

Record the actual note path, exact passage and heading or paragraph, existing image count, and why the visual belongs there. Use a built route or anchor only when it can be verified. Find the owning note for lessons in a series or a standalone lesson as well as for Bible studies.

## Review and revisions

Respect inline sample limits and pauses before making the remainder or a gallery. When all images are requested in chat, show all of them there. Use descriptive titles and make the review versions distinguishable. Keep filenames stable across review reloads while incrementing the version for any changed image bytes.

For a large set with an explicitly requested review page, make a local gallery with readable previews, a full-size view, passage or subject, candidate version, proposed insertion point, existing image count, key sources, and any pending reason. Give each candidate a labeled choice of **Keep**, **Do not use**, and **Regenerate**, plus a comments box. Start with no selection. Store choices through reload and offer JSON export and import. Verify that all images load, keyboard review works, and a saved export can round-trip. Keep the gallery outside publication unless the user explicitly requests otherwise.

Keep a manifest with a review ID and schema version, stable subject and candidate IDs, version, path and SHA-256, tool and prompt, generation references, iconographic notes and sources, observed alt text, and proposed placements. Each feedback row identifies the exact candidate and placement, records the decision and comments, and preserves unreviewed rows with a null decision. Either explicit chat approval or an export may authorize the work specified by the user. Match approvals to the exact version shown. If a requested correction is approved for the rest of the set, carry it forward as specified. A revised candidate that the user is still reviewing remains pending placement.

## OBS installation batches

For authorized OBS study and lesson work, install new and regenerated icons by default in the matching canonical notes. Replace the older illustration of the same subject in place and retain the previous file for comparison. Preserve unrelated images and contextual photos. Explicit requests for samples, review before installation or a different checkpoint take precedence.

1. Count finished, visually checked icons once each, including replacements. After every 10, pause generation. Review the set together using the [painting checks](painting.md#edit-and-verify). Correct defects before placement.
2. Follow the [placement steps](#apply-placements) for each icon. Re-read the current source before writing. Preserve study text, Scripture, dates including `updated`, audio metadata and independent edits. Compare the saved note with its pre-placement copy.
3. Update both local Pasakh pages through their source data. Check the study links in `/pasakh/ai-artwork` and the current versions in `/pasakh/artwork-review`. Show a first illustration by itself and retain the earlier version for a replacement comparison.
4. Verify the study embeds, image hashes, section links and both galleries before generating the next batch. Install and verify any smaller remainder at the end. Respect stop times. Record unfinished items and the last verified placement so a later run can resume without duplicates. Keep local installation separate from publication.

## Apply placements

1. Resolve the canonical content source. For Orthodox Bible Study, inspect the actual checkout and vault-sync configuration. The website checkout may be nested under `stgeorge-lessons`, and the site can obtain its Obsidian vault from `SYNC_VAULT_ROOT` or a configured fallback. Identify the live note by its title, passage, and content. Confirm the guide and section still match the review records.
2. Verify the approved file hash before copying to the note’s owning `Assets/` folder or equivalent. Use a relative Markdown image reference, factual alt text describing the visible action, and the current project caption. For OBS generated paintings use “Source: Original generated artwork for Orthodox Bible Study, in the neo-Coptic style.” Credit maps and diagrams according to their actual sources and medium. Preserve the surrounding guide text and unrelated visual assets.
3. Record the visual and its use in the existing Resources note, visual manifest, or placement audit. Verify every embed resolves and points to the approved bytes. Confirm intended note and section, unchanged prose outside the insertion, and relevant checks against the original. Compare warnings by content when insertion shifts line numbers. Report any pre-existing failure encountered and give exact file and insertion lines.
4. For the OBS installation workflow or a requested inventory, show the actual image and list every verified section where it is embedded. For OBS the gallery is `/pasakh/ai-artwork`. Inspect the current catalog and generator before changing them. In the original workflow, `data/generated-artwork.json` held approved assets and placement sections, rendered through `scripts/pasakh-pages.mjs`. It already matched published copies by hash and labeled source-only placements “In Obsidian”. Update the generator inputs, build the gallery, and open it in a browser or verify the built HTML, asset URLs, and section fragments. When the user authorizes a preview, preserve its existing address where practical.
5. Apply site sync, version-control, and publishing actions under the current project’s rules and the user’s authorization for those operations. A source-note placement and a local gallery are distinct completion states. Report each status precisely.
