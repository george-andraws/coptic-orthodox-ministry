"""Offline tests; --legacy-red PATH exercises only the real old cache-hit branch."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


LEXICAL = {
    "transcript": "One, one sentence.",
    "opening_transcript_exact": "One, one sentence.",
    "audible_restart_present": True,
    "restart_count": 1,
    "repetition_observations": "An opening restart.",
    "audio_observations": "Clear speech.",
    "unclear_words": [],
}


def legacy_red(path):
    """Compile the actual legacy function, never import its production module."""
    tree = ast.parse(Path(path).read_text())
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "blind")
    module = ast.Module(body=[function], type_ignores=[])

    class LegacyRegression(unittest.TestCase):
        def test_changed_configuration_must_not_reuse(self):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                audio = root / "fixture.wav"
                audio.write_bytes(b"offline fixture bytes; not synthesized audio")
                digest = hashlib.sha256(audio.read_bytes()).hexdigest()
                saved = {"audio_sha256": digest, "expected_transcript_supplied": False,
                         "model_requested": "old-model", "prompt_sha256": "old-prompt",
                         "review_schema_version": "old-schema", "generation_settings": {"temperature": 0}}
                target = root / "blind-audio-review" / (digest + "-lexical.json")
                target.parent.mkdir()
                target.write_text(json.dumps(saved))
                def forbidden(*args, **kwargs):
                    raise AssertionError("Network/provider branch reached")
                production = SimpleNamespace(ROOT=root, file_sha=lambda _: digest,
                    load=lambda p: json.loads(p.read_text()), requests=SimpleNamespace(post=forbidden))
                namespace = {"p": production, "Path": Path}
                exec(compile(module, str(path), "exec"), namespace)
                self.assertEqual(namespace["blind"](audio), saved)
                for dimension in ("model", "prompt", "settings", "schema"):
                    with self.subTest(changed=dimension):
                        # The real old API has no config argument: it ignores all of
                        # these current caller requirements and returns the old row.
                        production.review_config = {dimension: "changed"}
                        self.assertIsNone(namespace["blind"](audio),
                            "Legacy cache accepted a changed " + dimension + " configuration")
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LegacyRegression))
    return 0 if result.wasSuccessful() else 1


class CacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import acoustic_review_cache
        cls.cache = acoustic_review_cache

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.audio = self.root / "audio.wav"
        self.audio.write_bytes(b"deterministic offline fixture bytes")
        self.kwargs = dict(audio_path=self.audio, kind="lexical", provider="example-provider",
            requested_model="model-alias", prompt="Blind literal transcription.\n",
            review_schema_version="lexical-v1", generation_settings={"temperature": 0, "seed": 7})
        self.identity = self.cache.build_identity(**self.kwargs)
        self.cache_dir = self.root / "cache"

    def save(self, observations=None, **kwargs):
        options = dict(returned_model="model-backend-1", source_blind=True,
                       expected_transcript_supplied=False)
        options.update(kwargs)
        return self.cache.save_receipt(self.cache_dir, self.identity,
            copy.deepcopy(LEXICAL if observations is None else observations), **options)

    def write_corrupt(self, value):
        path = self.cache.cache_path(self.cache_dir, self.identity)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))
        return path

    def assert_error(self, code, fn):
        with self.assertRaises(self.cache.ReviewError) as caught:
            fn()
        self.assertEqual(caught.exception.review_error, code)
        self.assertEqual(str(caught.exception), "review_error: " + code)

    def test_unchanged_reuses_complete_observation_and_provenance(self):
        path = self.save()
        receipt = self.cache.load_receipt(self.cache_dir, self.identity)
        self.assertEqual(receipt["observations"], LEXICAL)
        self.assertEqual(receipt["identity"], self.identity)
        self.assertEqual(receipt["provenance"], {"returned_model": "model-backend-1"})
        self.assertEqual(self.cache.read_receipt(path, self.identity), receipt)

    def test_changes_use_new_namespace_and_explicit_old_path_is_rejected(self):
        old_path = self.save()
        for key, value in (("requested_model", "other-model"), ("provider", "other-provider"),
                ("prompt", "Blind literal transcription.\n "),
                ("generation_settings", {"temperature": 0.1, "seed": 7}),
                ("review_schema_version", "lexical-v2"), ("kind", "performance")):
            with self.subTest(key=key):
                changed = self.cache.build_identity(**dict(self.kwargs, **{key: value}))
                self.assertNotEqual(self.cache.cache_path(self.cache_dir, changed), old_path)
                self.assertIsNone(self.cache.load_receipt(self.cache_dir, changed))
                self.assert_error("identity_mismatch", lambda: self.cache.read_receipt(old_path, changed))

    def test_exact_audio_bytes_and_prompt_hashes(self):
        self.assertEqual(self.identity["audio_sha256"], hashlib.sha256(self.audio.read_bytes()).hexdigest())
        self.assertEqual(self.identity["prompt_sha256"], hashlib.sha256(self.kwargs["prompt"].encode()).hexdigest())
        self.audio.write_bytes(b"different bytes")
        self.assertNotEqual(self.identity, self.cache.build_identity(**self.kwargs))

    def test_settings_order_is_canonical_but_bool_and_int_differ(self):
        same = self.cache.build_identity(**dict(self.kwargs, generation_settings={"seed": 7, "temperature": 0}))
        self.assertEqual(self.identity, same)
        a = self.cache.build_identity(**dict(self.kwargs, generation_settings={"seed": True}))
        b = self.cache.build_identity(**dict(self.kwargs, generation_settings={"seed": 1}))
        self.assertNotEqual(self.cache.fingerprint(a), self.cache.fingerprint(b))

    def test_no_prompt_audio_or_settings_content_in_receipt(self):
        self.kwargs["prompt"] = "private prompt marker"
        self.kwargs["generation_settings"] = {"marker": "private settings marker"}
        self.identity = self.cache.build_identity(**self.kwargs)
        text = self.save().read_text()
        for marker in ("private prompt marker", "private settings marker", str(self.audio), "base64"):
            self.assertNotIn(marker, text)

    def test_restart_positive_is_valid_observation_not_audio_acceptance(self):
        self.save()
        receipt = self.cache.load_receipt(self.cache_dir, self.identity)
        self.assertTrue(receipt["observations"]["audible_restart_present"])
        self.assertEqual(receipt["observations"]["restart_count"], 1)
        self.assertNotIn("passed", receipt)
        self.assertNotIn("comparisons", receipt)

    def test_restart_zero_is_valid(self):
        observations = dict(LEXICAL, audible_restart_present=False, restart_count=0)
        self.save(observations)
        self.assertEqual(self.cache.load_receipt(self.cache_dir, self.identity)["observations"], observations)

    def test_restart_types_bounds_and_coherence(self):
        for flag, count in ((True, True), (False, False), (1, 1), (0, 0),
                            (True, -1), (True, 0), (False, 1), (True, 1.0), ("true", 1)):
            with self.subTest(flag=flag, count=count):
                self.assert_error("invalid_observations", lambda: self.save(
                    dict(LEXICAL, audible_restart_present=flag, restart_count=count)))
        self.assertFalse(self.cache_dir.exists())

    def test_lexical_strings_arrays_missing_and_extra_fields(self):
        for key in LEXICAL:
            for value in (None, "not an integer") if key == "restart_count" else (None, 3):
                with self.subTest(key=key, value=value):
                    self.assert_error("invalid_observations", lambda: self.save(dict(LEXICAL, **{key: value})))
            missing = dict(LEXICAL)
            missing.pop(key)
            self.assert_error("invalid_observations", lambda: self.save(missing))
        for value in ([1], "word", [False], ["ok", None]):
            self.assert_error("invalid_observations", lambda: self.save(dict(LEXICAL, unclear_words=value)))
        self.assert_error("invalid_observations", lambda: self.save(dict(LEXICAL, passed=True)))

    def test_source_blind_attestation_is_strict(self):
        for blind, supplied in ((False, False), (True, True), (1, False), (True, 0), (None, False)):
            with self.subTest(blind=blind, supplied=supplied):
                self.assert_error("not_source_blind", lambda: self.save(
                    source_blind=blind, expected_transcript_supplied=supplied))

    def test_unknown_returned_model_is_explicit_not_pinned(self):
        self.save(returned_model=None)
        receipt = self.cache.load_receipt(self.cache_dir, self.identity)
        self.assertIsNone(receipt["provenance"]["returned_model"])
        self.assertEqual(receipt["identity"]["requested_model"], "model-alias")

    def test_missing_and_bad_provenance_rejected(self):
        for model in ("", False, {}, 9, "\ud800"):
            self.assert_error("invalid_provenance", lambda: self.save(returned_model=model))
        path = self.save()
        good = json.loads(path.read_text())
        for value in ({}, None, {"returned_model": 3}, {"returned_model": "x", "pinned": True}):
            bad = dict(good, provenance=value)
            self.assert_error("invalid_provenance", lambda: self.cache.validate_receipt(bad, self.identity))

    def test_missing_metadata_and_legacy_rows_fail_closed(self):
        path = self.save()
        good = json.loads(path.read_text())
        for key in good:
            bad = dict(good)
            bad.pop(key)
            self.assert_error("invalid_receipt", lambda: self.cache.validate_receipt(bad, self.identity))
        self.write_corrupt({"audio_sha256": self.identity["audio_sha256"],
                            "expected_transcript_supplied": False, "result": LEXICAL})
        self.assert_error("invalid_receipt", lambda: self.cache.load_receipt(self.cache_dir, self.identity))

    def test_corruption_and_duplicate_keys_fail_closed(self):
        for value in ("{", "[]", "null", '{"x":1,"x":2}', '{"x":NaN}'):
            self.write_corrupt(value)
            self.assert_error("invalid_receipt", lambda: self.cache.load_receipt(self.cache_dir, self.identity))
        self.write_corrupt(b"bad".decode())
        self.assert_error("invalid_receipt", lambda: self.save())

    def test_corrupt_content_cannot_be_reused_or_overwritten(self):
        path = self.save()
        bad = json.loads(path.read_text())
        bad["observations"]["transcript"] = "Rebound content."
        self.write_corrupt(bad)
        before = path.read_bytes()
        self.assert_error("receipt_integrity_mismatch", lambda: self.cache.load_receipt(self.cache_dir, self.identity))
        self.assert_error("receipt_integrity_mismatch", lambda: self.save())
        self.assertEqual(path.read_bytes(), before)

    def test_identity_rebound_including_fingerprint_is_rejected(self):
        path = self.save()
        bad = json.loads(path.read_text())
        bad["identity"]["audio_sha256"] = "f" * 64
        bad["fingerprint"] = self.cache.fingerprint(bad["identity"])
        self.write_corrupt(bad)
        self.assert_error("identity_mismatch", lambda: self.cache.load_receipt(self.cache_dir, self.identity))

    def test_source_blind_and_observations_revalidated_on_read(self):
        path = self.save()
        good = json.loads(path.read_text())
        self.assert_error("not_source_blind", lambda: self.cache.validate_receipt(
            dict(good, source_blind=1), self.identity))
        self.assert_error("invalid_observations", lambda: self.cache.validate_receipt(
            dict(good, observations=dict(LEXICAL, restart_count=True)), self.identity))

    def test_identical_save_is_idempotent_and_conflict_preserves_receipt(self):
        path = self.save()
        before = path.read_bytes()
        self.assertEqual(self.save(), path)
        self.assert_error("receipt_conflict", lambda: self.save(returned_model="different-backend"))
        self.assert_error("receipt_conflict", lambda: self.save(dict(LEXICAL, unclear_words=["word"])))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(self.cache_dir.iterdir()), [path])

    def test_atomic_publish_failure_leaves_no_receipt_or_temp(self):
        with patch.object(self.cache.os, "link", side_effect=OSError("private marker")):
            self.assert_error("cache_io", lambda: self.save())
        self.assertEqual(list(self.cache_dir.iterdir()), [])

    def test_racing_writer_cannot_overwrite_winner(self):
        real_link = os.link
        def race(src, dst):
            Path(dst).write_bytes(Path(src).read_bytes())
            return real_link(src, dst)  # FileExistsError; winner is complete.
        with patch.object(self.cache.os, "link", side_effect=race):
            path = self.save()
        self.assertEqual(self.cache.read_receipt(path, self.identity)["observations"], LEXICAL)
        self.assertEqual(list(self.cache_dir.iterdir()), [path])

    def test_invalid_identity_and_settings_are_sanitized(self):
        for key, value in (("provider", ""), ("requested_model", None), ("kind", "unknown"),
            ("review_schema_version", 1), ("prompt", b"bytes"),
            ("generation_settings", {"x": float("nan")}), ("generation_settings", {1: "x"}),
            ("generation_settings", {"x": (1, 2)}), ("generation_settings", [])):
            with self.subTest(key=key):
                self.assert_error("invalid_identity", lambda: self.cache.build_identity(**dict(self.kwargs, **{key: value})))
        for key in self.identity:
            missing = dict(self.identity)
            missing.pop(key)
            self.assert_error("invalid_identity", lambda: self.cache.fingerprint(missing))
        self.assert_error("invalid_identity", lambda: self.cache.fingerprint(dict(self.identity, audio_sha256="ABC")))

    def test_performance_has_explicit_shape_and_strict_scores(self):
        self.identity = self.cache.build_identity(**dict(self.kwargs, kind="performance"))
        observations = {key: 3 for key in ("naturalness", "clarity", "reverence", "engagement", "fatigue")}
        observations.update(perceived_age_and_accent="Uncertain.", overall_observations="Clear.",
            abrupt_joins=[], clipping_or_masking=[], added_nonverbal_sounds=[], repeated_or_truncated_speech=[])
        self.save(observations)
        self.assertEqual(self.cache.load_receipt(self.cache_dir, self.identity)["observations"], observations)
        for value in (True, False, 0, 6, 3.0, "3"):
            self.assert_error("invalid_observations", lambda: self.save(dict(observations, clarity=value)))
        self.assert_error("invalid_observations", lambda: self.save(LEXICAL))

    def test_missing_namespace_and_missing_explicit_path_are_distinct(self):
        self.assertIsNone(self.cache.load_receipt(self.cache_dir, self.identity))
        self.assert_error("cache_io", lambda: self.cache.read_receipt(
            self.cache.cache_path(self.cache_dir, self.identity), self.identity))

    def test_metadata_bool_int_and_derived_comparison_rejected(self):
        self.assert_error("invalid_identity", lambda: self.cache.fingerprint(
            dict(self.identity, identity_version=True)))
        path = self.save()
        good = json.loads(path.read_text())
        self.assert_error("invalid_receipt", lambda: self.cache.validate_receipt(
            dict(good, receipt_version=True), self.identity))
        self.assert_error("invalid_receipt", lambda: self.cache.validate_receipt(
            dict(good, comparisons={"source_match": True}), self.identity))
        self.assert_error("receipt_integrity_mismatch", lambda: self.cache.validate_receipt(
            dict(good, provenance={"returned_model": "rebound-backend"}), self.identity))

    def test_nonfinite_cyclic_and_deep_malformed_data_fail_closed(self):
        for value in (float("inf"), float("-inf")):
            self.assert_error("invalid_identity", lambda: self.cache.build_identity(
                **dict(self.kwargs, generation_settings={"x": value})))
        cyclic = {}
        cyclic["self"] = cyclic
        self.assert_error("invalid_identity", lambda: self.cache.build_identity(
            **dict(self.kwargs, generation_settings=cyclic)))
        self.write_corrupt("[" * 2000 + "0" + "]" * 2000)
        self.assert_error("invalid_receipt", lambda: self.cache.load_receipt(self.cache_dir, self.identity))

    def test_broken_symlink_is_not_missing_or_overwritten(self):
        path = self.cache.cache_path(self.cache_dir, self.identity)
        path.parent.mkdir()
        path.symlink_to(self.root / "missing")
        self.assert_error("cache_io", lambda: self.cache.load_receipt(self.cache_dir, self.identity))
        self.assert_error("cache_io", lambda: self.save())
        self.assertTrue(path.is_symlink())

    def test_fresh_process_import_has_no_output_or_external_dependencies(self):
        env = dict(os.environ, HOME=str(self.root / "nonexistent-home"), PYTHONDONTWRITEBYTECODE="1")
        run = subprocess.run([sys.executable, "-c", "import acoustic_review_cache"],
            cwd=Path(__file__).parent, env=env, capture_output=True, text=True, check=False)
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--legacy-red":
        raise SystemExit(legacy_red(sys.argv[2]))
    unittest.main()
