"""Pinned review call/cache behavior; real orchestration never auto-approves."""
import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import review_narration_text as r
class TextReviewTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.source=self.root/'source.md';self.script=self.root/'script.txt';self.source.write_text('Complete study.');self.script.write_text('Complete script.')
 def client(self,text=None,usage=None):
  c=NS(chat=NS(completions=NS(create=Mock(return_value=NS(choices=[NS(message=NS(content=text or json.dumps({'status':'clear','findings':[]})))],usage=usage or {'prompt_tokens':1,'completion_tokens':2})))))
  return c
 def test_call_is_luna_high_with_complete_inputs_and_no_gate_approval(self):
  c=self.client();p,d=r.run_review(self.source,self.script,self.root,c)
  k=c.chat.completions.create.call_args.kwargs
  self.assertEqual(k['model'],'gpt-6-luna');self.assertEqual(k['reasoning_effort'],'high')
  self.assertIn('Complete study.',k['messages'][0]['content']);self.assertIn('Complete script.',k['messages'][0]['content']);self.assertFalse(d['approval'])
 def test_exact_cache_avoids_duplicate_call_but_source_drift_invalidates(self):
  c=self.client();r.run_review(self.source,self.script,self.root,c);r.run_review(self.source,self.script,self.root,c)
  self.assertEqual(c.chat.completions.create.call_count,1);self.source.write_text('New study.')
  r.run_review(self.source,self.script,self.root,c);self.assertEqual(c.chat.completions.create.call_count,2)
 def test_tampered_review_cache_is_rejected(self):
  c=self.client();p,d=r.run_review(self.source,self.script,self.root,c);d['review']['findings']=['tamper'];p.write_text(json.dumps(d))
  with self.assertRaisesRegex(ValueError,'integrity'):r.run_review(self.source,self.script,self.root,c)
  self.assertEqual(c.chat.completions.create.call_count,1)
 def test_namespace_usage_is_serialized_without_losing_result(self):
  c=self.client(usage=NS(prompt_tokens=3,completion_tokens=4));p,d=r.run_review(self.source,self.script,self.root,c)
  self.assertEqual(json.loads(p.read_text())['usage']['prompt_tokens'],3)
 def test_invalid_saved_raw_does_not_repeat_model_call(self):
  c=self.client(text='not json')
  for _ in range(2):
   with self.assertRaises(ValueError):r.run_review(self.source,self.script,self.root,c)
  self.assertEqual(c.chat.completions.create.call_count,1)
 def test_input_changed_during_review_has_no_approved_output(self):
  c=self.client();res=c.chat.completions.create.return_value
  def change(**kwargs):self.source.write_text('changed mid-call');return res
  c.chat.completions.create.side_effect=change
  with self.assertRaisesRegex(ValueError,'changed'):r.run_review(self.source,self.script,self.root,c)
 def test_compact_packet_keeps_findings_and_flags_nonverbatim_quotes(self):
  findings=[{'source_quote':'Complete study.','script_quote':'Complete script.','severity':'minor'}, {'source_quote':'Invented quote','script_quote':'','severity':'major'}]
  c=self.client(text=json.dumps({'status':'review_needed','findings':findings}));activity={}
  p,d=r.run_review(self.source,self.script,self.root,c,activity=activity)
  packet=r.summarize_review(p,d,activity)
  self.assertEqual(packet['findings_count'],2);self.assertEqual(len(packet['findings']),2)
  self.assertTrue(packet['findings'][0]['source_quote_verbatim']);self.assertTrue(packet['findings'][0]['script_quote_verbatim'])
  self.assertFalse(packet['findings'][1]['source_quote_verbatim']);self.assertIsNone(packet['findings'][1]['script_quote_verbatim'])
  self.assertFalse(packet['approval']);self.assertNotIn('Complete study.',json.dumps({k:v for k,v in packet.items() if k!='findings'}))
 def test_report_cache_records_zero_new_usage_without_changing_original_receipt(self):
  c=self.client();activity={};p,d=r.run_review(self.source,self.script,self.root,c,activity=activity)
  before=p.read_bytes();self.assertEqual(activity['result_origin'],'model_call')
  second={};p,d=r.run_review(self.source,self.script,self.root,c,activity=second)
  packet=r.summarize_review(p,d,second)
  self.assertEqual(packet['result_origin'],'report_cache');self.assertEqual(packet['new_model_calls'],0)
  self.assertEqual(packet['invocation_usage']['prompt_tokens'],0);self.assertEqual(packet['review_call_usage']['prompt_tokens'],1)
  self.assertEqual(p.read_bytes(),before);self.assertEqual(c.chat.completions.create.call_count,1)
 def test_saved_raw_cache_reparses_without_spending_or_hiding_provenance(self):
  c=self.client();p,d=r.run_review(self.source,self.script,self.root,c);p.unlink();activity={}
  p,d=r.run_review(self.source,self.script,self.root,c,activity=activity)
  packet=r.summarize_review(p,d,activity)
  self.assertEqual(packet['result_origin'],'raw_cache');self.assertEqual(packet['new_model_calls'],0)
  self.assertEqual(c.chat.completions.create.call_count,1)
 def test_usage_separates_cached_input_and_preserves_unknown_counts(self):
  got=r.usage_counts(NS(prompt_tokens=100,completion_tokens=10,prompt_tokens_details=NS(cached_tokens=80)))
  self.assertEqual(got['cached_prompt_tokens'],80);self.assertEqual(got['uncached_prompt_tokens'],20)
  self.assertIsNone(r.usage_counts({})['prompt_tokens']);self.assertIsNone(r.usage_counts({'prompt_tokens':100})['uncached_prompt_tokens'])
 def test_nonobject_or_malformed_finding_schema_stays_cached_and_fails_closed(self):
  for text in ('[]','{"status":"clear","findings":["bad"]}'):
   with self.subTest(text=text),tempfile.TemporaryDirectory() as folder:
    c=self.client(text=text)
    for _ in range(2):
     with self.assertRaises(ValueError):r.run_review(self.source,self.script,folder,c)
    self.assertEqual(c.chat.completions.create.call_count,1)
 def test_compact_packet_refuses_source_drift(self):
  p,d=r.run_review(self.source,self.script,self.root,self.client());self.source.write_text('Changed')
  with self.assertRaisesRegex(ValueError,'changed'):r.summarize_review(p,d,{'result_origin':'report_cache'})
if __name__=='__main__':unittest.main()
