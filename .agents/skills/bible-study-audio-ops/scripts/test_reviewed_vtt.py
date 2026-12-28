"""Fail-closed ASR caching and bounded omission recovery, no live STT."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class ReviewedVttTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(Path(__file__).with_name('reviewed_vtt.py').exists(), 'reviewed VTT adapter missing')
        self.m = importlib.import_module('reviewed_vtt')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_cache_reuses_only_matching_content_and_settings(self):
        audio = self.root/'a.mp3'; audio.write_bytes(b'audio')
        calls=[]
        def recognize():
            calls.append(1); return [{'word':'Hello','start':0.0,'end':1.0}]
        settings={'model':'medium.en','version':'test'}
        one=self.m.cached_words(audio,self.root/'cache',settings,recognize)
        self.assertEqual(one,self.m.cached_words(audio,self.root/'cache',settings,recognize))
        self.assertEqual(len(calls),1)
        audio.write_bytes(b'changed')
        self.m.cached_words(audio,self.root/'cache',settings,recognize)
        self.m.cached_words(audio,self.root/'cache',{'model':'small.en'},recognize)
        self.assertEqual(len(calls),3)

    def test_tampered_cache_is_rejected(self):
        audio=self.root/'a';audio.write_bytes(b'a')
        self.m.cached_words(audio,self.root/'cache',{},lambda:[{'word':'Hi','start':0,'end':1}])
        p=next((self.root/'cache').glob('*.json')); d=json.loads(p.read_text());d['words'][0]['word']='No';p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'cache'):
            self.m.cached_words(audio,self.root/'cache',{},lambda:[])

    def test_audio_changed_during_recognition_is_not_cached(self):
        audio=self.root/'a';audio.write_bytes(b'a')
        def recognize():
            audio.write_bytes(b'b'); return [{'word':'Hi','start':0,'end':1}]
        with self.assertRaisesRegex(ValueError,'changed'):
            self.m.cached_words(audio,self.root/'cache',{},recognize)
        self.assertEqual(list((self.root/'cache').glob('*.json')),[])

    def test_missing_sentence_gets_neighbor_anchored_bounded_window(self):
        words=[{'word':'First','start':1,'end':2},{'word':'sentence','start':2,'end':3},
               {'word':'Final','start':8,'end':9},{'word':'sentence','start':9,'end':10}]
        # Dominant intact source surrounds an omitted sentence.
        source=['First sentence.','Missing important sentence.','Final sentence.']
        start,end=self.m.recovery_bounds(source,source,words,2,11)
        # Both independent anchors plus every available complete recognized
        # context word; edges are measured word starts/ends, never a pad.
        self.assertEqual((start,end),(1.0,10.0))
        with self.assertRaisesRegex(ValueError,'bounded'):
            self.m.recovery_bounds(source,source,[dict(w,start=w['start']*20,end=w['end']*20) for w in words],2,220)

    # Measured-context fixtures: real-looking recognized words, a voice-switch
    # omission between 'Before'/'After' anchor sentences.
    LEAD=('Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu '
          'nu xi omicron pi rho sigma tau upsilon').split()
    TAIL=('one two three four five six seven eight nine ten eleven twelve '
          'thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty').split()
    def context_case(self,gap,step=0.5,fill=0.4):
        lead=[{'word':' '+w,'start':round(10+i*step,3),'end':round(10+i*step+fill,3)} for i,w in enumerate(self.LEAD)]
        edge=lead[-1]['end']
        tail=[{'word':' '+w,'start':round(edge+gap+i*step,3),'end':round(edge+gap+i*step+fill,3)} for i,w in enumerate(self.TAIL)]
        source=[' '.join(self.LEAD)+'.','Missing quoted Scripture spoken by another voice.',' '.join(self.TAIL)+'.']
        return source,lead+tail,tail[-1]['end']+30
    def assertRealEdges(self,words,start,end):
        starts={w['start'] for w in words}|{0.0};ends={w['end'] for w in words}
        # Real measured timestamps only, never a fabricated pad.
        self.assertTrue(start in ends or start in starts,start)
        self.assertTrue(end in starts or end in ends,end)
        for w in words:self.assertFalse(w['start']<start<w['end'] or w['start']<end<w['end'],w)
    def test_short_gap_includes_complete_context_words_on_both_sides(self):
        source,words,duration=self.context_case(gap=6)
        start,end=self.m.recovery_bounds(source,source,words,2,duration)
        lead_anchor=words[len(self.LEAD)-1];tail_anchor=words[len(self.LEAD)]
        inside=[w for w in words if start<=w['start'] and w['end']<=end]
        before=[w for w in inside if w['end']<=lead_anchor['end']]
        after=[w for w in inside if w['start']>=tail_anchor['start']]
        # The old adapter used only the two anchor words (+/-0.5s).
        self.assertGreaterEqual(len(before),9);self.assertGreaterEqual(len(after),9)
        self.assertLessEqual(end-start,35);self.assertRealEdges(words,start,end)
        self.assertLess(start,lead_anchor['start']);self.assertGreater(end,tail_anchor['end'])
    def test_long_gap_context_is_capped_and_still_contains_both_anchors(self):
        source,words,duration=self.context_case(gap=28)
        start,end=self.m.recovery_bounds(source,source,words,2,duration)
        lead_anchor=words[len(self.LEAD)-1];tail_anchor=words[len(self.LEAD)]
        self.assertLessEqual(end-start,35)
        self.assertLessEqual(start,lead_anchor['start']);self.assertGreaterEqual(end,tail_anchor['end'])
        self.assertRealEdges(words,start,end)
        # Context is balanced: neither side is starved for the other.
        left=sum(1 for w in words if start<=w['start'] and w['end']<=lead_anchor['end'])
        right=sum(1 for w in words if w['start']>=tail_anchor['start'] and w['end']<=end)
        self.assertLessEqual(abs(left-right),1)
    def test_window_respects_custom_cap_and_is_deterministic(self):
        source,words,duration=self.context_case(gap=6)
        for cap in (10,15,20,35):
            with self.subTest(cap=cap):
                one=self.m.recovery_bounds(source,source,words,2,duration,max_seconds=cap)
                self.assertEqual(one,self.m.recovery_bounds(source,source,words,2,duration,max_seconds=cap))
                self.assertLessEqual(one[1]-one[0],cap);self.assertRealEdges(words,*one)
    def test_anchor_gap_beyond_cap_fails_closed(self):
        source,words,duration=self.context_case(gap=40)
        with self.assertRaisesRegex(ValueError,'bounded'):
            self.m.recovery_bounds(source,source,words,2,duration)
    def test_nonexistent_or_one_sided_anchors_fail_closed(self):
        source,words,duration=self.context_case(gap=6)
        lead=words[:len(self.LEAD)];tail=words[len(self.LEAD):]
        for kept in (lead,tail):
            with self.subTest(first=kept[0]['word']):
                with self.assertRaisesRegex(ValueError,'anchor'):
                    self.m.recovery_bounds(source,source,kept,2,duration)
        with self.assertRaisesRegex(ValueError,'unknown'):
            self.m.recovery_bounds(source,source,words,9,duration)
    def test_monotonic_window_never_cuts_touching_neighbor_words(self):
        source,words,duration=self.context_case(gap=6)
        # Whisper commonly emits contiguous words; edges must still not cut one.
        words=[dict(w) for w in words]
        for a,b in zip(words,words[1:]):a['end']=b['start']
        self.m.validate_words(words,duration)
        start,end=self.m.recovery_bounds(source,source,words,2,duration)
        self.assertRealEdges(words,start,end)
        merged=self.m.splice_words(words,[{'word':'Recovered','start':1.0,'end':1.5}],start,end)
        self.m.validate_words(merged,duration)

    def test_splice_uses_real_relative_word_times_and_rejects_bad_timestamps(self):
        original=[{'word':'Before','start':1,'end':2},{'word':'After','start':8,'end':9}]
        merged=self.m.splice_words(original,[{'word':'Missing','start':1,'end':2}],3,7)
        self.assertEqual(merged[1],{'word':'Missing','start':4.0,'end':5.0})
        with self.assertRaises(ValueError):self.m.splice_words(original,[{'word':'Missing','start':-1,'end':2}],3,7)
        with self.assertRaises(ValueError):self.m.splice_words(original,[{'word':'Missing','start':1,'end':8}],3,7)

    def test_boundaries_must_not_cut_existing_words(self):
        with self.assertRaisesRegex(ValueError,'boundary'):
            self.m.splice_words([{'word':'Intact','start':2,'end':4}],[{'word':'Hi','start':0,'end':1}],3,7)

class ReviewedVttWrittenViewTests(unittest.TestCase):
    """Real private builder + shared written view; fake Whisper, real ffmpeg audio."""
    SOURCE=('---\ntitle: "x"\n---\n# Title\n\nFirst sentence here. Second sentence here.\n\n'
            '## Unspoken Heading\n\nThird sentence follows now with several more words.\n')
    STAGED=['Title','First sentence here. Second sentence here.','Third sentence follows now with several more words.']
    def setUp(self):
        import os,subprocess,sys,types,hashlib
        self.m=importlib.import_module('reviewed_vtt')
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.audio=self.root/'a.wav'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=16000:cl=mono','-t','10',str(self.audio)],check=True)
        self.spoken=self.STAGED;test=self;self.calls=[]
        r=patch.object(self.m,'model_revision',return_value='snapshot-test');r.start();self.addCleanup(r.stop)
        class Word:
            def __init__(s,word,start,end):s.word,s.start,s.end=word,start,end
        class Model:
            def __init__(s,*a,**k):pass
            def transcribe(s,path,**k):
                test.calls.append(str(path))
                toks=[t for x in test.spoken for t in x.replace('.','').split()]
                step=(9.0 if Path(path).resolve()==test.audio.resolve() else 0.04)/len(toks)
                return [types.SimpleNamespace(words=[Word(' '+t,0.3+i*step,0.3+i*step+step*0.8) for i,t in enumerate(toks)])],None
        fake=types.ModuleType('faster_whisper');fake.WhisperModel=Model
        p=patch.dict(sys.modules,{'faster_whisper':fake});p.start();self.addCleanup(p.stop)
        v=patch('importlib.metadata.version',return_value='test');v.start();self.addCleanup(v.stop)
        self.source=self.root/'s.md';self.source.write_text(self.SOURCE)
        self.body_sha=hashlib.sha256(self.SOURCE.split('\n---\n',1)[1].encode()).hexdigest()
    def write_manifest(self,exclusions=None):
        data={'sessions':[{'session':8}],'segments':[{'session':8,'order':i,'text':t} for i,t in enumerate(self.spoken)]}
        if exclusions is not None:data['written_unit_exclusions']=exclusions
        status={'status':'ready','results':[{'session':8,'order':i,'audio':{'status':'cached','sha256':'0'*64}} for i in range(len(self.spoken))]}
        (self.root/'m.json').write_text(json.dumps(data));(self.root/'g.json').write_text(json.dumps(status))
    def entry(self,**kw):
        return dict(dict(session=8,source_body_sha256=self.body_sha,source_unit_index=2,kind='heading',text='Unspoken Heading',reason='absent from original staging'),**kw)
    def build(self):
        return self.m.build_manifest(self.source,self.audio,self.root/'m.json',self.root/'g.json',8,self.root/'out.vtt',self.root/'report.json',None,cache_dir=self.root/'cache')
    def test_explicit_exclusion_builds_every_spoken_sentence_and_reports_applied_entry(self):
        self.write_manifest([self.entry()])
        report=self.build()
        self.assertEqual(report['status'],'verified');self.assertEqual(report['asr_recovery'],[])
        self.assertEqual(report['written_unit_exclusions'],[self.entry()])
        cues=[c['text'] for c in self.m.vt.parse_vtt((self.root/'out.vtt').read_text())]
        self.assertEqual(cues,['Title','First sentence here.','Second sentence here.','Third sentence follows now with several more words.'])
        self.assertEqual(json.loads((self.root/'report.json').read_text())['written_unit_exclusions'],[self.entry()])
        self.assertEqual(report['sentences'],4)
    def test_without_exclusions_default_builder_still_fails_on_absent_heading(self):
        self.write_manifest()
        with self.assertRaisesRegex(ValueError,'source sentence 4 ASR coverage|focused retry did not resolve'):self.build()
        self.assertFalse((self.root/'out.vtt').exists())
        self.assertNotIn('written_unit_exclusions',json.loads((self.root/'report.json').read_text()))
    def test_default_view_with_spoken_heading_is_unchanged_and_unannotated(self):
        self.spoken=['Title','First sentence here. Second sentence here.','Unspoken Heading','Third sentence follows now with several more words.']
        self.write_manifest()
        report=self.build();self.assertEqual(report['status'],'verified');self.assertNotIn('written_unit_exclusions',report)
        self.assertEqual(report['sentences'],5)
    def test_drifted_or_prose_exclusion_never_reaches_builder(self):
        for bad in ([self.entry(source_body_sha256='0'*64)],[self.entry(source_unit_index=1,text='First sentence here. Second sentence here.')]):
            with self.subTest(bad=bad):
                self.write_manifest(bad)
                with self.assertRaises(ValueError):self.build()
                self.assertFalse((self.root/'out.vtt').exists());self.assertFalse((self.root/'report.json').exists())

class RecognitionIdentityTests(unittest.TestCase):
    """ASR cache = exact audio + recognition identity; adapter/helper bytes bind only derived alignment."""
    SOURCE=ReviewedVttWrittenViewTests.SOURCE;STAGED=ReviewedVttWrittenViewTests.STAGED
    setUp=ReviewedVttWrittenViewTests.setUp;write_manifest=ReviewedVttWrittenViewTests.write_manifest
    entry=ReviewedVttWrittenViewTests.entry;build=ReviewedVttWrittenViewTests.build
    def rebuild(self):
        (self.root/'out.vtt').unlink(missing_ok=True);before=len(self.calls);report=self.build();return report,len(self.calls)-before
    def test_recognition_identity_excludes_adapter_bytes_and_names_the_recognizer(self):
        import inspect,hashlib
        ident=self.m.recognition_identity('medium.en','rev-1')
        self.assertFalse(any('adapter' in k for k in ident))
        self.assertEqual(ident['recognizer_sha256'],hashlib.sha256(inspect.getsource(self.m.vt.transcribe_file).encode()).hexdigest())
        self.assertEqual((ident['model'],ident['model_revision'],ident['beam_size'],ident['compute_type']),('medium.en','rev-1',5,'int8'))
        for other in (self.m.recognition_identity('small.en','rev-1'),self.m.recognition_identity('medium.en','rev-2')):
            self.assertNotEqual(self.m.digest(ident),self.m.digest(other))
        def changed(model,path):return []
        with patch.object(self.m.vt,'transcribe_file',changed):
            self.assertNotEqual(self.m.recognition_identity('medium.en','rev-1')['recognizer_sha256'],ident['recognizer_sha256'])
    def test_adapter_or_helper_change_reuses_recognition_but_rebinds_alignment(self):
        import shutil
        self.write_manifest([self.entry()]);first,n=self.rebuild()
        self.assertGreaterEqual(n,1);self.assertEqual(self.calls[0],str(self.audio))
        edited=self.root/'reviewed_vtt_edited.py';shutil.copy(self.m.__file__,edited)
        edited.write_text(edited.read_text()+'\n# heading/retry logic edit\n')
        with patch.object(self.m,'__file__',str(edited)):second,n=self.rebuild()
        self.assertEqual(n,0,'adapter edit must not invalidate exact recognition cache')
        self.assertEqual(second['status'],'verified');self.assertEqual(first['asr_settings'],second['asr_settings'])
        a,b=first['derived_alignment'],second['derived_alignment']
        self.assertEqual(set(a['helpers']),{'reviewed_vtt.py','written_units.py','make_narration_vtt.py','spoken_refs_and_debreath.py','coverage_preflight.py'})
        self.assertNotEqual(a['helpers']['reviewed_vtt.py'],b['helpers']['reviewed_vtt.py'])
        self.assertEqual((a['words_sha256'],a['inputs'],a['audio_sha256']),(b['words_sha256'],b['inputs'],b['audio_sha256']))
    def test_recognition_setting_library_or_model_revision_change_invalidates_cache(self):
        self.write_manifest([self.entry()]);_,first=self.rebuild()
        with patch('importlib.metadata.version',return_value='test-2'):_,n=self.rebuild()
        self.assertEqual(n,first)
        with patch.object(self.m,'model_revision',return_value='snapshot-other'):_,n=self.rebuild()
        self.assertEqual(n,first)
        _,n=self.rebuild();self.assertEqual(n,0)
    def test_malformed_or_stale_cached_words_fail_closed_without_new_asr(self):
        self.write_manifest([self.entry()]);self.rebuild();calls=len(self.calls)
        audio_sha=self.m.vt.sha256_file(self.audio)
        [full]=[p for p in (self.root/'cache').glob('*.json') if json.loads(p.read_text())['binding']['audio_sha256']==audio_sha]
        good=full.read_text()
        def backwards(d):d['words'][0]['start']=99.0;d['words_sha256']=self.m.digest(d['words'])
        def rebound(d):d['binding']['recognition']={}
        def tampered(d):d['words'][1]['word']=' changed'
        def legacy_shape(d):d['binding']['settings']=d['binding'].pop('recognition')
        for mutate in (backwards,rebound,tampered,legacy_shape):
            with self.subTest(mutate=mutate.__name__):
                d=json.loads(good);mutate(d);full.write_text(json.dumps(d))
                with self.assertRaises(ValueError):self.rebuild()
                self.assertEqual(len(self.calls),calls);self.assertFalse((self.root/'out.vtt').exists())
        full.write_text(good)
    def test_old_adapter_bound_cache_is_left_untouched_not_migrated(self):
        self.write_manifest([self.entry()])
        audio_sha=self.m.vt.sha256_file(self.audio)
        legacy=dict(self.m.SETTINGS,model='medium.en',compute_type='int8',device='cpu',faster_whisper='test',ctranslate2='test',adapter_sha256='a'*64)
        words=[{'word':'Fabricated','start':0.0,'end':0.5}]
        path=self.root/'cache'/(self.m.digest(dict(audio_sha256=audio_sha,settings=legacy))+'.json');path.parent.mkdir()
        path.write_text(json.dumps(dict(binding=dict(audio_sha256=audio_sha,settings=legacy),words_sha256=self.m.digest(words),words=words)))
        before=path.read_bytes();report,n=self.rebuild()
        self.assertEqual(report['status'],'verified');self.assertEqual(path.read_bytes(),before)
        self.assertGreaterEqual(n,1);self.assertEqual(self.calls[0],str(self.audio))

if __name__=='__main__':unittest.main()
