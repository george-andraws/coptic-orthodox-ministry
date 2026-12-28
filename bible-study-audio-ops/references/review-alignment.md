### ASR cache identity

The cache key is the exact audio SHA-256 plus the recognition identity:

- model and local snapshot revision;
- decode settings and compute type;
- faster-whisper and ctranslate2 versions;
- the recognizer source hash.

Editing the adapter, heading or retry logic does not invalidate recognition. Changing the model, settings or library does. The report's `derived_alignment` binds all helper hashes, the source/manifest/status hashes and the words SHA, so derived alignment is always recomputed fresh.

Malformed, tampered or rebound cache entries fail closed. They do not trigger a silent re-run. Old adapter-keyed entries stay untouched: do not migrate them and do not fabricate new ones.

## Repetition reports override previously passing aggregate ASR

When George reports a repeated sentence in accepted audio, inspect accurate bounded final-master crops around his timestamp before trusting the old acceptance. Whisper can collapse a repeated clause into one correctly transcribed sentence in both full-fragment and whole-file passes; an abnormally long word timestamp may reveal the hidden span. Compare overlapping context crops and count the exact sentence/anchor occurrences, preserving both the old crop fault and new crop acceptance. After one authorized exact-payload fragment repair, preserve unaffected fragment hashes, rebuild the original PCM/mix, obtain fresh final-hash-bound whole-ASR and exception-crop evidence, and perform controlled canonical closure with a rollback snapshot. Do not rerun an original installer whose old-artifact/source assertions were invalidated by its first installation. Compare serialized cast metadata after JSON normalization when the in-memory cast uses tuples.

## Optional acoustic tie-breaker for a bounded lexical dispute

Use this only when focused ASR leaves a consequential ordinary-word substitution unresolved; do not add a third full-file recognition pass.

1. Authenticate the intended wording against both the frozen spoken plan and the submitted request. Map the finding to its exact take and current master hash.
2. Crop the current master with complete neighboring words on both sides, using measured word edges plus a small safety margin. Decode mono 16 kHz PCM for a local character-CTC model such as `facebook/wav2vec2-base-960h`; record model revision and clip/parent hashes.
3. Build two candidate transcripts with **identical surrounding words**, changing only the disputed span. Convert both through the model's tokenizer, verify no unknown tokens, and compute summed CTC negative log-likelihood over the same frame logits with `torch.nn.functional.ctc_loss`. Reject impossible or non-finite alignments; do not use `zero_infinity=True` to turn an impossible candidate into an apparently perfect score.
4. Retain the greedy CTC transcript, both complete candidate strings, both losses and their difference. Decode argmax frame IDs with normal CTC grouping (`proc.decode(ids, group_tokens=True)` for Wav2Vec2); `group_tokens=False` exposes repeated frame labels, not a literal transcript or evidence of stuttering. Keep frame-label diagnostics separate. Lower loss indicates a better fit for these candidates on this crop, not a calibrated probability or universal repair threshold. Do not resolve a proper-name pronunciation from a small loss advantage between canonical spelling and a phonetic respelling: spelling and token length can affect the comparison. If bounded evidence remains inconclusive, present the exact contextual clip and, when available, a separately labeled same-voice occurrence as a comparison rather than declaring a defect. A character-CTC decoder avoids an external language-model rescoring step, but the acoustic model still has learned biases. Use the result as corroborating acoustic evidence, not human listening or pronunciation approval.
5. If the evidence establishes a fault and existing authority permits correction, deduplicate findings by immutable request ID and retake only those requests through the authorized provider/Batch route. Archive the rejected take and receipts; preserve unrelated take hashes. A submitted correction is not a verified repair: reassemble, rerun current-master gates, then generate VTT and install only after acceptance.

Bind spelling-only adjudications to exact ref/heard/context **and the current master hash**. Never carry an old occurrence disposition into a fresh take merely because its words or timing look similar; stop and re-evaluate whenever the master changes. Retain unresolved cases as exact contextual listening questions rather than widening a homophone or weak-form allowlist to make acceptance pass.

## Map lexical differences to real word times

Apply this before generating focused recognition crops or listening packets from a transcript diff:

1. Normalize the complete transcript and reference with the same context-aware lexical rules. Preserve an explicit alignment from normalized transcript tokens back to the original timestamped word records. Do not assume normalizing each word independently produces the same tokens as normalizing the joined transcript: contractions and multi-word reference rules can change token membership across word boundaries.
2. For an insertion or replacement, derive the audio interval from the actual observed-token span and its mapped word records. For a deletion, use the preceding and following aligned observed words as anchors; the missing reference tokens have no timestamps of their own. If either mapping is ambiguous, stop automatic cropping and inspect the local alignment rather than fabricating a time.
3. Never estimate an exception's time from its fractional token position through the recording; speech rate and pauses are nonuniform. Never locate a common word or repeated phrase with an unconstrained first-match search; it can select an unrelated occurrence while producing a plausible transcript. Use the diff's occurrence coordinates and monotonic neighboring anchors.
4. Validate the crop's neighboring words against the intended source occurrence before interpreting focused ASR. A successful transcription of the wrong interval cannot clear or confirm the finding. Keep parent hash, mapped word indices, frame extent and crop hash with the evidence.
5. Qualify mapping changes with fixtures for contractions, citation ranges, repeated headings, short repeated words, beginning/end deletions and a long phrase collapsed by primary ASR. Recompute derived differences and clip ranges after a mapping fix while reusing unchanged hash-bound recognition. Do not treat findings from superseded coordinates as resolved evidence.
