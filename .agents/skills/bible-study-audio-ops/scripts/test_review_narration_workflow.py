"""Offline risk-based coordinator tests; audio/ASR boundaries are isolated."""
import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import review_narration_workflow as w

class ReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name).resolve()
        self.book=self.root/'book';self.audio=self.book/'audio';self.audio.mkdir(parents=True)
        self.index=self.put(self.book/'index.md','| Session | Scripture | Title |\n|---:|---|---|\n| 2 | John 1:19-34 | Two |\n| 1 | John 1:1-18 | One |\n| 3 | John 1:35-51 | Three |\n')
        self.sources={};self.scripts={}
        for i,p in enumerate(('John 1:1-18','John 1:19-34','John 1:35-51'),1):
            self.sources[i]=self.put(self.book/f's{i}.md',f'---\ntitle: "{p} - Guide"\ntype: chapter-study\npassages: ["{p}"]\npublish: true\nstatus: publication-ready\naudio:\n  duration: "00:03"\n  transcript: ""\n  spotify: ""\n---\n# Heading\n\nA complete sentence.\n')
            if i==3:continue
            self.scripts[i]=self.put(self.root/f'legacy-{i}.txt','Heading\n\nA complete sentence.\n')
            self.put(self.audio/f's{i}.mp3',f'unchanged audio {i}')
            self.put(self.audio/f's{i} - narration-only.mp3',f'unchanged audio {i}')
            self.put(self.audio/f's{i}.tts-metadata.json',json.dumps({'session':i,'no_music':True,'sha256':w.sha(self.audio/f's{i}.mp3'),'narration_only_sha256':w.sha(self.audio/f's{i} - narration-only.mp3'),'script_hash':w.sha(self.scripts[i]),'staged_transcript':str(self.scripts[i]),'duration_seconds':3,'preserve':'original'}))
        self.run=self.root/'run'
    def put(self,path,text):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);return path
    def init(self,repair=False):return w.create_run(self.index,1,self.run,repair)
    def evidence(self):return [{'path':str(self.scripts[1]),'sha256':w.sha(self.scripts[1])}]
    def text(self):
        r={'kind':'text_review','passed':True,'unresolved_findings':[],'source_sha256':w.sha(self.sources[1]),'script_sha256':w.sha(self.scripts[1]),'complete_source_review':True,'complete_script_review':True,'evidence':self.evidence()}
        p=self.put(self.root/'text.json',json.dumps(r));w.record_receipt(self.run,1,'text_reviewed',p);return p
    def audio_receipt(self,bundle=None):
        candidate=self.audio/'s1.mp3' if not bundle else Path(bundle['audio'])
        r={'kind':'audio_review','passed':True,'unresolved_findings':[],'original_audio_sha256':w.sha(self.audio/'s1.mp3'),'candidate_path':str(candidate),'candidate_sha256':w.sha(candidate),'gates':dict.fromkeys(w.GATES,True),'evidence':self.evidence()}
        if bundle:r['repair_bundle']=bundle;r['repair_evidence']=self.evidence()
        p=self.put(self.root/'audio.json',json.dumps(r));w.record_receipt(self.run,1,'audio_verified',p);return p
    def prepared(self,repair=False):
        self.init(repair);self.text();self.audio_receipt(self.bundle() if repair else None)
        manifest=self.put(self.root/'production.json','{"segments":[]}');status=self.put(self.root/'generation.json','{"status":"ready"}')
        def build(source,audio,manifest,status,session,output,report,expect_sha,model,cache_dir=None):
            output.parent.mkdir(parents=True,exist_ok=True)
            from make_narration_vtt import render_vtt
            cues=[{'index':1,'text':'Heading','start':0.0,'end':1.0},{'index':2,'text':'A complete sentence.','start':1.0,'end':3.0}]
            output.write_text(render_vtt(cues,w.sha(audio),w.sha(source),3))
            return {'status':'verified','duration_seconds':3,'cue_count':2,'flagged_paragraphs':[],'spot_checks':[{'passed':True}]*3}
        with patch.object(w,'_build_vtt',side_effect=build):w.build_session(self.run,1,manifest,status,cache_dir=self.root/'cache')
    def bundle(self):
        a=self.put(self.root/'candidate.mp3','repaired audio')
        s=self.sources[1].read_text().replace('  transcript: ""','  transcript: "audio/s1.transcript.txt"\n  cache_version: "correction-20261001"')
        src=self.put(self.root/'candidate-source.md',s)
        md=json.loads((self.audio/'s1.tts-metadata.json').read_text());md.update(sha256=w.sha(a),narration_only_sha256=w.sha(a),source_sha256=w.sha(src),staged_transcript=str(self.audio/'s1.transcript.txt'),cache_version='correction-20261001')
        meta=self.put(self.root/'candidate-meta.json',json.dumps(md))
        return {'audio':str(a),'narration_only':str(a),'source':str(src),'metadata':str(meta),'script':str(self.scripts[1])}
    def test_numeric_order_real_sidecar_names_and_next_count(self):
        self.put(self.audio/'s1.vtt','present')
        d=w.discover(self.index,1)
        self.assertEqual([x['session'] for x in d['selected']],[2]);self.assertEqual(d['shortfall'],0)
        self.assertTrue(d['selected'][0]['metadata'].endswith('.tts-metadata.json'))
    def test_missing_audio_and_shortfall_are_reported_separately(self):
        (self.audio/'s1.mp3').unlink();d=w.discover(self.index,3)
        self.assertEqual([x['session'] for x in d['selected']],[2]);self.assertEqual(d['shortfall'],2)
        self.assertEqual([x['session'] for x in d['missing_audio']],[1,3])
    def test_ambiguous_source_and_mismatched_metadata_fail_closed(self):
        self.put(self.book/'duplicate.md',self.sources[1].read_text())
        with self.assertRaises(w.WorkflowError):w.discover(self.index,1)
        (self.book/'duplicate.md').unlink();self.put(self.audio/'s1.tts-metadata.json','{"session":8}')
        with self.assertRaises(w.WorkflowError):w.discover(self.index,1)
    def test_immutable_manifest_and_separate_mutable_state(self):
        self.init();before=(self.run/'manifest.json').read_bytes();self.text()
        self.assertEqual((self.run/'manifest.json').read_bytes(),before)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'text_reviewed')
    def test_book_owner_rejects_distinct_run_until_completion(self):
        self.init()
        with self.assertRaisesRegex(w.WorkflowError,'owner'):w.create_run(self.index,1,self.root/'other')
        with w.book_lease(self.index):
            with self.assertRaises(w.WorkflowError):
                with w.book_lease(self.index):pass
    def test_script_receipt_and_external_evidence_tampering_block_resume(self):
        self.init();self.text();self.scripts[1].write_text('changed')
        with self.assertRaises(w.WorkflowError):w.open_run(self.run)
    def test_audio_cannot_advance_before_text_or_with_missing_gates(self):
        self.init()
        with self.assertRaises(w.WorkflowError):self.audio_receipt()
        self.text();r=json.loads((self.root/'audio.json').read_text());r['gates'].pop('joins')
        p=self.put(self.root/'audio.json',json.dumps(r))
        with self.assertRaises(w.WorkflowError):w.record_receipt(self.run,1,'audio_verified',p)
    def test_repair_candidate_rejected_without_explicit_authorization(self):
        self.init();self.text()
        with self.assertRaises(w.WorkflowError):self.audio_receipt(self.bundle())
    def test_repair_refuses_stale_or_wrong_transcript_path_without_mutation(self):
        self.init(True); self.text(); b=self.bundle()
        meta=Path(b['metadata']); good=json.loads(meta.read_text())
        frozen=json.loads((self.run/'manifest.json').read_text())['selection']['selected'][0]
        self.assertEqual(frozen['transcript'],str((self.audio/'s1.transcript.txt').resolve()))
        before={str(p):w.sha(p) for p in self.book.rglob('*') if p.is_file()}
        for wrong in (str(self.scripts[1]),str(self.audio/'s1.txt')):
            with self.subTest(path=wrong):
                md=dict(good,staged_transcript=wrong);meta.write_text(json.dumps(md))
                with self.assertRaisesRegex(w.WorkflowError,'stable canonical script path'):
                    self.audio_receipt(b)
                self.assertEqual(w.status(self.run)['sessions'][0]['state'],'text_reviewed')
                self.assertEqual(before,{str(p):w.sha(p) for p in self.book.rglob('*') if p.is_file()})
        meta.write_text(json.dumps(good));self.audio_receipt(b)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'audio_verified')

    def test_default_lane_never_writes_audio_or_changes_metadata_fields(self):
        self.prepared();before=w.sha(self.audio/'s1.mp3');meta=json.loads((self.audio/'s1.tts-metadata.json').read_text())
        w.install_session(self.run,1)
        new=json.loads((self.audio/'s1.tts-metadata.json').read_text())
        self.assertEqual({k:v for k,v in new.items() if k not in w.VTT_FIELDS},meta)
        self.assertEqual(w.sha(self.audio/'s1.mp3'),before)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
    def test_builder_not_called_until_review_gates_pass(self):
        self.init()
        with patch.object(w,'_build_vtt') as builder:
            with self.assertRaises(w.WorkflowError):w.build_session(self.run,1,self.root/'none',self.root/'none2')
            builder.assert_not_called()
    def test_production_input_drift_blocks_install(self):
        self.prepared();(self.root/'production.json').write_text('changed')
        with self.assertRaises(w.WorkflowError):w.install_session(self.run,1)
        self.assertFalse((self.audio/'s1.vtt').exists())
    def test_unexpected_existing_vtt_is_never_overwritten(self):
        self.prepared();self.put(self.audio/'s1.vtt','external')
        with self.assertRaises(w.WorkflowError):w.install_session(self.run,1)
        self.assertEqual((self.audio/'s1.vtt').read_text(),'external')
    def test_repaired_pair_installs_master_script_source_metadata_and_vtt(self):
        self.prepared(True);w.install_session(self.run,1)
        self.assertEqual((self.audio/'s1.mp3').read_text(),'repaired audio')
        self.assertEqual(w.sha(self.audio/'s1.mp3'),w.sha(self.audio/'s1 - narration-only.mp3'))
        self.assertEqual(w.sha(self.audio/'s1.transcript.txt'),w.sha(self.scripts[1]))
        self.assertIn('cache_version: "correction-20261001"',self.sources[1].read_text())
        md=json.loads((self.audio/'s1.tts-metadata.json').read_text());self.assertEqual(md['transcript_vtt_sha256'],w.sha(self.audio/'s1.vtt'))
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
    def test_transaction_interruption_recovers_under_lease_with_staging_preserved(self):
        self.prepared(True);w.install_session(self.run,1,interrupt_after=2)
        with self.assertRaisesRegex(w.WorkflowError,'recover'):w.open_run(self.run)
        w.recover_transaction(self.run)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
        self.assertTrue((self.root/'candidate.mp3').exists())
        self.assertEqual(w.recover_transaction(self.run)['recovered'],0)
    def test_unchanged_audio_transaction_recovers_after_metadata_replacement(self):
        self.prepared();w.install_session(self.run,1,interrupt_after=1)
        w.recover_transaction(self.run)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
    def test_abandoned_owner_cannot_resume_writing(self):
        self.init();w.abandon(self.run)
        with self.assertRaisesRegex(w.WorkflowError,'owner'):self.text()
    def test_tampered_recovery_target_is_rejected(self):
        self.prepared();w.install_session(self.run,1,interrupt_after=0)
        p=self.run/'transactions'/'session-1.json';d=json.loads(p.read_text());d['entries'][0]['target']=str(self.root/'outside');p.write_text(json.dumps(d))
        with self.assertRaises(w.WorkflowError):w.recover_transaction(self.run)
        self.assertFalse((self.root/'outside').exists())
    def test_repair_refuses_spoken_script_change_or_source_body_change(self):
        self.init(True);self.text();b=self.bundle();Path(b['script']).write_text('Different spoken words')
        with self.assertRaises(w.WorkflowError):self.audio_receipt(b)

    def test_inventory_cli_is_bounded_compact_read_only_and_separates_missing_audio(self):
        import subprocess,sys
        self.put(self.audio/'s1.vtt','already present')
        before={str(p):w.sha(p) for p in self.root.rglob('*') if p.is_file()}
        result=subprocess.run([sys.executable,w.__file__,'inventory','--index',str(self.index),'--count','2'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr);d=json.loads(result.stdout)
        self.assertEqual([s['session'] for s in d['selected']],[2]);self.assertEqual(d['requested'],2);self.assertEqual(d['shortfall'],1)
        self.assertEqual(d['existing_vtt_count'],1);self.assertEqual(d['missing_audio_count'],1)
        self.assertNotIn('existing_vtt',d);self.assertEqual(d['missing_audio'][0]['session'],3)
        self.assertFalse(d['production_approved']);self.assertNotIn('controls',d)
        self.assertEqual(before,{str(p):w.sha(p) for p in self.root.rglob('*') if p.is_file()})
    def test_compact_init_keeps_complete_immutable_manifest_on_disk(self):
        import subprocess,sys
        result=subprocess.run([sys.executable,w.__file__,'init','--index',str(self.index),'--count','2','--run-dir',str(self.run),'--compact'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr);d=json.loads(result.stdout)
        manifest=json.loads((self.run/'manifest.json').read_text())
        self.assertEqual([s['session'] for s in d['selected']],[1,2]);self.assertNotIn('controls',d)
        self.assertTrue(manifest['controls']);self.assertEqual(d['manifest_sha256'],w.sha(self.run/'manifest.json'))
        self.assertTrue(all('inputs' in s for s in manifest['selection']['selected']))
        self.assertTrue(all('inputs' not in s for s in d['selected']))
        self.assertEqual(d['models'],manifest['models']);self.assertFalse(d['production_approved'])

class WrittenViewCoordinatorTests(unittest.TestCase):
    """build/install structural checks use the same shared written view as the adapter."""
    HEADED='# Heading\n\nA complete sentence.\n\n## Unspoken Part\n\nAnother sentence.\n'
    put=ReviewWorkflowTests.put;init=ReviewWorkflowTests.init;evidence=ReviewWorkflowTests.evidence
    text=ReviewWorkflowTests.text;audio_receipt=ReviewWorkflowTests.audio_receipt
    def setUp(self):
        ReviewWorkflowTests.setUp(self)
        import hashlib
        for i in (1,2):
            self.sources[i].write_text(self.sources[i].read_text().replace('# Heading\n\nA complete sentence.\n',self.HEADED))
        self.body_sha=hashlib.sha256(self.HEADED.encode()).hexdigest()
    def entry(self,**kw):
        return dict(dict(session=1,source_body_sha256=self.body_sha,source_unit_index=2,kind='heading',text='Unspoken Part',reason='absent from original staging'),**kw)
    def production(self,exclusions):
        segs=['Heading','A complete sentence.','Another sentence.']
        m={'sessions':[{'session':1}],'segments':[{'session':1,'order':i,'text':t} for i,t in enumerate(segs)]}
        if exclusions is not None:m['written_unit_exclusions']=exclusions
        g={'status':'ready','results':[{'session':1,'order':i,'audio':{'status':'cached','sha256':'0'*64}} for i in range(3)]}
        return self.put(self.root/'production.json',json.dumps(m)),self.put(self.root/'generation.json',json.dumps(g))
    def built(self,exclusions,cue_texts,report_extra=None):
        self.init();self.text();self.audio_receipt();manifest,status=self.production(exclusions)
        def build(source,audio,manifest,status,session,output,report,expect_sha,model,cache_dir=None):
            from make_narration_vtt import render_vtt
            output.parent.mkdir(parents=True,exist_ok=True)
            cues=[{'index':i,'text':t,'start':i-1.0,'end':float(i)} for i,t in enumerate(cue_texts,1)]
            output.write_text(render_vtt(cues,w.sha(audio),w.sha(source),len(cues)))
            return dict({'status':'verified','duration_seconds':len(cues),'cue_count':len(cues),'flagged_paragraphs':[],'spot_checks':[{'passed':True}]*3},**(report_extra or {}))
        with patch.object(w,'_build_vtt',side_effect=build):return w.build_session(self.run,1,manifest,status,cache_dir=self.root/'cache')
    SPOKEN=['Heading','A complete sentence.','Another sentence.']
    def test_build_and_install_accept_view_matching_applied_exclusions(self):
        report=self.built([self.entry()],self.SPOKEN,{'written_unit_exclusions':[self.entry()]})
        self.assertEqual(report['written_unit_exclusions'],[self.entry()])
        w.install_session(self.run,1);self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
    def test_build_rejects_report_that_did_not_apply_declared_exclusions(self):
        with self.assertRaisesRegex(w.WorkflowError,'exclusion'):self.built([self.entry()],self.SPOKEN)
    def test_default_without_field_still_requires_every_heading_cue(self):
        with self.assertRaises(ValueError):self.built(None,self.SPOKEN)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'audio_verified')
    def test_default_lane_with_heading_cued_passes_unchanged(self):
        self.built(None,['Heading','A complete sentence.','Unspoken Part','Another sentence.'])
        w.install_session(self.run,1);self.assertEqual(w.status(self.run)['sessions'][0]['state'],'installed')
    def test_install_rechecks_shared_view_against_frozen_production_manifest(self):
        self.built([self.entry()],self.SPOKEN,{'written_unit_exclusions':[self.entry()]})
        report=json.loads((self.run/'staging'/'session-1.report.json').read_text())
        report['written_unit_exclusions']=[];(self.run/'staging'/'session-1.report.json').write_text(json.dumps(report))
        st=json.loads((self.run/'state.json').read_text());st['sessions']['1']['build']['report']['sha256']=w.sha(self.run/'staging'/'session-1.report.json')
        (self.run/'state.json').write_text(json.dumps(st))
        with self.assertRaisesRegex(w.WorkflowError,'exclusion'):w.install_session(self.run,1)
        self.assertFalse((self.audio/'s1.vtt').exists())
    def test_prose_or_wrong_session_entry_blocks_build(self):
        for bad in ([self.entry(source_unit_index=1,text='A complete sentence.')],[self.entry(session=2)]):
            with self.subTest(bad=bad):
                if self.run.exists():
                    import shutil;shutil.rmtree(self.run);w._owner(self.index).unlink()
                with self.assertRaises(ValueError):self.built(bad,self.SPOKEN,{'written_unit_exclusions':bad})
                self.assertFalse((self.run/'staging'/'session-1.vtt').exists() and w.status(self.run)['sessions'][0]['state']=='vtt_verified')

class ReviewScopeTests(unittest.TestCase):
    """Explicit audio_only vs content_plus_audio scope; legacy runs keep the old schema."""
    put=ReviewWorkflowTests.put;evidence=ReviewWorkflowTests.evidence;audio_receipt=ReviewWorkflowTests.audio_receipt
    def setUp(self):ReviewWorkflowTests.setUp(self)
    def staging(self,texts=('Heading','A complete sentence.')):
        import hashlib
        m={'sessions':[{'session':1}],'segments':[{'session':1,'order':i,'role':'narrator','text':t} for i,t in enumerate(texts,1)]}
        g={'status':'ready','results':[{'session':1,'order':i,'text_hash':hashlib.sha256(t.encode()).hexdigest(),'audio':{'status':'cached','sha256':'0'*64}} for i,t in enumerate(texts,1)]}
        return self.put(self.root/'production.json',json.dumps(m)),self.put(self.root/'generation.json',json.dumps(g))
    def preflight(self,**over):
        manifest,status=self.staging();r=w.run_preflight(self.run,1,manifest,status)
        p=Path(r['receipt']['path'])
        if over:d=json.loads(p.read_text());d.update(over);p.write_text(json.dumps(d))
        return p,manifest,status
    def full_text(self):
        r={'kind':'text_review','passed':True,'unresolved_findings':[],'source_sha256':w.sha(self.sources[1]),'script_sha256':w.sha(self.scripts[1]),'complete_source_review':True,'complete_script_review':True,'evidence':self.evidence()}
        return self.put(self.root/'text.json',json.dumps(r))
    def test_legacy_init_keeps_old_manifest_schema_and_requires_full_text_review(self):
        w.create_run(self.index,1,self.run)
        self.assertNotIn('review_scope',json.loads((self.run/'manifest.json').read_text()))
        p,_,_=self.preflight()
        with self.assertRaisesRegex(w.WorkflowError,'passing text_review'):w.record_receipt(self.run,1,'text_reviewed',p)
        w.record_receipt(self.run,1,'text_reviewed',self.full_text())
    def test_unknown_scope_fails_closed_without_writing(self):
        for bad in ('audio',True,''):
            with self.subTest(bad=bad),self.assertRaises(w.WorkflowError):w.create_run(self.index,1,self.run,review_scope=bad)
        self.assertFalse(self.run.exists())
    def test_audio_only_text_gate_accepts_deterministic_coverage_receipt_without_claiming_review(self):
        w.create_run(self.index,1,self.run,review_scope='audio_only')
        p,_,_=self.preflight();d=json.loads(p.read_text())
        self.assertTrue(d['passed']);self.assertIs(d['complete_source_review'],False);self.assertEqual(d['model_calls'],0)
        w.record_receipt(self.run,1,'text_reviewed',p)
        st=json.loads((self.run/'state.json').read_text())['sessions']['1']
        self.assertEqual(st['text_gate'],'coverage_preflight')
        s=w.status(self.run);self.assertEqual(s['review_scope'],'audio_only');self.assertEqual(s['sessions'][0]['text_gate'],'coverage_preflight')
    def test_audio_only_rejects_failed_or_overclaiming_or_model_coverage_receipts(self):
        w.create_run(self.index,1,self.run,review_scope='audio_only')
        for over in ({'passed':False},{'unresolved_findings':['D1']},{'complete_source_review':True},{'model_calls':1},{'source_sha256':'0'*64},{'evidence':[]}):
            with self.subTest(over=over):
                p,_,_=self.preflight(**over)
                with self.assertRaises(w.WorkflowError):w.record_receipt(self.run,1,'text_reviewed',p)
        self.assertEqual(w.status(self.run)['sessions'][0]['state'],'selected')
    def test_audio_only_preflight_with_discrepancy_blocks_text_gate(self):
        w.create_run(self.index,1,self.run,review_scope='audio_only')
        manifest,status=self.staging(('Heading','A different sentence.'))
        r=w.run_preflight(self.run,1,manifest,status);self.assertFalse(r['passed']);self.assertEqual(sorted(d['type'] for d in r['discrepancies']),['staging_script_mismatch','substitution'])
        with self.assertRaises(w.WorkflowError):w.record_receipt(self.run,1,'text_reviewed',r['receipt']['path'])
    def test_audio_only_build_requires_the_preflighted_manifest_and_status(self):
        w.create_run(self.index,1,self.run,review_scope='audio_only')
        p,manifest,status=self.preflight();w.record_receipt(self.run,1,'text_reviewed',p);self.audio_receipt()
        other=self.put(self.root/'other.json',manifest.read_text().replace('A complete sentence.','A complete sentence.  '))
        with patch.object(w,'_build_vtt') as builder:
            with self.assertRaisesRegex(w.WorkflowError,'preflight'):w.build_session(self.run,1,other,status)
            builder.assert_not_called()
    def test_content_plus_audio_keeps_complete_review_lane(self):
        w.create_run(self.index,1,self.run,review_scope='content_plus_audio')
        p,_,_=self.preflight()
        with self.assertRaises(w.WorkflowError):w.record_receipt(self.run,1,'text_reviewed',p)
        w.record_receipt(self.run,1,'text_reviewed',self.full_text())
        self.assertEqual(json.loads((self.run/'state.json').read_text())['sessions']['1']['text_gate'],'complete_review')
    def test_cli_init_scope_and_preflight_are_compact_and_read_only_on_inputs(self):
        import subprocess,sys
        r=subprocess.run([sys.executable,w.__file__,'init','--index',str(self.index),'--count','1','--run-dir',str(self.run),'--compact','--review-scope','audio_only'],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['review_scope'],'audio_only')
        manifest,status=self.staging();before={str(p):w.sha(p) for p in (manifest,status,self.sources[1],self.scripts[1])}
        r=subprocess.run([sys.executable,w.__file__,'preflight','--run-dir',str(self.run),'--session','1','--manifest',str(manifest),'--generation-status',str(status)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);d=json.loads(r.stdout)
        self.assertTrue(d['passed']);self.assertEqual(d['model_calls'],0);self.assertTrue(d['receipt']['path'].startswith(str(self.run.resolve())))
        self.assertEqual(before,{str(p):w.sha(p) for p in (manifest,status,self.sources[1],self.scripts[1])})
        r=subprocess.run([sys.executable,w.__file__,'text','--run-dir',str(self.run),'--session','1','--receipt',d['receipt']['path']],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)

if __name__=='__main__':unittest.main()
