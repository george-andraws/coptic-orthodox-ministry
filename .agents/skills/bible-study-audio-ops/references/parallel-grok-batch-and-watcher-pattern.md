# Parallel Grok batch and watcher pattern

## When to use

Use this pattern for large full-book Bible-study audio batches where each guide is long and the normal missing-audio runner processes items sequentially per worker. It is especially useful when the overview or early files are prioritized but the back half of the book would otherwise wait a long time.

## Safe acceleration pattern

1. Run the standard prepare script first and require a clean manifest with no staging leakage or production-marker errors.
2. Reorder the manifest if needed so a priority item such as the book overview is first.
3. Start the main runner normally against the full manifest.
4. If the book is large, start one extra runner with `*_GROK_TTS_ONLY` limited to a non-overlapping late-half subset that the main runner has not reached yet.
5. Give any helper runner its own results/log paths (for example `batch_results_helper_late_half.json` and `logs-helper-late-half/`) so it does not overwrite the main runner’s batch result while both are active.
6. Monitor artifact triples, not only runner stdout:
   - `<stem>.mp3`
   - `<stem> - narration-only.mp3`
   - `<stem>.tts-metadata.json`
   Do not treat a missing `.vtt` as an incomplete triple. That gap is transcript backfill pending. See `references/narration-webvtt.md`.
7. Also monitor `audio_fragments/<slug>/` for growing part files. Long Grok runs can buffer runner stdout while child generation continues.
8. Monitor live child process command lines (`ps ... generate_*grok_tts*`) and per-runner logs. A zero-byte log for the same stem in both the main and helper log dirs means the runners may already be converging even before metadata appears.
9. As soon as the helper runner converges with the main runner on the same remaining stems, kill the helper and verify helper child processes are gone before continuing. Keep the main runner as source of truth.
10. Let one main runner finish the final remaining stems.
11. Run one full-book verification/finalization pass at the end. Treat the final verifier output as authoritative, not the partial batch result from a helper runner.

## Watcher pattern

For very long runs, create a small watcher script that:

1. Reads each known PID's operating-system process state, not just PID existence or `kill -0`. Count missing and zombie (`Z`) processes as exited; a zombie still has a PID and otherwise makes a watcher wait forever.
2. Confirms activity with at least one progress signal: a recently updated atomic state file, a growing fragment set, or a live non-zombie child process. Never report `running` from a stale PID alone.
3. Periodically prints the current complete artifact-triple count from the manifest.
4. Waits until every producer and child generator is gone before starting verification.
5. Runs the book verifier once and emits its JSON summary. Do not let multiple watchers launch duplicate verifiers.
6. Records generator exit status separately from verification status; an absent or unknown notification exit code is not proof of success.

This avoids babysitting the final verification step and gives a durable record of progress without interrupting active TTS workers.

## Pitfalls

- Do not run multiple full-manifest runners. Use `*_GROK_TTS_ONLY` for any helper runner.
- Do not trust old final-only MP3s as current-policy complete. Current Grok/Psalms coverage requires final MP3, narration-only MP3, and metadata JSON.
- Do not stop a runner just because stdout is quiet. Check fragment growth and child item logs first.
- If a helper runner overlaps the main runner on the last items, stop the helper and keep the main runner as source of truth.
- Always run final verification after all generation, because helper `batch_results.json` files may be partial or overwritten by concurrent runs.
