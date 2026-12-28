"""Offline routing/preservation tests; no TTS, publication, or semantic approval."""
import copy
import importlib.util
import json
import unittest
import subprocess
import sys
import tempfile
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ContractTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / 'scripts/audio_skill_contract.py'
        self.assertTrue(path.is_file(), 'offline routing validator must exist')
        spec = importlib.util.spec_from_file_location('contract', path)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.contract = json.loads((ROOT / 'references/routing-contract.json').read_text())
        self.fixtures = json.loads((ROOT / 'references/routing-fixtures.json').read_text())

    def test_representative_routes_exact_additive_load_sets(self):
        for fixture in self.fixtures:
            with self.subTest(prompt=fixture['prompt']):
                result = self.mod.route(fixture['manifest'], self.contract)
                self.assertEqual(set(result['groups']), set(fixture['expected_groups']))
                expected = set().union(*(set(self.contract['groups'][g]) for g in fixture['expected_groups']))
                self.assertEqual(set(result['required_references']), expected)
                self.assertFalse(result['production_approved'])
                self.assertTrue({'references/legacy-whole-body.md', 'references/shared-engine-contract.md'}.isdisjoint(expected))

    def test_direct_gemini_route_requires_existing_provider_reference(self):
        m = dict(self.fixtures[0]['manifest'], providers=['gemini-direct'])
        result = self.mod.route(m, self.contract)
        self.assertIn('references/gemini-direct-tts-and-batch.md', result['required_references'])
        self.assertFalse(result['production_approved'])
        with self.assertRaisesRegex(ValueError, 'Only the existing explicit OpenAI fallback'):
            self.mod.route(dict(m, flags=['provider_fallback'], authorizations={'fallback': True}), self.contract)
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            self.mod.route(dict(m, providers=['gemini-unknown']), self.contract)

    def test_actual_production_operations_require_quality_policy_without_blanket_loading(self):
        for op in ('generate_missing', 'regenerate', 'selective_repair', 'remix', 'audition'):
            with self.subTest(operation=op):
                m = dict(self.fixtures[0]['manifest'], operation=op,
                         authorizations={'regenerate': True, 'repair': True, 'remix': True})
                self.assertIn('references/production-quality-efficiency-and-models.md',
                              self.mod.route(m, self.contract)['required_references'])
        for op in ('vtt_only', 'audit', 'storage', 'delivery', 'research', 'cast_plan', 'publication'):
            m = dict(self.fixtures[0]['manifest'], operation=op, authorizations={'publish': True})
            self.assertNotIn('production_quality', self.mod.route(m, self.contract)['groups'])

    def test_prospective_lxx_pronunciation_reached_without_repair_route(self):
        convention = ("For George's future authorized LXX narration, pronounce written **Abraam** as ordinary three-syllable English **Abraham**. "
                      "This is his explicitly approved narration convention, not a reconstruction of ancient Greek phonology. "
                      "Preserve canonical Markdown and written subtitles as **Abraam**; if synthesis needs **Abraham**, retain an occurrence-position-bound written-to-synthesis mapping and verify the actual sound. "
                      "Never apply this convention to pre-renaming **Abram**, and do not resynthesize already accepted recordings just to apply it. "
                      "English Abraham at a new Abraam occurrence is not itself a pronunciation blocker; other omitted, repeated or substituted words still require their own verification.")
        for op in ('generate_missing', 'regenerate', 'audition'):
            with self.subTest(operation=op):
                manifest = dict(self.fixtures[0]['manifest'], operation=op,
                                source_shape='guide_blockquotes', providers=['xai-oauth'],
                                flags=[], authorizations={'regenerate': True})
                result = self.mod.route(manifest, self.contract)
                self.assertNotIn('repair', result['groups'])
                self.assertIn(convention, '\n'.join((ROOT / p).read_text() for p in result['required_references']))
                self.assertFalse(result['production_approved'])

    def test_every_mode_has_baseline(self):
        base = self.fixtures[0]['manifest']
        for mode in self.contract['operations']:
            manifest = copy.deepcopy(base)
            manifest['operation'] = mode
            manifest['authorizations'] = {'regenerate': True, 'repair': True, 'remix': True, 'publish': True, 'fallback': True, 'parallel': True}
            groups = self.mod.route(manifest, self.contract)['groups']
            self.assertIn('baseline', groups)
            self.assertTrue(set(self.contract['operations'][mode]).issubset(groups))

    def test_unknown_missing_conflicting_inputs_fail_closed(self):
        base = self.fixtures[0]['manifest']
        cases = [dict(base, operation='guess'), dict(base, operation=['generate_missing','vtt_only']), dict(base, source_shape='unknown'), dict(base, flags=['new_heuristic']), dict(base, mix_policy=None), dict(base, producer_count=2), dict(base, operation='regenerate'), dict(base, surprise=True)]
        missing = dict(base); del missing['operation']; cases.append(missing)
        for manifest in cases:
            with self.subTest(manifest=manifest):
                with self.assertRaises(ValueError):
                    self.mod.route(manifest, self.contract)

    def test_bed_resume_and_stt_routes_are_independent(self):
        m = copy.deepcopy(self.fixtures[0]['manifest'])
        m.update(bed_path='/approved/bed.mp3', mix_policy='approved_bed', flags=['partial_or_lock','stt_ambiguity','multi_character','prophetic'])
        groups = self.mod.route(m, self.contract)['groups']
        self.assertTrue({'music','batch_resume','repair','casting','prophetic'}.issubset(groups))
        self.assertNotIn('publication', groups)
        self.assertNotIn('fallback', groups)
        self.assertEqual(m['operation'], 'generate_missing')

    def test_original_text_and_existing_support_files_conserved(self):
        report = self.mod.verify_coverage(ROOT)
        self.assertEqual(report['missing_lines'], [])
        self.assertEqual(report['duplicate_lines'], [])
        self.assertEqual(report['changed_original_support_files'], [])
        self.assertGreater(report['conserved_lines'], 0)

    def test_all_declared_reference_paths_exist_and_are_inside_skill(self):
        for refs in self.contract['groups'].values():
            for rel in refs:
                path = (ROOT / rel).resolve()
                self.assertTrue(path.is_relative_to(ROOT.resolve()))
                self.assertTrue(path.is_file(), rel)

    def test_standing_performance_review_is_required_without_annotation_flag(self):
        for shape in ['plain_single_voice','guide_blockquotes','guide_inline_scripture','guide_semantic_spans','overview','split_guide','prophetic_ledger']:
            manifest = dict(self.fixtures[0]['manifest'], source_shape=shape)
            result = self.mod.route(manifest, self.contract)
            self.assertIn('references/workflow-performance.md', result['required_references'])

    def test_standalone_lesson_url_has_known_route_without_book_index(self):
        manifest = dict(self.fixtures[0]['manifest'], source_shape='standalone_lesson', flags=['inline_scripture'])
        result = self.mod.route(manifest, self.contract)
        self.assertIn('semantic_routing', result['groups'])
        self.assertIn('references/final-text-to-tts-handoff.md', result['required_references'])
        self.assertFalse(result['production_approved'])

    def test_core_is_lean_and_every_original_reference_has_a_route(self):
        self.assertLessEqual((ROOT/'SKILL.md').stat().st_size, 15000)
        coverage = json.loads((ROOT/'references/conservation-map.json').read_text())
        routed = set().union(*(set(refs) for refs in self.contract['groups'].values()))
        originals = {p for p in coverage['original_support_hashes'] if p.startswith('references/')}
        self.assertEqual(originals - routed, set())
        for refs in self.contract['groups'].values():
            self.assertNotIn(coverage['original_path'], refs)

    def test_generic_edition_does_not_load_john_examples(self):
        m = dict(self.fixtures[0]['manifest'], flags=['edition_scoped'])
        result = self.mod.route(m, self.contract)
        self.assertNotIn('john_edition', result['groups'])
        self.assertFalse(any('/john-' in p for p in result['required_references']))

    def test_split_shape_does_not_select_psalm_cast_or_music(self):
        m = dict(self.fixtures[0]['manifest'], source_shape='split_guide')
        groups = self.mod.route(m, self.contract)['groups']
        self.assertTrue({'psalms_pipeline','music','casting'}.isdisjoint(groups))

    def test_coverage_detects_actual_changed_text_and_missing_reference(self):
        scratch = Path(tempfile.gettempdir())
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            root = Path(directory) / 'skill'
            shutil.copytree(ROOT, root)
            target = root / 'references/workflow-prophetic.md'
            original = target.read_text()
            target.write_text(original.replace('For a prophet-led book', 'For a silently rewritten book', 1))
            with self.assertRaisesRegex(ValueError, 'not conserved'):
                self.mod.verify_coverage(root)
            target.write_text(original)
            target.unlink()
            with self.assertRaises(OSError):
                self.mod.verify_coverage(root)

    def test_cli_unknown_mode_exits_nonzero_without_writing_inputs(self):
        scratch = Path(tempfile.gettempdir())
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            manifest_path = Path(directory) / 'input.json'
            manifest_path.write_text(json.dumps(dict(self.fixtures[0]['manifest'], operation='unsupported')))
            before = manifest_path.read_bytes()
            result = subprocess.run([sys.executable, str(ROOT/'scripts/audio_skill_contract.py'), '--manifest', str(manifest_path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertIn('BLOCKED:', result.stderr)
            self.assertEqual(manifest_path.read_bytes(), before)
            self.assertEqual(list(Path(directory).iterdir()), [manifest_path])

    def test_unknown_provider_and_unapproved_fallback_fail_closed(self):
        m = copy.deepcopy(self.fixtures[0]['manifest'])
        for patch in [{'providers':['unknown']}, {'flags':['provider_fallback']}, {'operation':'vtt_only','flags':['provider_fallback']}, {'providers':['openrouter'], 'flags':['provider_fallback'], 'authorizations':{'fallback':True}}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.mod.route(dict(m, **patch), self.contract)


class AudioOnlyProfileTests(unittest.TestCase):
    """Optional review_scope: audio_only loads a lean tested set; absent/content_plus_audio = legacy."""
    setUp=ContractTests.setUp
    def m(self,**kw):
        base=dict(self.fixtures[0]['manifest'],operation='vtt_only',providers=[],flags=[],authorizations={})
        base.update(kw);return base
    def test_absent_and_content_plus_audio_scope_are_identical_to_legacy(self):
        for fixture in self.fixtures:
            with self.subTest(prompt=fixture['prompt']):
                legacy=self.mod.route(fixture['manifest'],self.contract)
                combined=self.mod.route(dict(fixture['manifest'],review_scope='content_plus_audio'),self.contract)
                self.assertEqual(legacy,combined)
    def test_audio_only_vtt_loads_only_the_lean_self_contained_set(self):
        r=self.mod.route(self.m(review_scope='audio_only'),self.contract)
        self.assertEqual(r['groups'],['audio_only'])
        self.assertEqual(r['required_references'],sorted(self.contract['groups']['audio_only']))
        self.assertIn('references/audio-only-review.md',r['required_references'])
        self.assertIn('references/baseline-operation-gates.md',r['required_references'])  # B1-B8 stay authoritative
        legacy=self.mod.route(self.m(),self.contract)['required_references']
        size=lambda refs:sum((ROOT/x).stat().st_size for x in refs)
        self.assertLess(size(r['required_references']),size(legacy)/2)
        self.assertFalse(r['production_approved'])
    def test_audio_only_never_loads_casting_or_audition_for_existing_multivoice(self):
        r=self.mod.route(self.m(review_scope='audio_only',flags=['multi_character','semantic_spans','performance_annotations','prophetic'],source_shape='guide_semantic_spans'),self.contract)
        self.assertTrue({'casting','semantic_routing','prophetic','research'}.isdisjoint(r['groups']))
        self.assertFalse(any('audition' in x for x in r['required_references']))
    def test_audio_only_repair_adds_repair_stage_and_actual_provider_only(self):
        r=self.mod.route(self.m(review_scope='audio_only',operation='selective_repair',providers=['openrouter'],flags=['john_edition'],authorizations={'repair':True}),self.contract)
        self.assertEqual(set(r['groups']),{'audio_only','audio_repair','openrouter','john_edition','production_quality'})
        self.assertNotIn('casting',r['groups'])
    def test_audio_only_keeps_generation_music_permission_and_parallel_gates(self):
        bad=[self.m(review_scope='audio_only',operation='selective_repair',providers=['xai-oauth']),            # no repair auth
             self.m(review_scope='audio_only',providers=['xai-oauth']),                                          # VTT-only cannot load TTS
             self.m(review_scope='audio_only',operation='generate_missing',providers=['xai-oauth']),             # generation is not audio-only
             self.m(review_scope='audio_only',operation='audition',authorizations={}),
             self.m(review_scope='audio_only',operation='cast_plan'),
             self.m(review_scope='audio_only',operation='remix',authorizations={'remix':True},mix_policy='approved_bed',bed_path='/b.mp3'),
             self.m(review_scope='audio_only',operation='publication',authorizations={'publish':True}),
             self.m(review_scope='audio_only',producer_count=2),
             self.m(review_scope='audio_only',flags=['provider_fallback'],providers=['openai-api'],authorizations={'fallback':True}),
             self.m(review_scope='audio_only',mix_policy=None),
             self.m(review_scope='audio_only',mix_policy='dry',bed_path='/b.mp3'),
             self.m(review_scope='audio'),self.m(review_scope=None),self.m(review_scope=True)]
        for manifest in bad:
            with self.subTest(manifest={k:manifest[k] for k in ('operation','providers','flags','review_scope','producer_count')}):
                with self.assertRaises(ValueError):self.mod.route(manifest,self.contract)
    def test_audio_only_bed_still_loads_music_and_stage_flags_still_add(self):
        r=self.mod.route(self.m(review_scope='audio_only',mix_policy='approved_bed',bed_path='/approved/bed.mp3',flags=['resume','delivery_requested','cloud_backed']),self.contract)
        self.assertTrue({'audio_only','music','batch_resume','delivery','cloud_snapshot'}<=set(r['groups']))
    def test_lean_reference_states_precedence_and_mandatory_gates(self):
        text=(ROOT/'references/audio-only-review.md').read_text()
        for phrase in ('precedence','not_assessed','coverage_preflight','content_plus_audio','one primary full','35','MEDIA:','review_clips.py','frozen'):
            self.assertIn(phrase,text)
        self.assertLessEqual(len(text.encode()),12000)


if __name__ == '__main__':
    unittest.main()
