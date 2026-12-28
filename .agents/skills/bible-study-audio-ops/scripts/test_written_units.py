"""Explicit unspoken-heading written-view exclusions; synthetic fixtures only."""
import copy
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

import make_narration_vtt as vt

SOURCE = ('---\ntitle: "John 4:1-26 - Guide"\naudio:\n  cache_version: "v1"\n---\n'
          '# Session Title\n\nOpening sentence one. Opening sentence two.\n\n'
          '## Meeting at the Well\n\nJesus came to a town of Samaria. He sat by the well.\n\n'
          '## Encountering Christ\n\nThe woman left her water jar.\n')
STAGED = ['Session Title', 'Opening sentence one. Opening sentence two.',
          'Jesus came to a town of Samaria. He sat by the well.', 'The woman left her water jar.']
# extract_written_units indexes: 0 Session Title, 1 opening, 2 Meeting heading,
# 3 Samaria paragraph, 4 Encountering heading, 5 water-jar paragraph.


def body_sha(text=SOURCE):
    return hashlib.sha256(text.split('\n---\n', 1)[1].encode('utf-8')).hexdigest()


def entry(index, text, session=8, sha=None, **extra):
    value = dict(session=session, source_body_sha256=sha or body_sha(), source_unit_index=index,
                 kind='heading', text=text, reason='unspoken heading absent from original staging')
    value.update(extra)
    return value


def manifest(entries=None, sessions=(7, 8), staged=STAGED, session=8):
    data = {'sessions': [{'session': s} for s in sessions],
            'segments': [{'session': session, 'order': i, 'text': t} for i, t in enumerate(staged)]}
    if entries is not None:
        data['written_unit_exclusions'] = entries
    status = {'status': 'ready', 'results': [{'session': session, 'order': i,
              'audio': {'status': 'cached', 'sha256': '0' * 64}} for i in range(len(staged))]}
    return data, status


HEADINGS = [entry(2, 'Meeting at the Well'), entry(4, 'Encountering Christ')]


