"""Successor exact-delta and pending-adjudication controls; offline fixtures only."""
import copy,hashlib,json,os,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import audio_skill_contract as contract
ROOT=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
class SuccessorTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(t.cleanup)
  self.root=Path(t.name).resolve()/'skill';shutil.copytree(ROOT,self.root)
  self.path=self.root/'references/conservation-revisions.json';self.overlay=json.loads(self.path.read_text())
  # Reconstruct the proposed stage only inside this disposable fixture. This
  # keeps the pending/accepted controls applicable after real parent acceptance.
  for row in self.overlay['deltas'].values():
   if row['requires_parent']:row['decision']='parent_review_pending'
  self.save()
 def save(self):self.path.write_text(json.dumps(self.overlay))
 def inspect(self):return contract.verify_coverage(self.root,require_qualified=False)
 def test_prepared_successor_structurally_valid_but_not_promotable(self):
  r=self.inspect();self.assertEqual(r['revision'],contract.SUCCESSOR_REVISION)
  self.assertEqual(r['conserved_lines'],406);self.assertEqual(r['archived_support_files'],42)
  self.assertEqual(len(r['parent_qualification_pending']),6);self.assertFalse(r['promotion_approved'])
  with self.assertRaisesRegex(ValueError,'pending parent qualification'):contract.verify_coverage(self.root)
 def test_explicit_fixture_parent_decision_can_close_only_exact_proposed_delta(self):
  self.inspect()
  for row in self.overlay['deltas'].values():
   if row['decision']=='parent_review_pending':row['decision']='parent_accepted'
  self.save();r=contract.verify_coverage(self.root)
  self.assertEqual(r['parent_qualification_pending'],[]);self.assertFalse(r['promotion_approved'])
 def test_rehashing_current_drift_cannot_bless_unlisted_policy(self):
  self.inspect();rel='references/audio-only-review.md';p=self.root/rel;p.write_bytes(p.read_bytes()+b'\nUnapproved policy.\n')
  self.overlay['current_files'][rel]=sha(p.read_bytes());self.save()
  with self.assertRaisesRegex(ValueError,'inventory differs'):self.inspect()
 def test_rehashing_allowed_target_and_delta_still_rejected(self):
  self.inspect();rel='references/workflow-performance.md';p=self.root/rel;p.write_bytes(p.read_bytes()+b'\nUnapproved policy.\n')
  self.overlay['current_files'][rel]=sha(p.read_bytes());self.overlay['deltas'][rel]['to_sha256']=sha(p.read_bytes());self.save()
  with self.assertRaisesRegex(ValueError,'exact delta authorization'):self.inspect()
 def test_predecessor_overlay_archive_tamper_rejected(self):
  self.inspect();p=self.root/'references/conservation-revisions.previous.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'predecessor archive'):self.inspect()
 def test_pending_parent_delta_cannot_be_reclassified_as_qualified_candidate(self):
  self.inspect();self.overlay['deltas']['SKILL.md']['decision']='qualified_candidate';self.save()
  with self.assertRaisesRegex(ValueError,'qualification'):self.inspect()
 def test_previous_move_map_tamper_rejected(self):
  contract._verify_moves(self.root);p=self.root/'references/core-policy-moves.previous.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'historical archive'):contract._verify_moves(self.root)
 def test_all_active_destinations_and_unchanged_source_identities(self):
  contract._verify_moves(self.root)
  old=json.loads((self.root/'references/core-policy-moves.previous.json').read_text());new=json.loads((self.root/'references/core-policy-moves.json').read_text())
  self.assertEqual([r['source'] for r in old['records']],[r['source'] for r in new['records']])
  self.assertEqual(sum(len(r['destinations']) for r in new['records']),534)
 def test_map_source_mutation_rejected_with_rehashed_current_destination(self):
  contract._verify_moves(self.root);p=self.root/'references/core-policy-moves.json';m=json.loads(p.read_text());m['records'][0]['source']['file_sha256']='0'*64;p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'historical source changed'):contract._verify_moves(self.root)
 def test_map_extent_mutation_rejected(self):
  contract._verify_moves(self.root);p=self.root/'references/core-policy-moves.json';m=json.loads(p.read_text());m['records'][0]['destinations'][0]['extent']['end_utf8_byte_exclusive']-=1;p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'active destination changed'):contract._verify_moves(self.root)
 def test_concurrent_addition_sources_and_destination_extents_are_authenticated(self):
  contract._verify_moves(self.root);p=self.root/'references/core-policy-moves.json';raw=p.read_bytes();m=json.loads(raw)
  m['concurrent_additions'][0]['source_file_sha256']='0'*64;p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'Concurrent-addition historical source changed'):contract._verify_moves(self.root)
  p.write_bytes(raw);m=json.loads(raw);m['concurrent_additions'][0]['destination_extent'][1]-=1;p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'Concurrent-addition active destination changed'):contract._verify_moves(self.root)
  p.write_bytes(raw);target=json.loads(raw)['concurrent_additions'][0]['source_snapshot'];real=Path.read_bytes
  with patch.object(Path,'read_bytes',lambda q: real(q)+b'!' if str(q)==target else real(q)):
   with self.assertRaisesRegex(ValueError,'Concurrent-addition source archive changed'):contract._verify_moves(self.root)
 def test_missing_reference_not_blessed_by_inventory_refresh(self):
  self.inspect();rel='references/audio-only-review.md';(self.root/rel).unlink();self.overlay['current_files'].pop(rel);self.save()
  with self.assertRaisesRegex(ValueError,'inventory differs'):self.inspect()
 def test_current_metadata_not_blessed_by_rehash(self):
  self.inspect();rel='SKILL.md';p=self.root/rel;p.write_text(p.read_text().replace('version: 1.0.53','version: 1.0.52'))
  self.overlay['current_files'][rel]=sha(p.read_bytes());self.save()
  with self.assertRaisesRegex(ValueError,'inventory differs'):self.inspect()
 def test_historical_baseline_cannot_be_replaced_by_successor(self):
  self.inspect();self.overlay['baseline_inventory']['SKILL.md']='0'*64;self.save()
  with self.assertRaisesRegex(ValueError,'historical provenance'):self.inspect()
 def test_new_revision_identity_schema_status_and_decision_are_validated(self):
  self.inspect();good=copy.deepcopy(self.overlay)
  for key,value in [('schema_version',1),('revision','invented-v3'),('status','pending')]:
   self.overlay=dict(good,**{key:value});self.save()
   with self.assertRaisesRegex(ValueError,'revision'):self.inspect()
  self.overlay=copy.deepcopy(good);next(iter(self.overlay['deltas'].values()))['decision']='automatically_accepted';self.save()
  with self.assertRaisesRegex(ValueError,'qualification'):self.inspect()
if __name__=='__main__':unittest.main(verbosity=2)
