"""Offline exact-revision and historical tamper controls."""
import copy,hashlib,json,os,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import audio_skill_contract as contract
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def current_files(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc' and p.relative_to(root).as_posix()!='references/conservation-revisions.json'}
class RevisionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve()/'skill';shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        self.path=self.root/'references/conservation-revisions.json';self.overlay=json.loads(self.path.read_text())
        # Retain the exact v1 contract/negative controls as a historical fixture.
        if self.overlay['revision'] == contract.SUCCESSOR_REVISION:
            self.overlay=json.loads((self.root/'references/conservation-revisions.previous.json').read_text())
        self.overlay['status']='finalized';self.overlay['current_files']=current_files(self.root);self.save()
    def save(self):self.path.write_text(json.dumps(self.overlay))
    def verify(self):return contract.verify_coverage(self.root)
    def test_explicit_modern_revision_preserves_complete_original_evidence(self):
        r=self.verify();self.assertEqual(r['archived_support_files'],42);self.assertEqual(r['missing_lines'],[])
        self.assertEqual(r['changed_original_support_files'],[]);self.assertEqual(r['revision'],'audio-20261104-v1')
    def test_wrong_revision_or_hash_or_provenance_rejected(self):
        good=copy.deepcopy(self.overlay)
        for k,v in [('schema_version',999),('revision','unknown'),('conservation_map_sha256','0'*64),('status','pending')]:
            with self.subTest(field=k):
                self.overlay=dict(good,**{k:v});self.save()
                with self.assertRaisesRegex(ValueError,'revision|map'):self.verify()
        self.overlay=copy.deepcopy(good);self.overlay['baseline_inventory']['SKILL.md']='0'*64;self.save()
        with self.assertRaisesRegex(ValueError,'baseline provenance'):self.verify()
    def test_unapproved_block_revision_rejected_even_with_updated_file_hash(self):
        b=json.loads((self.root/'references/conservation-map.json').read_text())['blocks'][1];p=self.root/b['home']
        p.write_text(p.read_text().replace(b['begin'],b['begin']+'Unapproved text.\n'))
        self.overlay['current_files']=current_files(self.root);self.save()
        with self.assertRaisesRegex(ValueError,'not conserved'):self.verify()
    def test_wrong_block_hash_rejected(self):
        k=next(iter(self.overlay['block_revisions']));self.overlay['block_revisions'][k]['current_sha256']='0'*64;self.save()
        with self.assertRaisesRegex(ValueError,'block revision'):self.verify()
    def test_changed_current_text_outside_conserved_blocks_rejected(self):
        p=self.root/'references/audio-only-review.md';p.write_text(p.read_text()+'\nUnapproved policy.\n')
        with self.assertRaisesRegex(ValueError,'current file drift'):self.verify()
    def test_missing_required_reference_rejected_even_if_inventory_refreshed(self):
        (self.root/'references/audio-only-review.md').unlink();self.overlay['current_files']=current_files(self.root);self.save()
        with self.assertRaisesRegex((ValueError,OSError),'reference|No such file'):self.verify()
    def test_unknown_current_file_rejected(self):
        (self.root/'references/unapproved.md').write_text('Unapproved')
        with self.assertRaisesRegex(ValueError,'current file drift'):self.verify()
    def test_current_runtime_caches_are_not_instructional_evidence(self):
        self.verify();p=self.root/'scripts/__pycache__/make_narration_vtt.cpython-311.pyc';p.parent.mkdir(exist_ok=True)
        p.write_bytes(b'new runtime cache');self.verify();p.unlink();self.verify()
    def test_historical_support_and_pyc_tamper_rejected(self):
        archive=Path(json.loads((self.root/'references/conservation-map.json').read_text())['original_path']).parent
        local=self.root.parent/'archive';shutil.copytree(archive,local)
        for rel in ('references/narration-webvtt.md','scripts/__pycache__/make_narration_vtt.cpython-311.pyc','SKILL.md'):
            with self.subTest(rel=rel):
                p=local/rel;before=p.read_bytes();p.write_bytes(before+b'tamper')
                with patch.object(contract,'_archive_root',return_value=local):
                    with self.assertRaisesRegex(ValueError,'archive'):self.verify()
                p.write_bytes(before)
    def test_historical_map_tamper_cannot_be_blessed_by_overlay(self):
        p=self.root/'references/conservation-map.json';p.write_text(p.read_text()+' ')
        self.overlay['conservation_map_sha256']=sha(p.read_bytes());self.overlay['current_files']=current_files(self.root);self.save()
        with self.assertRaisesRegex(ValueError,'Original conservation map changed'):self.verify()
    def test_current_reviewed_metadata_is_accepted(self):
        self.assertIn('version: 1.0.53\n', (self.root/'SKILL.md').read_text())
        self.verify()
    def test_current_metadata_change_rejected_even_with_updated_file_hash(self):
        self.verify()  # Establish admission before introducing the one targeted drift.
        p=self.root/'SKILL.md';before=p.read_text()
        self.assertIn('version: 1.0.53\n', before)
        changed=before.replace('version: 1.0.53\n','version: 1.0.52\n',1)
        self.assertNotEqual(before,changed);p.write_text(changed)
        self.overlay['current_files']=current_files(self.root);self.save()
        with self.assertRaisesRegex(ValueError,'metadata revision changed'):self.verify()
    def test_wrong_support_revision_rejected(self):
        k=next(iter(self.overlay['support_revisions']));self.overlay['support_revisions'][k]['baseline_sha256']='0'*64;self.save()
        with self.assertRaisesRegex(ValueError,'support revision'):self.verify()
if __name__=='__main__':unittest.main()