class WrittenUnitsTests(unittest.TestCase):
    def setUp(self):
        import written_units
        self.wu = written_units

    def view(self, entries, session=8, staged=STAGED, source=SOURCE):
        data, status = manifest(entries, staged=staged)
        return self.wu.build_view(source, data, status, session)

    def test_source_body_matches_builder_split_and_is_frontmatter_independent(self):
        self.assertEqual(self.wu.source_body(SOURCE), SOURCE.split('\n---\n', 1)[1])
        self.assertTrue(self.wu.source_body(SOURCE).startswith('# Session Title'))
        self.assertEqual(self.wu.source_body_sha256(SOURCE), body_sha())
        changed_fm = SOURCE.replace('cache_version: "v1"', 'cache_version: "v2"')
        self.assertEqual(self.wu.source_body_sha256(changed_fm), body_sha())
        plain = '# Title\n\nBody.\n'
        self.assertEqual(self.wu.source_body(plain), plain)

    def test_default_without_field_is_exact_builder_units_and_needs_no_plan(self):
        units, applied = self.wu.build_view(SOURCE, {'segments': []}, {'status': 'not-ready'}, 8)
        self.assertEqual(units, vt.extract_written_units(SOURCE))
        self.assertEqual(applied, [])
        units, applied = self.view([entry(2, 'Meeting at the Well', session=7, sha='a' * 64)])
        self.assertEqual(units, vt.extract_written_units(SOURCE))  # other-session entry ignored
        self.assertEqual(applied, [])

    def test_exact_unspoken_headings_are_excluded_and_all_other_units_kept_in_order(self):
        units, applied = self.view(list(reversed(HEADINGS)))
        original = vt.extract_written_units(SOURCE)
        self.assertEqual(units, [u for i, u in enumerate(original) if i not in (2, 4)])
        self.assertEqual([a['source_unit_index'] for a in applied], [2, 4])
        self.assertEqual(applied, HEADINGS)
        sentences = self.wu.expected_sentences(units)
        self.assertNotIn('Meeting at the Well', sentences)
        self.assertNotIn('Encountering Christ', sentences)
        self.assertEqual(sentences[0], 'Session Title')
        self.assertEqual(len(sentences), sum(len(u['sentences']) for u in original) - 2)

    def test_prose_exclusion_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'heading'):
            self.view([entry(3, 'Jesus came to a town of Samaria. He sat by the well.')])
        with self.assertRaisesRegex(ValueError, 'heading'):
            self.view([dict(entry(3, 'Jesus came to a town of Samaria. He sat by the well.'), kind='paragraph')])

    def test_source_body_drift_is_refused(self):
        drifted = SOURCE.replace('water jar', 'water pot')
        with self.assertRaisesRegex(ValueError, 'drift'):
            self.view(HEADINGS, source=drifted)

    def test_incorrect_index_or_text_is_refused(self):
        for bad in (entry(1, 'Meeting at the Well'), entry(4, 'Meeting at the Well'),
                    entry(2, 'Meeting at the well'), entry(99, 'Meeting at the Well')):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'index|text|range'):
                self.view([bad])

    def test_heading_present_in_staging_must_be_cued_not_excluded(self):
        spoken = STAGED[:2] + ['Meeting at the Well.'] + STAGED[2:]
        with self.assertRaisesRegex(ValueError, 'staging'):
            self.view(HEADINGS, staged=spoken)
        across = STAGED[:2] + ['A first meeting,', 'at the well, Jesus came to a town of Samaria. He sat by the well.'] + STAGED[3:]
        with self.assertRaisesRegex(ValueError, 'staging'):
            self.view([HEADINGS[0]], staged=across)

    def test_wrong_session_is_not_applied_and_mislabeled_session_drift_fails(self):
        # The S8 entry cannot remove units from S7's view.
        units, applied = self.view(HEADINGS, session=7)
        self.assertEqual((units, applied), (vt.extract_written_units(SOURCE), []))
        other = SOURCE.replace('water jar', 'water pot')
        data, status = manifest([entry(2, 'Meeting at the Well', session=7)], session=7)
        with self.assertRaisesRegex(ValueError, 'drift'):
            self.wu.build_view(other, data, status, 7)
        with self.assertRaisesRegex(ValueError, 'session'):
            self.view([entry(2, 'Meeting at the Well', session=9)])

    def test_unknown_duplicate_and_malformed_entries_fail_closed(self):
        cases = [
            'not-a-list',
            [entry(2, 'Meeting at the Well', surprise=True)],
            [{k: v for k, v in entry(2, 'Meeting at the Well').items() if k != 'reason'}],
            [entry(2, 'Meeting at the Well'), entry(2, 'Meeting at the Well')],
            [entry(2, 'Meeting at the Well', session=True)],
            [entry(2, 'Meeting at the Well', reason=' ')],
            [entry(2, 'Meeting at the Well', sha='XYZ')],
            [entry(True, 'Meeting at the Well')],
            [entry(-1, 'Meeting at the Well')],
        ]
        for bad in cases:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.view(bad)
        # Malformed entries are refused even when building a different session.
        with self.assertRaises(ValueError):
            self.view([entry(2, 'Meeting at the Well', surprise=True)], session=7)

    def test_cli_lists_body_sha_heading_indexes_and_applied_view(self):
        import tempfile, os
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            (root / 's.md').write_text(SOURCE)
            data, status = manifest(HEADINGS)
            (root / 'm.json').write_text(json.dumps(data)); (root / 'g.json').write_text(json.dumps(status))
            script = Path(self.wu.__file__)
            out = subprocess.run([sys.executable, str(script), '--source', str(root / 's.md')],
                                 capture_output=True, text=True, check=True)
            info = json.loads(out.stdout)
            self.assertEqual(info['source_body_sha256'], body_sha())
            self.assertEqual(info['headings'], [{'source_unit_index': 0, 'text': 'Session Title'},
                                                {'source_unit_index': 2, 'text': 'Meeting at the Well'},
                                                {'source_unit_index': 4, 'text': 'Encountering Christ'}])
            out = subprocess.run([sys.executable, str(script), '--source', str(root / 's.md'), '--manifest', str(root / 'm.json'),
                                  '--generation-status', str(root / 'g.json'), '--session', '8'],
                                 capture_output=True, text=True, check=True)
            info = json.loads(out.stdout)
            units, _ = self.view(HEADINGS)
            sentences = self.wu.expected_sentences(units)
            self.assertEqual(info['written_unit_exclusions'], HEADINGS)
            self.assertEqual(info['expected_sentences'], len(sentences))
            self.assertEqual(info['expected_sentences_sha256'],
                             hashlib.sha256(json.dumps(sentences, ensure_ascii=False).encode()).hexdigest())
            cues = [{'index': i, 'text': t, 'start': i - 1.0, 'end': float(i)} for i, t in enumerate(sentences, 1)]
            (root / 'ok.vtt').write_text(vt.render_vtt(cues, '0' * 64, '0' * 64, len(cues)))
            (root / 'bad.vtt').write_text(vt.render_vtt(cues[:2] + [dict(cues[2], text='Meeting at the Well')] + cues[2:], '0' * 64, '0' * 64, len(cues)))
            args = [sys.executable, str(script), '--source', str(root / 's.md'), '--manifest', str(root / 'm.json'),
                    '--generation-status', str(root / 'g.json'), '--session', '8', '--vtt']
            ok = subprocess.run(args + [str(root / 'ok.vtt')], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stdout); self.assertTrue(json.loads(ok.stdout)['vtt_cue_text_match'])
            bad = subprocess.run(args + [str(root / 'bad.vtt')], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2); self.assertFalse(json.loads(bad.stdout)['vtt_cue_text_match'])


