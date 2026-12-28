#!/usr/bin/env python3
"""Unit and integration tests for the shared grok_lesson_lane package."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from grok_lesson_lane import accept, archive_run, common, install_lessons, prepare_and_assemble, qa_tools  # noqa: E402


class TestCommonAndLexicon(unittest.TestCase):
    def test_lexicon_loaded(self) -> None:
        lex = common.load_lexicon()
        self.assertIn("spadikon", lex["names"])
        self.assertIn(["nought", "naught"], lex["homophones"])
        self.assertIn(["saviours", "saviors"], lex["sound_alikes"])
        self.assertEqual(lex["vtt_token_aliases"]["sts"], "saints")

    def test_norm_tokens_folds_apostrophes_and_numbers(self) -> None:
        toks = common.norm_tokens("Saint John Chrysostom's 1 Corinthians 12–14 and the Lord's 3rd day")
        self.assertIn("chrysostoms", toks)
        self.assertIn("lords", toks)
        self.assertEqual(toks[0:4], ["st", "john", "chrysostoms", "one"])
        self.assertIn("third", toks)

    def test_stem_lock_contention(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            import fcntl

            lp = root / "state" / "locks" / "qa-demo.lock"
            lp.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(lp, os.O_CREAT | os.O_RDWR, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                # Note: flock on separate open file descriptors conflicts even within same process on macOS
                with self.assertRaises(RuntimeError):
                    with common.stem_lock(root, "qa-demo", blocking=False):
                        pass
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)


class TestPrepareAndAssemble(unittest.TestCase):
    def test_speak_expansions_and_warnings(self) -> None:
        warns: set[str] = set()
        raw = (
            "Sts. Joachim and Anna honored Fr. Abraam under Pope Alexander I and "
            "Cæsar's house of Jessæ -- with Ⲁⲅⲁⲡⲏ (love),: NKJV LORD YOU XYZZY!"
        )
        out = prepare_and_assemble.speak(raw, warns)
        self.assertIn("Saints Joachim", out)
        self.assertIn("Father Abraam", out)
        self.assertIn("Pope Alexander the First", out)
        self.assertIn("Caesars" if "Caesars" in out else "Caesar", out)
        self.assertIn("Jesse", out)
        self.assertNotIn("Ⲁ", out)
        self.assertNotIn("--", out)
        self.assertNotIn(",:", out)
        self.assertIn("N K J V", out)
        self.assertIn("Lord you", out)
        self.assertIn("unknown_all_caps:XYZZY", warns)
        self.assertNotIn("unknown_all_caps:NKJV", warns)
        self.assertNotIn("unknown_all_caps:LORD", warns)

    def test_freeze_prepare_and_vtt_units_with_bare_blockquote(self) -> None:
        md = (
            "---\n"
            "title: Test Parable\n"
            "series: parables\n"
            "series_order: 99\n"
            "updated: 2026-12-14\n"
            "---\n\n"
            "## The Teaching\n\n"
            "Sts. Peter and Paul preached the Gospel.\n\n"
            "> \"Watch therefore, for you do not know.\"\n"
            "> — Matthew 24:42\n\n"
            "> Even a bare patristic reflection quote.\n\n"
            "## Sources\n\n"
            "- Should not be spoken.\n"
        )
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            vault_series = tdp / "vault" / "parables"
            vault_series.mkdir(parents=True)
            note = vault_series / "test-parable.md"
            note.write_text(md, encoding="utf-8")
            ws = tdp / "ws"
            out_dir = tdp / "out"
            ctx = common.load_context(ws)
            res = prepare_and_assemble.freeze_notes(ctx, [note], out_dir=out_dir, archive_run="test-run")
            self.assertEqual(res["frozen"], 1)
            prep = prepare_and_assemble.prepare(ctx, "test-parable")
            self.assertGreaterEqual(prep["vtt_preview_units"], 3)
            roles = [e.get("role") for e in json.loads(ctx.paths("test-parable")["manifest"].read_text())["events"] if e["kind"] == "speech"]
            self.assertIn("scripture", roles)
            self.assertIn("narration", roles)
            view_txt = ctx.paths("test-parable")["view"].read_text(encoding="utf-8")
            self.assertNotIn("Should not be spoken", view_txt)

    def test_assemble_auto_tp_retry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = common.RunContext(
                root=Path(td) / "ws",
                out_dir=Path(td) / "out",
                src_snap=Path(td) / "ws" / "source-snapshots",
                freeze_path=Path(td) / "ws" / "source-freeze.json",
                routing_path=Path(td) / "ws" / "routing-config.json",
                run_config_path=Path(td) / "ws" / "run-config.json",
                archive_run="test-tp",
                expected_lessons=1,
                canonical_installed_in="test",
            )
            ctx.root.mkdir(parents=True)
            ctx.out_dir.mkdir(parents=True)
            ctx.src_snap.mkdir(parents=True)
            stem = "demo-tp"
            p = ctx.paths(stem)
            p["work"].mkdir(parents=True)
            p["snap"].write_bytes(b"note")
            p["view"].parent.mkdir(parents=True, exist_ok=True)
            p["view"].write_text("view", encoding="utf-8")
            p["transcript"].write_text("transcript", encoding="utf-8")
            snap_sha = common.sha_b(b"note")
            ctx.freeze_path.write_text(json.dumps({stem: {"path": str(p["snap"]), "series": "parables", "series_order": 1, "sha256": snap_sha}}))
            ev = {"kind": "speech", "role": "narration", "text": "Hello world."}
            _v, _l, frag = common.cache_path(ctx.root, ev)
            frag.parent.mkdir(parents=True, exist_ok=True)
            frag.write_bytes(b"fake-mp3")
            man = {
                "stem": stem, "source_sha256": snap_sha, "view_sha256": common.sha_f(p["view"]),
                "transcript_sha256": common.sha_f(p["transcript"]), "events": [ev],
                "role_segments": {"narration": 1, "scripture": 0}, "role_characters": {"narration": 12, "scripture": 0},
                "speech_characters": 12,
            }
            p["manifest"].write_text(json.dumps(man))

            tp_calls: list[float] = []

            def fake_loudnorm(_pre: Path, fin: Path, tp: float) -> dict[str, float]:
                tp_calls.append(tp)
                fin.write_bytes(b"master-mp3")
                return {"integrated_lufs": -16.0, "lra": 4.0, "peak_dbfs": -0.9 if tp == -1.5 else -1.4}

            with (
                mock.patch.object(common, "read_pcm_i16", return_value=np.ones(24000, dtype=np.int16) * 500),
                mock.patch.object(prepare_and_assemble, "lufs_of", return_value=-18.0),
                mock.patch.object(prepare_and_assemble, "_loudnorm_pass", side_effect=fake_loudnorm),
                mock.patch.object(common, "probe", return_value={"duration": "100.0", "size": "1234", "bit_rate": "128000"}),
                mock.patch.object(common, "decode_clean", return_value=True),
            ):
                summary = prepare_and_assemble.assemble(ctx, stem, debreath="off")

            self.assertEqual(tp_calls, [-1.5, -2.5])
            meta = json.loads(p["meta"].read_text())
            self.assertEqual(meta["master_tp_target_db"], -2.5)
            self.assertEqual(summary["master_tp_target_db"], -2.5)


class TestQaAndAccept(unittest.TestCase):
    def test_exceptions_short_circuit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            (ctx.root / "demo").mkdir(parents=True)
            ctx.out_dir.mkdir(parents=True)
            ctx.paths("demo")["final"].write_bytes(b"mp3")
            man = {"events": [{"kind": "speech", "role": "narration", "text": "every day is a gift from heaven"}]}
            ctx.paths("demo")["manifest"].write_text(json.dumps(man))
            words = [
                {"word": " everyday", "start": 0.0, "end": 0.4},
                {"word": " is", "start": 0.4, "end": 0.6},
                {"word": " a", "start": 0.6, "end": 0.7},
                {"word": " grit", "start": 0.7, "end": 1.0},
                {"word": " from", "start": 1.0, "end": 1.2},
                {"word": " heaven", "start": 1.2, "end": 1.6},
            ]
            trans_calls: list[str] = []

            def fake_trans(name: str, _cp: Path) -> str:
                trans_calls.append(name)
                return "everyday is a gift from heaven" if name == "small.en" else "never called"

            with (
                mock.patch.object(qa_tools, "clip"),
                mock.patch.object(qa_tools, "trans", side_effect=fake_trans),
            ):
                res = qa_tools.exceptions(ctx, "demo", {"words": words, "duration_s": 2.0})

            self.assertEqual(res["non_trivial_ops"], 2)
            # First op ("every day" vs "everyday") skipped clips completely; second resolved by small.en so medium was skipped!
            self.assertEqual(trans_calls, ["small.en"])

    def test_accept_classify_improvements_and_negative_case(self) -> None:
        # 1. Apostrophe phantom_insert ("Lord's" in ctx, recognizer inserts "2")
        e_phantom = {
            "n": 1, "op": "insert", "ref": "", "hyp_primary": "two",
            "context_ref": "we trust the lords word today", "time_s": [1.0, 1.5],
            "small_en": "we trust the Lord's word today",
            "medium_multilingual": "we trust the Lord's word today",
            "ref_in_small": None, "ref_in_medium": None,
        }
        self.assertEqual(accept.classify(e_phantom), "phantom_insert")

        # 2. Doubled consonant ed_reduction (planned -> plan)
        e_ed = {
            "n": 2, "op": "replace", "ref": "planned", "hyp_primary": "plan",
            "context_ref": "we planned to go early", "time_s": [2.0, 2.5],
            "small_en": "we plan to go early",
            "medium_multilingual": "we plan to go early",
            "ref_in_small": False, "ref_in_medium": False,
        }
        self.assertEqual(accept.classify(e_ed), "ed_reduction")

        # 3. Lexicon items
        e_homo = {
            "n": 3, "op": "replace", "ref": "nought", "hyp_primary": "naught",
            "context_ref": "came to nought here", "time_s": [3.0, 3.3],
            "small_en": "came to naught here", "medium_multilingual": "came to naught here",
            "ref_in_small": False, "ref_in_medium": False,
        }
        self.assertEqual(accept.classify(e_homo), "homophone")
        e_name = {
            "n": 4, "op": "replace", "ref": "spadikon", "hyp_primary": "spadicon",
            "context_ref": "the spadikon chant", "time_s": [4.0, 4.5],
            "small_en": "spadicon", "medium_multilingual": "spadicon",
            "ref_in_small": False, "ref_in_medium": False,
        }
        self.assertEqual(accept.classify(e_name), "name_variant")

        # 4. master_sha256 binding in adjudications.json
        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            ctx.root.mkdir(parents=True)
            (ctx.root / "adjudications.json").write_text(json.dumps({
                "demo": [{
                    "ref": "grace", "heard": "grass", "ctx": "amazing grace saved me",
                    "disposition": "minor_accent", "master_sha256": "sha_old"
                }]
            }))
            e_real = {
                "n": 5, "op": "replace", "ref": "grace", "hyp_primary": "grass",
                "context_ref": "amazing grace saved me", "time_s": [5.0, 5.5],
                "small_en": "amazing grass saved me", "medium_multilingual": "amazing grass saved me",
                "ref_in_small": False, "ref_in_medium": False,
            }
            self.assertEqual(accept.classify(e_real, "demo", ctx=ctx, master_sha="sha_old"), "adjudicated:minor_accent")
            self.assertEqual(accept.classify(e_real, "demo", ctx=ctx, master_sha="sha_new"), "REVIEW")

        # 5. Negative regression: unresolved substitution without context/lexicon stays REVIEW
        e_bad = {
            "n": 6, "op": "replace", "ref": "mercy", "hyp_primary": "money",
            "context_ref": "have mercy on us", "time_s": [6.0, 6.5],
            "small_en": "have money on us", "medium_multilingual": "have money on us",
            "ref_in_small": False, "ref_in_medium": False,
        }
        self.assertEqual(accept.classify(e_bad), "REVIEW")


class TestSynthInstallArchive(unittest.TestCase):
    def test_xai_oauth_synth_imports_under_hermes_runtime_and_retake_restores_backup(self) -> None:
        runtime_helper = SCRIPTS_DIR / "hermes_runtime_script.py"
        synth_script = SCRIPTS_DIR / "grok_lesson_lane" / "xai_oauth_synth.py"
        help_proc = subprocess.run([sys.executable, str(runtime_helper), str(synth_script), "--help"], capture_output=True, text=True)
        self.assertEqual(help_proc.returncode, 0, msg=help_proc.stderr)

        hermes_repo = "/Users/ga/.hermes/hermes-agent"
        if hermes_repo not in sys.path:
            sys.path.insert(0, hermes_repo)
        from grok_lesson_lane import xai_oauth_synth

        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            stem = "demo"
            (ctx.root / stem).mkdir(parents=True)
            ev = {"kind": "speech", "role": "narration", "text": "Good morning children."}
            ctx.paths(stem)["manifest"].write_text(json.dumps({"events": [ev]}))
            _v, _l, raw = common.cache_path(ctx.root, ev)
            raw.parent.mkdir(parents=True)
            raw.write_bytes(b"original-good-take")

            with (
                mock.patch.object(xai_oauth_synth, "resolve_oauth", return_value={"provider": "xai-oauth", "api_key": "tok", "base_url": "https://api.x.ai/v1"}),
                mock.patch.object(xai_oauth_synth, "http_call", return_value=(403, {}, b"quota exhausted")),
            ):
                with self.assertRaises(xai_oauth_synth.QuotaStop):
                    xai_oauth_synth.retake(ctx, stem, [0])

            # Original fragment MUST be restored atomically after failure
            self.assertTrue(raw.exists())
            self.assertEqual(raw.read_bytes(), b"original-good-take")

    def test_install_patch_frontmatter(self) -> None:
        orig = b"---\ntitle: Sample\nupdated: 2026-12-14\n---\n\nBody paragraph.\n"
        patched = install_lessons.patch_frontmatter(orig, "04:12")
        install_lessons.check_patch(orig, patched, "04:12")
        with self.assertRaises(RuntimeError):
            install_lessons.patch_frontmatter(patched, "04:12")

        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            ctx.root.mkdir(parents=True)
            ctx.out_dir.mkdir(parents=True)
            ctx.src_snap.mkdir(parents=True)
            vault_dir = Path(td) / "vault"
            vault_dir.mkdir()
            note = vault_dir / "demo.md"
            note.write_bytes(orig)
            (ctx.src_snap / "demo.md").write_bytes(orig)
            ctx.freeze_path.write_text(json.dumps({
                "demo": {"path": str(note), "audio_dir": str(vault_dir / "audio"), "sha256": common.sha_b(orig)}
            }))
            (ctx.out_dir / "demo.tts-metadata.json").write_text(json.dumps({"duration": "04:12", "duration_seconds": 252.0, "source_sha256": common.sha_b(orig)}))
            meta = install_lessons.installed_meta(
                ctx, "demo",
                {"cue_count": 3, "diagnosis": "whole_file", "flagged_paragraphs": [], "timing_quality": {"early_word_anchored_count": 3, "late_word_anchored_count": 0, "estimated_or_interpolated_count": 0}},
                "vttsha", "2026-12-16T00:00:00+0000",
                source_body_sha256=install_lessons.written_units.source_body_sha256(orig.decode("utf-8")),
            )
            self.assertEqual(meta["source_body_sha256"], install_lessons.written_units.source_body_sha256(patched.decode("utf-8")))

    def test_archive_installed_ok_and_upload_chunk_size(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            ctx.archive_run = "test-archive-run"
            ctx.expected_lessons = 1
            ctx.root.mkdir(parents=True)
            ctx.out_dir.mkdir(parents=True)
            vault_audio = Path(td) / "vault_audio"
            vault_audio.mkdir()
            mp3 = vault_audio / "demo.mp3"
            mp3.write_bytes(b"audio")
            (ctx.out_dir / "demo.mp3").write_bytes(b"audio")
            sha = common.sha_f(mp3)
            (ctx.root / "install-journal.json").write_text(json.dumps({
                "items": {
                    "demo": {
                        "audio_dir": str(vault_audio),
                        "media": {"demo.mp3": {"sha256": sha, "bytes": 5}},
                        "frontmatter": {"status": "PATCHED"},
                    }
                }
            }))
            ok = archive_run.installed_ok(ctx)
            self.assertEqual(ok["problems"], [])
            ctx.expected_lessons = 2
            bad = archive_run.installed_ok(ctx)
            self.assertIn("expected 2", bad["problems"][0])

            # Upload flag check
            scr = archive_run._scratch(ctx)
            scr.mkdir(parents=True, exist_ok=True)
            zp = scr / f"{ctx.archive_run}.zip"
            zp.write_bytes(b"zip")
            man = {"package_bytes": 3, "package_md5": common.md5_f(zp)}
            (scr / "manifest.json").write_text(json.dumps(man))
            cmds: list[list[str]] = []

            def fake_run(cmd: list[str], **_kw) -> subprocess.CompletedProcess[str]:
                cmds.append(cmd)
                if cmd[:2] == ["rclone", "lsjson"] and "--hash" not in cmd:
                    return subprocess.CompletedProcess(cmd, 0, "[]", "")
                if cmd[:2] == ["rclone", "lsjson"] and "--hash" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, json.dumps([{"Name": zp.name, "Size": 3, "Hashes": {"md5": man["package_md5"]}}]), "")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with mock.patch.object(subprocess, "run", side_effect=fake_run):
                up = archive_run.upload(ctx)
            self.assertTrue(up["ok"])
            zip_cmd = next(c for c in cmds if c[:2] == ["rclone", "copy"] and zp.name in c[2])
            self.assertIn("--drive-chunk-size", zip_cmd)
            self.assertIn("64M", zip_cmd)

    def test_dataless_detection_standalone_readmore_circa_and_replace_frontmatter(self) -> None:
        # 1. is_dataless + gdrive_remote_for_path + safe_read short-circuit
        fake_stat = mock.Mock(st_flags=common.SF_DATALESS, st_blocks=0, st_size=1024)
        with mock.patch("os.stat", return_value=fake_stat):
            self.assertTrue(common.is_dataless(Path("/tmp/stub.mp3")))
            self.assertIsNone(install_lessons.safe_read(Path("/tmp/stub.mp3")))
        real_stat = mock.Mock(st_flags=0, st_blocks=8, st_size=1024)
        with mock.patch("os.stat", return_value=real_stat):
            self.assertFalse(common.is_dataless(Path("/tmp/real.mp3")))
        remote = common.gdrive_remote_for_path(
            Path(common.GDRIVE_MOUNT_PREFIX + "Hermes/file.mp3")
        )
        self.assertEqual(remote, "gdrive:Hermes/file.mp3")
        self.assertIsNone(common.gdrive_remote_for_path(Path("/tmp/local.mp3")))

        # 2. standalone freeze (no "Standalone." announcement), Read More excluded, c. 228-341 AD -> circa
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            standalone_dir = tdp / "Standalone"
            standalone_dir.mkdir(parents=True)
            note = standalone_dir / "demo-standalone.md"
            note.write_text(
                "---\n"
                "title: Demo Lesson\n"
                "category: standalone\n"
                "updated: 2026-12-09\n"
                "audio:\n"
                "  status: stale\n"
                '  duration: "6:53"\n'
                '  transcript: ""\n'
                '  spotify: ""\n'
                "---\n\n"
                "## History\n\n"
                "St. Paul lived c. 228–341 AD in the desert.\n\n"
                "### Read More\n\n"
                "- [Other Link](/other)\n\n"
                "## Discussion Questions\n\n"
                "1. What did you learn?\n",
                encoding="utf-8",
            )
            ctx = common.load_context(tdp / "ws")
            prepare_and_assemble.freeze_notes(ctx, [note], out_dir=tdp / "out", archive_run="demo-run")
            self.assertEqual(ctx.freeze["demo-standalone"]["series_spoken"], "")
            prepare_and_assemble.prepare(ctx, "demo-standalone")
            tr = ctx.paths("demo-standalone")["transcript"].read_text(encoding="utf-8")
            self.assertNotIn("Standalone", tr)
            self.assertIn("circa 228 to 341 A D", tr)
            self.assertNotIn("Other Link", tr)
            self.assertIn("Discussion Questions", tr)

        # 3. patch_frontmatter_replace clears status: stale & updates duration only
        orig = (
            b"---\n"
            b'title: "Paradise"\n'
            b'updated: "2026-12-09"\n'
            b"audio:\n"
            b"  status: stale\n"
            b'  duration: "6:53"\n'
            b'  transcript: ""\n'
            b'  spotify: ""\n'
            b"fathers:\n"
            b'  - "Athanasius"\n'
            b"---\n\nBody text.\n"
        )
        replaced = install_lessons.patch_frontmatter_replace(orig, "7:15")
        install_lessons.check_patch_replace(orig, replaced, "7:15")
        self.assertNotIn(b"status:", replaced)
        self.assertIn(b'duration: "7:15"', replaced)

        # 4. archive_run.installed_ok accepts REPLACED
        with tempfile.TemporaryDirectory() as td:
            ctx = common.load_context(Path(td) / "ws")
            ctx.out_dir = Path(td) / "out"
            ctx.expected_lessons = 1
            ctx.root.mkdir(parents=True)
            ctx.out_dir.mkdir(parents=True)
            va = Path(td) / "va"
            va.mkdir()
            mp3 = va / "demo.mp3"
            mp3.write_bytes(b"audio")
            (ctx.out_dir / "demo.mp3").write_bytes(b"audio")
            (ctx.root / "install-journal.json").write_text(json.dumps({
                "items": {
                    "demo": {
                        "audio_dir": str(va),
                        "media": {"demo.mp3": {"sha256": common.sha_f(mp3), "bytes": 5}},
                        "frontmatter": {"status": "REPLACED"},
                    }
                }
            }))
            self.assertEqual(archive_run.installed_ok(ctx)["problems"], [])


if __name__ == "__main__":
    unittest.main()
