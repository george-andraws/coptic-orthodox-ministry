"""Deterministic audio-only coverage preflight; synthetic fixtures, no model/ASR calls."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import coverage_preflight as cp

SOURCE = ('---\ntitle: "John 4 - Guide"\n---\n# Session Title\n\n'
          'Jesus came to a town of Samaria called Sychar near the field. He sat by the well at noon.\n\n'
          '## Meeting at the Well\n\n'
          'The Coptic Church reads John 4:1-24 at the Pentecost prostration service each year.\n\n'
          '## Living Water\n\n'
          'Living water is the gift of the Spirit given to all who ask the Lord in faith.\n')
SPOKEN = ['Session Title',
          'Jesus came to a town of Samaria called Sychar near the field. He sat by the well at noon.',
          'Meeting at the Well',
          'The Coptic Church reads John 4:1-24 at the Pentecost prostration service each year.',
          'Living Water',
          'Living water is the gift of the Spirit given to all who ask the Lord in faith.']
ROLES = ['narrator', 'narrator', 'narrator', 'narrator', 'narrator', 'scripture']


def body_sha(text=SOURCE):
    return hashlib.sha256(text.split('\n---\n', 1)[1].encode()).hexdigest()


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def files(self, spoken, exclusions=None, script=None, hashes=None, source=SOURCE):
        (self.root / 's.md').write_text(source)
        segs = [{'session': 8, 'order': i + 1, 'role': ROLES[i] if i < len(ROLES) else 'narrator', 'text': t}
                for i, t in enumerate(spoken)]
        manifest = {'sessions': [{'session': 8}], 'segments': segs}
        if exclusions is not None:
            manifest['written_unit_exclusions'] = exclusions
        results = [{'session': 8, 'order': s['order'],
                    'text_hash': (hashes or {}).get(s['order'], hashlib.sha256(s['text'].encode()).hexdigest()),
                    'audio': {'status': 'generated', 'sha256': '0' * 64}} for s in segs]
        (self.root / 'm.json').write_text(json.dumps(manifest))
        (self.root / 'g.json').write_text(json.dumps({'status': 'ready', 'results': results}))
        (self.root / 'script.txt').write_text(script if script is not None else '\n\n'.join(spoken) + '\n')
        return [self.root / n for n in ('s.md', 'script.txt', 'm.json', 'g.json')]

    def run_preflight(self, *args, **kw):
        return cp.preflight(*self.files(*args, **kw), 8)

    def test_exact_retained_coverage_passes_without_claiming_semantic_review(self):
        r = self.run_preflight(SPOKEN)
        self.assertTrue(r['passed'])
        self.assertEqual(r['discrepancies'], [])
        self.assertEqual(r['excluded_heading_proposals'], [])
        self.assertEqual(r['unresolved_findings'], [])
        self.assertEqual(r['kind'], 'coverage_preflight')
        self.assertIs(r['complete_source_review'], False)
        self.assertIs(r['complete_script_review'], False)
        self.assertEqual(r['model_calls'], 0)
        self.assertEqual(r['semantic_review'], 'not_performed')

    def test_all_unspoken_headings_are_proposed_together_never_accepted(self):
        spoken = [SPOKEN[0], SPOKEN[1], SPOKEN[3], SPOKEN[5]]
        r = self.run_preflight(spoken)
        self.assertFalse(r['passed'])
        self.assertEqual(r['discrepancies'], [])
        got = [(p['source_unit_index'], p['text']) for p in r['excluded_heading_proposals']]
        self.assertEqual(got, [(2, 'Meeting at the Well'), (4, 'Living Water')])
        for p in r['excluded_heading_proposals']:
            self.assertIs(p['accepted'], False)
            self.assertEqual(p['entry']['source_body_sha256'], body_sha())
            self.assertEqual(p['entry']['kind'], 'heading')
        self.assertEqual(len(r['unresolved_findings']), 2)

    def test_reviewed_manifest_exclusions_apply_and_pass(self):
        spoken = [SPOKEN[0], SPOKEN[1], SPOKEN[3], SPOKEN[5]]
        first = self.run_preflight(spoken)
        entries = [dict(p['entry'], reason='absent from original staging; reviewed') for p in first['excluded_heading_proposals']]
        r = self.run_preflight(spoken, exclusions=entries)
        self.assertTrue(r['passed'], r)
        self.assertEqual([e['source_unit_index'] for e in r['applied_exclusions']], [2, 4])

    def test_missed_prose_is_a_blocking_discrepancy_with_unit_identity(self):
        spoken = list(SPOKEN)
        spoken[1] = 'Jesus came to a town of Samaria called Sychar near the field.'
        r = self.run_preflight(spoken)
        self.assertFalse(r['passed'])
        [d] = r['discrepancies']
        self.assertEqual(d['type'], 'missing_from_staging')
        self.assertEqual(d['source_unit_index'], 1)
        self.assertEqual(d['written_tokens'], ['he', 'sat', 'by', 'the', 'well', 'at', 'noon'])
        self.assertEqual(d['decision'], 'escalate')

    def test_duplicate_spoken_sentence_is_flagged_as_duplicate(self):
        spoken = list(SPOKEN)
        spoken[5] = SPOKEN[5] + ' ' + SPOKEN[5]
        r = self.run_preflight(spoken)
        [d] = r['discrepancies']
        self.assertEqual(d['type'], 'extra_in_staging')
        self.assertTrue(d['duplicate'])
        self.assertEqual(d['segment_order'], 6)
        self.assertEqual(d['segment_role'], 'scripture')

    def test_reference_42_vs_24_is_a_numeric_substitution_never_normalized(self):
        spoken = list(SPOKEN)
        spoken[3] = SPOKEN[3].replace('4:1-24', '4:1-42')
        r = self.run_preflight(spoken)
        self.assertFalse(r['passed'])
        [d] = r['discrepancies']
        self.assertEqual(d['type'], 'substitution')
        self.assertTrue(d['numeric'])
        self.assertEqual((d['written_tokens'], d['staged_tokens']), (['24'], ['42']))

    def test_spoken_reference_verbalization_is_reported_not_blocking(self):
        spoken = list(SPOKEN)
        spoken[3] = SPOKEN[3].replace('John 4:1-24', 'John 4 verses 1 to 24')
        r = self.run_preflight(spoken)
        self.assertTrue(r['passed'], r['discrepancies'])
        self.assertEqual(r['normalizations']['reference_verbalization'], {'written_units': 1, 'staged_segments': 0})
        spoken[3] = SPOKEN[3].replace('John 4:1-24', 'John 4 verses 1 to 42')
        r = self.run_preflight(spoken)
        self.assertFalse(r['passed'])
        self.assertTrue(any(d['numeric'] for d in r['discrepancies']))

    def test_every_discrepancy_reported_at_once(self):
        spoken = [SPOKEN[0], 'Jesus came to a town of Samaria called Sychar near the field.',
                  SPOKEN[3].replace('4:1-24', '4:1-42'), SPOKEN[5] + ' ' + SPOKEN[5]]
        r = self.run_preflight(spoken)
        self.assertEqual(sorted(d['type'] for d in r['discrepancies']),
                         ['extra_in_staging', 'missing_from_staging', 'substitution'])
        self.assertEqual(len(r['excluded_heading_proposals']), 2)
        self.assertEqual(len(r['unresolved_findings']), 5)
        self.assertEqual(len({d['id'] for d in r['discrepancies']}), 3)

    def test_original_staging_script_must_match_manifest_segments(self):
        r = self.run_preflight(SPOKEN, script='\n\n'.join(SPOKEN[:-1]) + '\n\nSomething else entirely was consumed.\n')
        self.assertFalse(r['passed'])
        self.assertIn('staging_script_mismatch', [d['type'] for d in r['discrepancies']])

    def test_generation_status_text_hash_must_match_manifest_text(self):
        r = self.run_preflight(SPOKEN, hashes={4: 'f' * 64})
        self.assertFalse(r['passed'])
        [d] = r['discrepancies']
        self.assertEqual((d['type'], d['segment_order']), ('segment_text_hash_mismatch', 4))

    def test_invalid_exclusion_or_incomplete_status_fails_closed(self):
        bad = [{'session': 8, 'source_body_sha256': body_sha(), 'source_unit_index': 1, 'kind': 'heading',
                'text': 'x', 'reason': 'r'}]
        with self.assertRaises(ValueError):
            self.run_preflight(SPOKEN, exclusions=bad)
        paths = self.files(SPOKEN)
        paths[3].write_text(json.dumps({'status': 'running', 'results': []}))
        with self.assertRaises(ValueError):
            cp.preflight(*paths, 8)

    def test_fingerprint_is_deterministic_and_input_bound(self):
        a = self.run_preflight(SPOKEN)
        b = self.run_preflight(SPOKEN)
        self.assertEqual(a['fingerprint'], b['fingerprint'])
        spoken = list(SPOKEN); spoken[5] = spoken[5].replace('faith', 'hope')
        self.assertNotEqual(a['fingerprint'], self.run_preflight(spoken)['fingerprint'])

    def test_cli_writes_receipt_only_to_output_dir_and_is_read_only_on_inputs(self):
        paths = self.files([SPOKEN[0], SPOKEN[1], SPOKEN[3], SPOKEN[5]])
        before = {str(p): p.read_bytes() for p in paths}
        out = self.root / 'out'
        result = subprocess.run([sys.executable, cp.__file__, '--source', str(paths[0]), '--script', str(paths[1]),
                                 '--manifest', str(paths[2]), '--generation-status', str(paths[3]),
                                 '--session', '8', '--output-dir', str(out)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        printed = json.loads(result.stdout)
        self.assertFalse(printed['passed'])
        self.assertEqual(len(printed['excluded_heading_proposals']), 2)
        self.assertEqual(before, {str(p): p.read_bytes() for p in paths})
        [receipt] = list(out.iterdir())
        self.assertEqual(printed['receipt']['sha256'], hashlib.sha256(receipt.read_bytes()).hexdigest())
        data = json.loads(receipt.read_text())
        self.assertEqual({e['path'] for e in data['evidence']} >= {str(p.resolve()) for p in paths}, True)


if __name__ == '__main__':
    unittest.main()