PRAYER = 'Prayer begins when need meets even a partial recognition of the One before us.'
QUESTIONS = "The woman's questions about the deep well and Jacob are sensible within the image she has been given."
OPENING = 'Jesus promises living water to a thirsty woman who came alone to the well at noon.'
LATER = ('The image is also older than this conversation and runs through the prophets, who speak of a fountain '
         'of living water, broken cisterns, a river from the temple and a day when living water flows from Jerusalem.')
REPEATED = ('---\ntitle: \"t\"\n---\n# Session Title\n\n' + OPENING + '\n\n' + 'Grace awakens the request it intends to answer. '
            + PRAYER + '\n\n## Living Water\n\n' + QUESTIONS + ' In ordinary Greek, living water can mean fresh water.\n\n'
            + LATER + '\n')
# units: 0 title, 1 opening (says "living water"), 2 prayer paragraph, 3 heading, 4 questions paragraph, 5 later
R_STAGED = ['Session Title', OPENING, 'Grace awakens the request it intends to answer. ' + PRAYER,
            QUESTIONS + ' In ordinary Greek, living water can mean fresh water.', LATER]


def r_entry(index=3, text='Living Water', source=REPEATED, **extra):
    return entry(index, text, sha=body_sha(source), **extra)


class AnchoredRepeatedHeadingTests(unittest.TestCase):
    """A heading phrase spoken elsewhere may be excluded only at a proven unspoken source position."""

    def setUp(self):
        import written_units
        self.wu = written_units

    def view(self, staged=R_STAGED, source=REPEATED, entries=None, evidence=False):
        data, status = manifest([r_entry(source=source)] if entries is None else entries, staged=staged)
        if evidence:
            return self.wu.build_view_with_evidence(source, data, status, 8)
        return self.wu.build_view(source, data, status, 8)

    def test_repeated_phrase_excluded_only_by_exact_contiguous_unique_neighbor_sentences(self):
        units, applied, evidence = self.view(evidence=True)
        original = vt.extract_written_units(REPEATED)
        self.assertEqual(original[3], {**original[3], 'kind': 'heading', 'text': 'Living Water'})
        self.assertEqual(units, [u for i, u in enumerate(original) if i != 3])
        self.assertEqual(applied, [r_entry()])  # applied set stays exactly the manifest entries
        [ev] = evidence
        self.assertEqual(ev['method'], 'anchored_source_position')
        self.assertEqual(ev['previous_anchor']['sentence'], PRAYER)
        self.assertEqual(ev['next_anchor']['sentence'], QUESTIONS)
        self.assertEqual(ev['previous_anchor']['staged_token_span'][1], ev['next_anchor']['staged_token_span'][0])
        self.assertEqual(ev['staged_boundary_token'], ev['next_anchor']['staged_token_span'][0])
        self.assertGreaterEqual(ev['heading_occurrences_elsewhere_in_staging'], 2)
        self.assertEqual(self.view(), (units, applied))

    def test_absent_heading_keeps_old_path_and_reports_it(self):
        _units, _applied, evidence = self.wu.build_view_with_evidence(SOURCE, *manifest(HEADINGS), 8)
        self.assertEqual([e['method'] for e in evidence], ['absent_from_staging'] * 2)

    def test_heading_actually_spoken_at_its_position_is_refused_even_if_repeated_elsewhere(self):
        for spoken in (['Living Water.'], ['Living water'], ['Living', 'Water.']):
            staged = R_STAGED[:3] + spoken + R_STAGED[3:]
            with self.subTest(spoken=spoken), self.assertRaisesRegex(ValueError, 'staging'):
                self.view(staged=staged)
        glued = R_STAGED[:2] + [R_STAGED[2] + ' Living Water.'] + R_STAGED[3:]
        with self.assertRaisesRegex(ValueError, 'staging'):
            self.view(staged=glued)

    def test_nonheading_gap_between_anchors_is_refused(self):
        staged = R_STAGED[:3] + ['Now we turn to the next part.'] + R_STAGED[3:]
        with self.assertRaisesRegex(ValueError, 'contiguous'):
            self.view(staged=staged)

    def test_duplicate_or_missing_anchor_sentences_are_ambiguous_and_refused(self):
        for staged in (R_STAGED + [PRAYER], [QUESTIONS] + R_STAGED,
                       [R_STAGED[0], OPENING, 'Grace awakens the request it intends to answer.'] + R_STAGED[3:],
                       R_STAGED[:3] + ['In ordinary Greek, living water can mean fresh water.', LATER]):
            with self.subTest(staged=staged), self.assertRaisesRegex(ValueError, 'anchor'):
                self.view(staged=staged)

    def test_short_anchor_or_heading_neighbor_or_edge_is_insufficient(self):
        short = REPEATED.replace('Grace awakens the request it intends to answer. ' + PRAYER, 'Pray now.')
        staged = [R_STAGED[0], OPENING, 'Pray now.'] + R_STAGED[3:]
        with self.assertRaisesRegex(ValueError, 'anchor'):
            self.view(staged=staged, source=short)
        stacked = REPEATED.replace('## Living Water', '## Living Water\n\n## Deep Well')
        with self.assertRaisesRegex(ValueError, 'anchor'):
            self.view(source=stacked, entries=[r_entry(source=stacked)])
        last = REPEATED + '\n## Living Water\n'
        with self.assertRaisesRegex(ValueError, 'anchor'):
            self.view(source=last, entries=[r_entry(index=6, source=last)])

    def test_scripture_spoken_form_neighbor_matches_only_unambiguously(self):
        cited = REPEATED.replace(PRAYER, PRAYER[:-1] + ' (John 4:10).')
        spoken_prayer = PRAYER[:-1] + ' (John 4 verse 10).'
        staged = [R_STAGED[0], OPENING, 'Grace awakens the request it intends to answer. ' + spoken_prayer] + R_STAGED[3:]
        _units, _applied, [ev] = self.view(staged=staged, source=cited, entries=[r_entry(source=cited)], evidence=True)
        self.assertEqual(ev['previous_anchor']['variant'], 'spoken_scripture_reference')
        both = staged[:1] + [PRAYER[:-1] + ' (John 4:10).'] + staged[1:]
        with self.assertRaisesRegex(ValueError, 'anchor'):
            self.view(staged=both, source=cited, entries=[r_entry(source=cited)])

    def test_anchors_out_of_order_are_refused(self):
        swapped = [R_STAGED[0], OPENING, R_STAGED[3], R_STAGED[2], LATER]
        with self.assertRaisesRegex(ValueError, 'order'):
            self.view(staged=swapped)

    def test_global_sequence_mapping_must_place_anchors_at_their_unique_spans(self):
        # Anchors are unique and contiguous, but the rest of the source is not staged in source
        # order around them, so the ordered whole-view mapping does not support the position.
        moved = [LATER, R_STAGED[2], R_STAGED[3], R_STAGED[0], OPENING]
        with self.assertRaisesRegex(ValueError, 'order'):
            self.view(staged=moved)

    def test_drift_prose_and_default_paths_are_unchanged(self):
        with self.assertRaisesRegex(ValueError, 'drift'):
            self.view(source=REPEATED.replace('fresh water', 'flowing water'), entries=[r_entry()])
        with self.assertRaisesRegex(ValueError, 'heading'):
            self.view(entries=[r_entry(index=4, text=vt.extract_written_units(REPEATED)[4]['text'])])
        data, status = manifest(None, staged=R_STAGED)
        self.assertEqual(self.wu.build_view(REPEATED, data, status, 8), (vt.extract_written_units(REPEATED), []))

    def test_cli_reports_anchor_evidence(self):
        import tempfile, os
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            (root / 's.md').write_text(REPEATED)
            data, status = manifest([r_entry()], staged=R_STAGED)
            (root / 'm.json').write_text(json.dumps(data)); (root / 'g.json').write_text(json.dumps(status))
            out = subprocess.run([sys.executable, str(Path(self.wu.__file__)), '--source', str(root / 's.md'),
                                  '--manifest', str(root / 'm.json'), '--generation-status', str(root / 'g.json'),
                                  '--session', '8'], capture_output=True, text=True, check=True)
            info = json.loads(out.stdout)
            self.assertEqual(info['written_unit_exclusions'], [r_entry()])
            self.assertEqual(info['exclusion_evidence'][0]['method'], 'anchored_source_position')


if __name__ == '__main__':
    unittest.main()
