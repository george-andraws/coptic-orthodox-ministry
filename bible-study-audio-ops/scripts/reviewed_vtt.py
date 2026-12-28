#!/usr/bin/env python3
"""ASR cache/retry adapter. The conserved VTT builder remains timing authority.

Own no canonical audio. Retry only a documented per-sentence coverage omission
inside independently recognized neighboring word anchors. No invented times,
threshold relaxation, prompted transcription, global aliases, or synthesis.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
import make_narration_vtt as vt
import written_units as wu

SETTINGS = dict(language='en', word_timestamps=True, vad_filter=False,
                beam_size=5, condition_on_previous_text=False)
HELPERS = ('reviewed_vtt.py','written_units.py','make_narration_vtt.py','spoken_refs_and_debreath.py','coverage_preflight.py')

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def model_revision(model_name):
    """Exact local model snapshot (HF commit dir); fails closed if not installed."""
    from faster_whisper.utils import download_model
    return Path(download_model(model_name,local_files_only=True)).resolve().name

def recognition_identity(model_name,revision):
    """What determines recognized words: audio is bound separately. Adapter/retry/heading
    logic is deliberately excluded; it binds derived alignment instead."""
    import inspect
    return dict(SETTINGS,model=model_name,model_revision=revision,compute_type='int8',device='cpu',cpu_threads=6,
                faster_whisper=importlib.metadata.version('faster-whisper'),
                ctranslate2=importlib.metadata.version('ctranslate2'),
                recognizer_sha256=hashlib.sha256(inspect.getsource(vt.transcribe_file).encode()).hexdigest())

def helper_hashes():
    here=Path(vt.__file__).parent
    paths={'reviewed_vtt.py':Path(__file__),'written_units.py':Path(wu.__file__),'make_narration_vtt.py':Path(vt.__file__)}
    return {n:vt.sha256_file(paths.get(n,here/n)) for n in HELPERS}

def atomic_json(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        tmp=Path(f.name);json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def validate_words(words, duration=None):
    if not isinstance(words,list) or not words:raise ValueError('empty ASR evidence')
    last=0.0
    for w in words:
        a,b=w.get('start'),w.get('end')
        if not isinstance(w.get('word'),str) or not w['word'].strip():raise ValueError('invalid ASR word')
        if isinstance(a,bool) or isinstance(b,bool) or not isinstance(a,(int,float)) or not isinstance(b,(int,float)):
            raise ValueError('invalid ASR timestamp')
        if not math.isfinite(a) or not math.isfinite(b) or a<last-0.001 or b<a or (duration is not None and b>duration+0.001):
            raise ValueError('nonmonotonic/out-of-range ASR timestamps')
        last=b

def cached_words(audio,cache_dir,recognition,recognize):
    """Key = exact audio SHA + recognition identity. Older adapter-bound entries have other
    keys and are never read, rewritten or migrated."""
    audio=Path(audio); cache_dir=Path(cache_dir);cache_dir.mkdir(parents=True,exist_ok=True)
    before=vt.sha256_file(audio);binding=dict(audio_sha256=before,recognition=recognition)
    path=cache_dir/(digest(binding)+'.json')
    if path.exists():
        value=json.loads(path.read_text())
        if value.get('binding')!=binding or value.get('words_sha256')!=digest(value.get('words')):
            raise ValueError('ASR cache integrity mismatch')
        validate_words(value['words'])
        if vt.sha256_file(audio)!=before:raise ValueError('audio changed during cache read')
        return value['words']
    words=recognize();validate_words(words)
    if vt.sha256_file(audio)!=before:raise ValueError('audio changed during recognition')
    atomic_json(path,dict(binding=binding,words_sha256=digest(words),words=words))
    return words

def recovery_bounds(source,staged,words,sentence,duration,max_seconds=35):
    if not 1<=sentence<=len(source):raise ValueError('unknown source sentence')
    source_tokens,spans=vt._token_spans(source)
    staged_tokens,_=vt._token_spans(staged)
    exploded=vt.explode_words(words)
    rate,pairs=vt.align_tokens(source_tokens,staged_tokens)
    if rate<vt.ALIGN_MIN:raise ValueError('source/staged drift')
    _,asr=vt.align_tokens(staged_tokens,[w['token'] for w in exploded])
    s2t={a:b for a,b,ok in pairs if ok and a is not None and b is not None}
    t2a={a:b for a,b,ok in asr if ok and a is not None and b is not None}
    hits={a:t2a[b] for a,b in s2t.items() if b in t2a}
    begin,end=spans[sentence-1]
    left=[i for i in hits if i<begin];right=[i for i in hits if i>=end]
    if not left or not right:raise ValueError('omission lacks two independent neighbor anchors')
    # Map exploded ASR tokens back to the recognizer's own words (mirrors
    # vt.explode_words), so every window edge is a measured word start/end.
    owner=[n for n,w in enumerate(words) for _ in vt.tokens(w.get('word',''))]
    lo,hi=owner[hits[max(left)]],owner[hits[min(right)]]
    def fits(a,b):
        s,f=float(words[a]['start']),float(words[b]['end'])
        return (0<=s<f<=duration and f-s<=max_seconds
                and not any(w['start']<s<w['end'] or w['start']<f<w['end'] for w in words))
    # Both independent anchor words, whole, are mandatory.
    if not fits(lo,hi):raise ValueError('omission cannot fit a bounded focused window')
    # Surround the voice-switch omission with complete recognized context words,
    # alternating sides so neither is starved, until the cap or audio is reached.
    grow_left=grow_right=True
    while grow_left or grow_right:
        if grow_left:
            if lo>0 and fits(lo-1,hi):lo-=1
            else:grow_left=False
        if grow_right:
            if hi<len(words)-1 and fits(lo,hi+1):hi+=1
            else:grow_right=False
    return float(words[lo]['start']),float(words[hi]['end'])

def splice_words(original,retry,start,end):
    validate_words(original);validate_words(retry,end-start)
    if any(w['start']<start<w['end'] or w['start']<end<w['end'] for w in original):
        raise ValueError('retry boundary cuts an existing word')
    shifted=[dict(w,start=float(w['start'])+start,end=float(w['end'])+start) for w in retry]
    result=[w for w in original if w['end']<=start]+shifted+[w for w in original if w['start']>=end]
    validate_words(result)
    return result

def build_manifest(source,audio,manifest_path,generation_status_path,session,output,report_path,
                   expect_sha,model_name='medium.en',cache_dir=None):
    """Use the existing builder in a private module instance with measured ASR.

    ASR cache keys bind exact audio + recognition identity (model/snapshot,
    decode settings, library versions, recognizer source), not adapter bytes.
    The report's ``derived_alignment`` binds current helper hashes, inputs and
    the exact words used. Save failed builder reports and retry provenance.
    Maximum three narrow retries; a failed retry remains failure.
    """
    from faster_whisper import WhisperModel
    source,audio=Path(source),Path(audio)
    output,report_path=Path(output),Path(report_path)
    initial_audio=vt.sha256_file(audio)
    if expect_sha and initial_audio!=expect_sha:raise ValueError('unexpected audio identity')
    binding={str(p):vt.sha256_file(Path(p)) for p in (source,manifest_path,generation_status_path)}
    # Shared written view; invalid exclusions fail before any model or builder call.
    units,applied=wu.view_for_paths(source,manifest_path,generation_status_path,session)
    cache_dir=Path(cache_dir or report_path.parent/'asr-cache')
    settings=recognition_identity(model_name,model_revision(model_name))
    helpers=helper_hashes()
    model=WhisperModel(model_name,device='cpu',compute_type='int8',cpu_threads=6,local_files_only=True)
    name='_reviewed_vtt_'+uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location(name,vt.__file__)
    builder=importlib.util.module_from_spec(spec);sys.modules[name]=builder;spec.loader.exec_module(builder)
    try:
        raw=builder.transcribe_file
        words=cached_words(audio,cache_dir,settings,lambda:raw(model,audio))
        duration=vt.ffprobe_duration(audio)
        validate_words(words,duration)
        expected=wu.expected_sentences(units)
        if applied:builder.extract_written_units=lambda markdown:wu.build_view(markdown,json.loads(Path(manifest_path).read_text()),json.loads(Path(generation_status_path).read_text()),session)[0]
        plan=vt.manifest_session_plan(json.loads(Path(manifest_path).read_text()),json.loads(Path(generation_status_path).read_text()),session)
        attempts=[];seen=set()
        builder.load_whisper=lambda _: (model,model_name)
        builder.transcribe_file=lambda m,p: words if Path(p).resolve()==audio.resolve() else cached_words(Path(p),cache_dir,settings,lambda:raw(m,Path(p)))
        with tempfile.TemporaryDirectory(prefix='reviewed-vtt-') as temp:
            for attempt in range(4):
                if vt.sha256_file(audio)!=initial_audio or any(vt.sha256_file(Path(p))!=h for p,h in binding.items()):
                    raise ValueError('input changed during reviewed VTT build')
                try:
                    report=builder.build_manifest(source,audio,Path(manifest_path),Path(generation_status_path),session,output,report_path,expect_sha,model_name)
                    report['asr_recovery']=attempts;report['asr_settings']=settings
                    report['derived_alignment']=dict(audio_sha256=initial_audio,inputs=binding,recognition_sha256=digest(settings),
                                                     words_sha256=digest(words),helpers=helpers)
                    if applied:report['written_unit_exclusions']=applied
                    if vt.sha256_file(audio)!=initial_audio or any(vt.sha256_file(Path(p))!=h for p,h in binding.items()) or helper_hashes()!=helpers:
                        output.unlink(missing_ok=True);raise ValueError('input changed during reviewed VTT build')
                    atomic_json(report_path,report);return report
                except ValueError as error:
                    # Preserve exact red evidence, even if a later focused retry passes.
                    if report_path.exists():
                        failed=json.loads(report_path.read_text())
                        if applied:failed['written_unit_exclusions']=applied;atomic_json(report_path,failed)
                        atomic_json(report_path.with_name(report_path.stem+f'.attempt-{attempt}.json'),failed)
                    match=re.fullmatch(r'source sentence (\d+) ASR coverage [0-9.]+ < [0-9.]+',str(error))
                    if not match or attempt==3:raise
                    number=int(match[1])
                    if number in seen:raise ValueError('focused retry did not resolve coverage') from error
                    seen.add(number)
                    start,end=recovery_bounds(expected,[s['text'] for s in plan],words,number,duration)
                    clip=Path(temp)/f'retry-{number}.wav'
                    import subprocess
                    subprocess.run(['ffmpeg','-v','error','-y','-i',str(audio),'-ss',str(start),'-t',str(end-start),'-ar','16000','-ac','1',str(clip)],check=True,capture_output=True)
                    retry=cached_words(clip,cache_dir,settings,lambda:raw(model,clip))
                    words=splice_words(words,retry,start,end)
                    attempts.append(dict(sentence=number,start=start,end=end,clip_sha256=vt.sha256_file(clip),words_sha256=digest(retry),reason=str(error)))
    finally:sys.modules.pop(name,None)
