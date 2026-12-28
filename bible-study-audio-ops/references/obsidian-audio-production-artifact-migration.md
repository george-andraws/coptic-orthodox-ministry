# Persisting Bible-study audio production artifacts in Obsidian

Use this when a TTS evaluation report, cost model, corpus metrics, source ledger, manifest, or similar production artifact was created in an unsynced workspace but belongs with the durable Bible-study audio project.

## Placement and discoverability

1. Confirm the destination is under the real Google Drive-backed vault root containing `.obsidian/`.
2. Place the report and its machine-readable sidecars together in the book/project-local `Audio Production/` folder unless the active project has a more specific established convention.
3. Link the report and every sidecar from the local Audio Production index. Use relative Markdown links for JSON, CSV, and other non-Markdown files; do not use wikilinks for these artifacts.
4. Repair decision records and other project notes that referenced the old workspace locations. Prefer folder-relative links over `/Users/...` paths so the project remains portable inside Obsidian.

## Integrity-preserving move

1. Inventory source existence and destination conflicts before moving.
2. Record SHA-256 before and immediately after relocation to prove byte preservation.
3. If the moved report must then be edited to repair paths, record the final hash separately. A post-edit hash is expected to differ from the pre-move hash.
4. Parse every relocated JSON artifact after the move. Existence and non-zero size do not prove validity.
5. Require the original workspace copies to be absent before calling the operation a move.

## Link and citation verification

1. Search the affected project, and the broader vault when practical, for each exact old workspace path.
2. Resolve every new local Markdown link from the directory of the note containing it. Require zero broken destinations.
3. Read back the index, decision record, moved report, and daily assistant log.
4. If the report has a source ledger, rerun strict citation verification using the **relocated report and relocated ledger** after all path edits. A report can have correct file links while still citing IDs missing from the ledger.
5. If cited source IDs are absent, add the exact official URLs to the ledger in the same numerical order as the report, then rerun strict verification. Do not renumber the report casually.

## Google Drive verification

Use macOS File Provider metadata to distinguish “inside the Drive folder” from “uploaded”:

```bash
mdls -raw -name kMDItemIsUploaded "/absolute/path/to/artifact"
```

Require `1` for the moved report and any ledger edited after relocation. A `com.google.drivefs.item-id#S` extended attribute is useful when present but may appear later; its temporary absence is not evidence that upload failed.

## Closeout

Append a short entry to `Hermes/05-Logs/Daily Assistant Logs/YYYY-MM-DD.md` describing the move, index/link repairs, citation-ledger repair if any, and verification result.
