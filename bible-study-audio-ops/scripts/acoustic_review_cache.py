"""Small offline acoustic-observation cache; no provider, HTTP or credential code.

Minimal caller integration (caller owns authorization, requests and audio stability)::

    identity = build_identity(audio_path=selected_audio, kind="lexical",
        provider=provider, requested_model=model, prompt=exact_effective_prompt,
        review_schema_version="lexical-v1", generation_settings=resolved_settings)
    receipt = load_receipt(cache_dir, identity)
    if receipt is None:
        # Caller performs its separately authorized, source-blind audio review.
        # Rebuild/compare identity after the request if the input could change.
        save_receipt(cache_dir, identity, parsed_observations,
            returned_model=response_model_or_none, source_blind=True,
            expected_transcript_supplied=False)
        receipt = load_receipt(cache_dir, identity)
    # Compare receipt['observations'] with source separately; never rewrite it.

Include ALL effective prompts/instructions in prompt using an unambiguous caller
serialization, and ALL effective generation/response settings, including provider
routing, in generation_settings (a JSON object). Resolve defaults explicitly.
Only hashes of prompt/settings are stored; do not pass keys, audio/base64 or
transcript expectations as settings. Exact complete-file audio bytes are hashed,
not decoded PCM. Config changes select a new fingerprint namespace: a miss is
not an audio failure. Old-format receipts are not migrated or trusted.

source_blind is a caller attestation covering expected text, voice identity and
desired direction; this helper cannot inspect an actual provider request. The
returned model is separate provenance, possibly None if unreported. A requested
alias or a returned string does NOT prove a pinned backend. Restart-positive or
poor-performance observations remain valid evidence, not cache errors or passes.
Only the explicit lexical/performance shapes below are supported; schema-version
changes invalidate reuse but do not install a new output validator.

Reads fail closed with ReviewError.review_error (sanitized codes, never content).
Missing current-namespace files alone return None. Receipts are immutable: atomic
hard-link publication never replaces an existing receipt, even under contention.
Identical saves are idempotent; other attempts need separate caller-owned history.
Checksums detect corruption/rebinding, not malicious tampering by a writer able
to recompute them. Store raw provider responses and derived comparisons elsewhere.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile


class ReviewError(ValueError):
    """Cache/config/evidence error, never an acoustic verdict."""

    def __init__(self, code):
        self.review_error = code
        super().__init__("review_error: " + code)


def _error(code):
    raise ReviewError(code) from None


def _json_value(value):
    if type(value) in (str, int, bool) or value is None:
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is list:
        return all(_json_value(v) for v in value)
    if type(value) is dict:
        return all(type(k) is str and _json_value(v) for k, v in value.items())
    return False


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _text(value):
    if type(value) is not str or not value.strip():
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def _sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


_IDENTITY_KEYS = {"identity_version", "audio_sha256", "kind", "provider",
                  "requested_model", "prompt_sha256", "review_schema_version",
                  "generation_settings_sha256"}


def _validate_identity(identity):
    if type(identity) is not dict or set(identity) != _IDENTITY_KEYS:
        _error("invalid_identity")
    if type(identity["identity_version"]) is not int or identity["identity_version"] != 1:
        _error("invalid_identity")
    if identity["kind"] not in ("lexical", "performance"):
        _error("invalid_identity")
    if not all(_text(identity[k]) for k in ("kind", "provider", "requested_model", "review_schema_version")):
        _error("invalid_identity")
    if not all(_sha(identity[k]) for k in ("audio_sha256", "prompt_sha256", "generation_settings_sha256")):
        _error("invalid_identity")


def build_identity(*, audio_path, kind, provider, requested_model, prompt,
                   review_schema_version, generation_settings):
    """Hash exact inputs; settings accept only finite, strictly JSON values."""
    if type(prompt) is not str or type(generation_settings) is not dict:
        _error("invalid_identity")
    try:
        if not _json_value(generation_settings):
            _error("invalid_identity")
        settings_sha = _digest(generation_settings)
        prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    except (ValueError, UnicodeError, RecursionError):
        _error("invalid_identity")
    identity = dict(identity_version=1, audio_sha256="0" * 64, kind=kind,
        provider=provider, requested_model=requested_model, prompt_sha256=prompt_sha,
        review_schema_version=review_schema_version, generation_settings_sha256=settings_sha)
    _validate_identity(identity)
    try:
        digest = hashlib.sha256()
        with Path(audio_path).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    except (OSError, ValueError, TypeError):
        _error("audio_io")
    identity["audio_sha256"] = digest.hexdigest()
    return identity


def fingerprint(identity):
    """Complete configuration/audio identity, independent of returned provenance."""
    _validate_identity(identity)
    try:
        return _digest(identity)
    except UnicodeError:
        _error("invalid_identity")


def cache_path(cache_dir, identity):
    return Path(cache_dir) / (fingerprint(identity) + ".json")


def _validate_observations(kind, observations):
    if type(observations) is not dict:
        _error("invalid_observations")
    if kind == "lexical":
        strings = {"transcript", "opening_transcript_exact", "repetition_observations", "audio_observations"}
        arrays = {"unclear_words"}
        scores = set()
        extra = {"audible_restart_present", "restart_count"}
    else:
        strings = {"perceived_age_and_accent", "overall_observations"}
        arrays = {"abrupt_joins", "clipping_or_masking", "added_nonverbal_sounds", "repeated_or_truncated_speech"}
        scores = {"naturalness", "clarity", "reverence", "engagement", "fatigue"}
        extra = set()
    if set(observations) != strings | arrays | scores | extra:
        _error("invalid_observations")
    if not all(type(observations[k]) is str for k in strings):
        _error("invalid_observations")
    if not all(type(observations[k]) is list and all(type(v) is str for v in observations[k]) for k in arrays):
        _error("invalid_observations")
    if not all(type(observations[k]) is int and 1 <= observations[k] <= 5 for k in scores):
        _error("invalid_observations")
    if kind == "lexical":
        flag, count = observations["audible_restart_present"], observations["restart_count"]
        if type(flag) is not bool or type(count) is not int or count < 0 or flag != (count > 0):
            _error("invalid_observations")
    try:
        _canonical(observations)
    except UnicodeError:
        _error("invalid_observations")


_RECEIPT_KEYS = {"receipt_version", "identity", "fingerprint", "source_blind",
                 "expected_transcript_supplied", "provenance", "observations", "receipt_sha256"}


def _validate_fields(receipt, identity):
    expected = fingerprint(identity)
    if type(receipt) is not dict or set(receipt) != _RECEIPT_KEYS:
        _error("invalid_receipt")
    if type(receipt["receipt_version"]) is not int or receipt["receipt_version"] != 1:
        _error("invalid_receipt")
    _validate_identity(receipt["identity"])
    if fingerprint(receipt["identity"]) != expected or receipt["fingerprint"] != expected:
        _error("identity_mismatch")
    if receipt["source_blind"] is not True or receipt["expected_transcript_supplied"] is not False:
        _error("not_source_blind")
    provenance = receipt["provenance"]
    if (type(provenance) is not dict or set(provenance) != {"returned_model"}
            or (provenance["returned_model"] is not None and not _text(provenance["returned_model"]))):
        _error("invalid_provenance")
    _validate_observations(identity["kind"], receipt["observations"])


def validate_receipt(receipt, identity):
    """Validate a parsed receipt against the CURRENT caller identity; return it."""
    _validate_fields(receipt, identity)
    if not _sha(receipt["receipt_sha256"]):
        _error("invalid_receipt")
    try:
        digest = _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
    except UnicodeError:
        _error("invalid_receipt")
    if digest != receipt["receipt_sha256"]:
        _error("receipt_integrity_mismatch")
    return receipt


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("nonfinite number")


def read_receipt(path, identity):
    """Read an explicit path; missing or unreadable evidence is an error here."""
    fingerprint(identity)
    try:
        path = Path(path)
        if path.is_symlink():
            _error("cache_io")
        receipt = json.loads(path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant)
    except (OSError, TypeError):
        _error("cache_io")
    except (UnicodeError, ValueError, RecursionError) as exc:
        if isinstance(exc, ReviewError):
            raise
        _error("invalid_receipt")
    return validate_receipt(receipt, identity)


def load_receipt(cache_dir, identity):
    """Return None only for a missing current namespace; never mask bad evidence."""
    path = cache_path(cache_dir, identity)
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    except OSError:
        _error("cache_io")
    return read_receipt(path, identity)


def save_receipt(cache_dir, identity, observations, *, returned_model,
                 source_blind, expected_transcript_supplied):
    """Atomic immutable save; caller must explicitly attest blind request status."""
    receipt = dict(receipt_version=1, identity=identity, fingerprint=fingerprint(identity),
        source_blind=source_blind, expected_transcript_supplied=expected_transcript_supplied,
        provenance={"returned_model": returned_model}, observations=observations,
        receipt_sha256="0" * 64)
    # Validate before hashing potentially malformed caller data or writing anything.
    _validate_fields(receipt, identity)
    receipt["receipt_sha256"] = _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
    validate_receipt(receipt, identity)
    encoded = _canonical(receipt)
    path = cache_path(cache_dir, identity)
    def existing():
        old = read_receipt(path, identity)
        if _canonical(old) != encoded:
            _error("receipt_conflict")
        return path
    if path.exists() or path.is_symlink():
        return existing()
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".review-", dir=path.parent)
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            return existing()
    except OSError:
        _error("cache_io")
    finally:
        if temporary is not None:
            try:
                Path(temporary).unlink(missing_ok=True)
            except OSError:
                _error("cache_io")
    return path
