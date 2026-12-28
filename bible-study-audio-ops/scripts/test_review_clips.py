"""Before/after review clips. SYNTHETIC ffmpeg tone fixtures only; real ffmpeg/ffprobe, no TTS/ASR."""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import review_clips as rc


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tone(path, freq, seconds):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'sine=frequency={freq}:sample_rate=44100:duration={seconds}',
                    '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '128k', str(path)], check=True)
    return path


class ReviewClipTests(unittest.TestCase):
    """All media here is synthetic (sine tones), never study audio."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.masters = self.root / 'masters dir'
        self.masters.mkdir()
        self.original = tone(self.masters / 'synthetic original.mp3', 440, 10)
        self.corrected = tone(self.masters / 'synthetic corrected.mp3', 660, 12)
        self.before = {p: sha(p) for p in (self.original, self.corrected)}
        self.out = self.root / 'clips'

    def spec(self, **clip):
        base = {'id': 'ref-66', 'original': {'start': 2.0, 'end': 5.5}, 'corrected': {'start': 2.5, 'end': 6.5},
                'claim': 'synthetic: original speaks the wrong reference', 'listen_for': 'synthetic: hear the range endpoint',
                'expected': 'twenty-four'}
        base.update(clip)
        return {'original': {'path': str(self.original), 'sha256': self.before[self.original]},
                'corrected': {'path': str(self.corrected), 'sha256': self.before[self.corrected]},
                'clips': [base]}

    def run_spec(self, spec, **kw):
        return rc.extract(spec, out_root=self.out, **kw)

    def assertMastersUntouched(self):
        self.assertEqual(self.before, {p: sha(p) for p in self.before})

    def test_extracts_both_versions_with_hash_bound_receipt(self):
        r = self.run_spec(self.spec())
        receipt = json.loads(Path(r['receipt']['path']).read_text())
        self.assertEqual(r['receipt']['sha256'], sha(r['receipt']['path']))
        [clip] = receipt['clips']
        for version, (start, end) in (('original', (2.0, 5.5)), ('corrected', (2.5, 6.5))):
            v = clip[version]
            self.assertEqual(v['parent_sha256'], self.before[getattr(self, version)])
            self.assertEqual((v['start'], v['end']), (start, end))
            self.assertEqual(v['clip_sha256'], sha(v['path']))
            self.assertNotIn(' ', v['path'])
            self.assertLessEqual(abs(v['measured_seconds'] - (end - start)), rc.DURATION_TOLERANCE)
            self.assertTrue(v['full_decode_ok'])
        self.assertEqual(clip['original']['label'], 'original')
        self.assertEqual(receipt['perceptual_assessment'], 'not_assessed')
        self.assertEqual([m for m in r['media']], [clip['original']['path'], clip['corrected']['path']])
        self.assertTrue(str(Path(r['receipt']['path']).parent).startswith(str(self.out.resolve())))
        self.assertMastersUntouched()

    def test_default_root_is_durable_audio_cache_not_scratch(self):
        self.assertEqual(rc.DEFAULT_ROOT, Path.home() / '.hermes' / 'audio_cache' / 'review-clips')
        self.assertNotIn('scratch', str(rc.DEFAULT_ROOT))

    def test_key_dir_is_stable_and_rerun_reuses_verified_receipt(self):
        a = self.run_spec(self.spec())
        b = self.run_spec(self.spec())
        self.assertEqual(a['receipt'], b['receipt'])
        self.assertTrue(b['reused'])
        clip = Path(a['media'][0])
        clip.write_bytes(clip.read_bytes() + b'x')
        with self.assertRaisesRegex(ValueError, 'existing'):
            self.run_spec(self.spec())

    def test_malformed_ranges_fail_closed_before_any_output(self):
        bad = [{'original': {'start': -1, 'end': 2}}, {'original': {'start': 3, 'end': 3}},
               {'original': {'start': 4, 'end': 2}}, {'original': {'start': float('nan'), 'end': 2}},
               {'original': {'start': '1', 'end': 2}}, {'original': {'start': True, 'end': 2}},
               {'original': {'start': 1}}, {'original': None}, {'id': 'has space'}, {'id': '../escape'},
               {'original': {'start': 8.0, 'end': 10.5}},  # beyond duration: never silently clipped
               {'corrected': {'start': 0, 'end': rc.MAX_CLIP_SECONDS + 1}}, {'listen_for': ''}, {'claim': None}]
        for patch_ in bad:
            with self.subTest(patch=patch_):
                with self.assertRaises(ValueError):
                    self.run_spec(self.spec(**patch_))
                self.assertFalse(self.out.exists() and any(self.out.iterdir()))
        self.assertMastersUntouched()

    def test_expected_parent_hash_mismatch_and_alias_parents_are_refused(self):
        spec = self.spec(); spec['original']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'sha256'):
            self.run_spec(spec)
        spec = self.spec(); spec['corrected'] = dict(spec['original'])
        with self.assertRaisesRegex(ValueError, 'same'):
            self.run_spec(spec)
        link = self.root / 'link.mp3'; link.symlink_to(self.original)
        spec = self.spec(); spec['corrected'] = {'path': str(link)}
        with self.assertRaisesRegex(ValueError, 'same'):
            self.run_spec(spec)

    def test_optional_expected_hash_still_freezes_parent(self):
        spec = self.spec(); del spec['corrected']['sha256']
        r = self.run_spec(spec)
        receipt = json.loads(Path(r['receipt']['path']).read_text())
        self.assertEqual(receipt['corrected_master']['sha256'], self.before[self.corrected])
        self.assertIsNone(receipt['corrected_master']['expected_sha256'])

    def test_parent_drift_during_extraction_fails_and_leaves_no_receipt(self):
        real = rc._extract_clip
        def drifting(src, start, end, out):
            real(src, start, end, out)
            if Path(src) == self.corrected.resolve():
                self.corrected.write_bytes(self.corrected.read_bytes() + b'drift')
        with patch.object(rc, '_extract_clip', drifting):
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.run_spec(self.spec())
        self.assertFalse(self.out.exists() and any(p.name.endswith('.json') for p in self.out.rglob('*')))

    def test_silent_truncation_is_detected_by_measured_duration(self):
        real = rc._extract_clip
        def short(src, start, end, out):
            real(src, start, start + (end - start) / 2, out)
        with patch.object(rc, '_extract_clip', short):
            with self.assertRaisesRegex(ValueError, 'duration'):
                self.run_spec(self.spec())

    def test_outputs_can_never_overwrite_a_master(self):
        key = rc.key_for(self.spec(), self.before[self.original], self.before[self.corrected])
        target = self.out.resolve() / key / 'ref-66-original.wav'
        target.parent.mkdir(parents=True)
        spec = self.spec(); spec['original']['path'] = str(target)
        self.original.rename(target)
        self.before = {target: self.before[self.original], self.corrected: self.before[self.corrected]}
        with self.assertRaisesRegex(ValueError, 'master'):
            self.run_spec(spec)
        self.assertMastersUntouched()

    def test_ambiguous_clip_requires_alternatives_and_holds_repair(self):
        with self.assertRaises(ValueError):
            self.run_spec(self.spec(ambiguous=True))
        r = self.run_spec(self.spec(ambiguous=True, alternatives=['twenty-four', 'forty-two'],
                                    question='Which number do you hear after "one to"?'))
        clip = json.loads(Path(r['receipt']['path']).read_text())['clips'][0]
        self.assertTrue(clip['decision_required']); self.assertTrue(clip['repair_hold'])
        self.assertEqual(clip['alternatives'], ['twenty-four', 'forty-two'])

    def single_spec(self):
        spec = self.spec(ambiguous=True, alternatives=['clear', 'unclear'], question='Is the word intelligible?')
        del spec['corrected']
        del spec['clips'][0]['corrected']
        spec['mode'] = 'ambiguity_only'
        return spec

    def test_original_only_ambiguity_extracts_one_clip_and_reuses(self):
        spec = self.single_spec()
        r = self.run_spec(spec)
        self.assertEqual(len(r['media']), 1)
        receipt = json.loads(Path(r['receipt']['path']).read_text())
        self.assertIsNone(receipt['corrected_master'])
        self.assertEqual(receipt['mode'], 'ambiguity_only')
        self.assertTrue(receipt['clips'][0]['repair_hold'])
        self.assertNotIn('corrected', receipt['clips'][0])
        self.assertEqual(self.run_spec(spec)['receipt'], r['receipt'])
        self.assertMastersUntouched()

    def test_original_only_mode_fails_closed_on_nonambiguity_or_invented_correction(self):
        for change in ('not_ambiguous', 'corrected_master', 'corrected_range', 'bad_mode', 'missing_alternatives'):
            spec = self.single_spec()
            if change == 'not_ambiguous':
                spec['clips'][0]['ambiguous'] = False
            elif change == 'corrected_master':
                spec['corrected'] = {'path': str(self.corrected)}
            elif change == 'corrected_range':
                spec['clips'][0]['corrected'] = {'start': 0, 'end': 1}
            elif change == 'bad_mode':
                spec['mode'] = 'unknown'
            else:
                del spec['clips'][0]['alternatives']
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_spec(spec)
        self.assertFalse(self.out.exists())

    def test_wrong_label_only_with_verified_fault_evidence(self):
        ev = self.root / 'asr.json'; ev.write_text('{"synthetic": true}')
        r = self.run_spec(self.spec(demonstrated_fault={'evidence': [{'path': str(ev), 'sha256': sha(ev)}]}))
        clip = json.loads(Path(r['receipt']['path']).read_text())['clips'][0]
        self.assertEqual(clip['original']['label'], 'wrong')
        with self.assertRaises(ValueError):
            self.run_spec(self.spec(id='other', demonstrated_fault={'evidence': [{'path': str(ev), 'sha256': '1' * 64}]}))
        with self.assertRaises(ValueError):
            self.run_spec(self.spec(id='other2', demonstrated_fault={'evidence': []}))

    def test_cli_prints_compact_json_and_media_lines_without_touching_masters(self):
        spec_path = self.root / 'spec.json'; spec_path.write_text(json.dumps(self.spec()))
        r = subprocess.run([sys.executable, rc.__file__, '--spec', str(spec_path), '--out-root', str(self.out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        data = json.loads(lines[0])
        self.assertEqual(data['perceptual_assessment'], 'not_assessed')
        self.assertEqual([l for l in lines[1:]], ['MEDIA:' + m for m in data['media']])
        bad = self.root / 'bad.json'; bad.write_text(json.dumps(self.spec(original={'start': 9, 'end': 30})))
        r = subprocess.run([sys.executable, rc.__file__, '--spec', str(bad), '--out-root', str(self.out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn('error', json.loads(r.stdout))
        self.assertMastersUntouched()


if __name__ == '__main__':
    unittest.main()
