#!/usr/bin/env python3
"""Offline, receipt-gated review -> accepted audio -> existing VTT builder.

No model or TTS calls. The agent performs semantic review and project-specific
repair; this coordinator enforces identity, order, ownership and local closure.
"""
from __future__ import annotations
import argparse,contextlib,fcntl,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
import make_narration_vtt as vt
import written_units as wu

class WorkflowError(RuntimeError):pass
GATES=('full_decode','full_transcription_review','roles','joins','preservation')
STATES=('selected','text_reviewed','audio_verified','vtt_verified','installed')
VTT_FIELDS=('transcript_vtt','transcript_vtt_sha256','transcript_vtt_cues','transcript_vtt_flagged_paragraphs')
INPUTS=('source','audio','metadata','narration_only','script')

def sha(path):return vt.sha256_file(Path(path))
sha256=sha

def _json(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def _atomic_json(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def _snap(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}

def _verify(ref,overrides=None):
    path=Path(ref['path']);expected=(overrides or {}).get(str(path.resolve()),ref['sha256'])
    if not path.is_file() or sha(path)!=expected:raise WorkflowError(f'changed or missing input/evidence: {path}')

def _frontmatter(path):
    text=Path(path).read_text(encoding='utf-8')
    if not text.startswith('---\n'):return {},text
    end=text.find('\n---\n',4)
    if end<0:raise WorkflowError(f'malformed frontmatter: {path}')
    data={};key=None
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        if line[:1].isspace():
            if key and line.strip().startswith('- '):data[key].append(line.strip()[2:].strip('\"\''))
            continue # nested audio map is not a source-classification key
        m=re.fullmatch(r'([A-Za-z0-9_-]+):\s*(.*)',line)
        if not m:raise WorkflowError(f'unsupported frontmatter line: {line}')
        key,value=m.groups()
        if value.startswith('[') and value.endswith(']'):data[key]=[v.strip().strip('\"\'') for v in value[1:-1].split(',') if v.strip()]
        else:data[key]=value.strip('\"\'') if value else []
    return data,text[end+5:]

def _key(value):return re.sub(r'\s+','',str(value)).replace('–','-').replace('—','-').lower()

def _planned(index):
    headers=None;rows=[]
    for line in Path(index).read_text().splitlines():
        if '|' not in line:continue
        cells=[s.strip() for s in line.strip().strip('|').split('|')]
        names=[re.sub('[^a-z]','',c.lower()) for c in cells]
        if 'session' in names and any(x in ('passage','scripture') for x in names):
            if headers is not None:raise WorkflowError('multiple competing session tables')
            headers=names;continue
        if headers is None:continue
        if all(re.fullmatch(':?-{3,}:?',c) for c in cells):continue
        if len(cells)!=len(headers):continue
        value=cells[headers.index('session')]
        if not value.isdigit():continue
        passage=cells[next(i for i,x in enumerate(headers) if x in ('passage','scripture'))]
        rows.append({'session':int(value),'passage':passage})
    if not rows or len({x['session'] for x in rows})!=len(rows):raise WorkflowError('invalid unique numeric session table')
    return sorted(rows,key=lambda r:r['session'])

def _artifact(dirs,stem,suffix):
    found={str(p.resolve()):p.resolve() for d in dirs for p in d.iterdir() if p.is_file() and p.stem.casefold()==stem.casefold() and p.suffix.casefold()==suffix.casefold()}
    if len(found)>1:raise WorkflowError(f'ambiguous artifact: {stem}{suffix}')
    return next(iter(found.values()),None)

def discover(index,count):
    index=Path(index).resolve();root=index.parent
    if type(count) is not int or count<1:raise WorkflowError('count must be a positive integer')
    plan=_planned(index)
    dirs=list({str(p.resolve()):p.resolve() for p in root.iterdir() if p.is_dir() and p.name.casefold()=='audio'}.values())
    notes=[]
    for path in root.rglob('*.md'):
        if any(p.name.casefold() in ('audio','archive','archives','superseded') or p.name.startswith('.') for p in path.relative_to(root).parents if str(p)!='.'):continue
        meta,_=_frontmatter(path)
        if str(meta.get('type','')).startswith('archived'):continue
        if meta.get('type')!='chapter-study' or str(meta.get('publish','')).lower()!='true':continue
        if meta.get('status') not in ('active','publication-ready','drafted-verified'):continue
        notes.append((path.resolve(),meta))
    out={'selected':[],'missing_audio':[],'existing_vtt':[],'shortfall':0,'requested':count}
    for row in plan:
        matches=[(p,m) for p,m in notes if _key(row['passage']) in {_key(x) for x in m.get('passages',[])} and _key(row['passage']) in _key(m.get('title',''))]
        if len(matches)!=1:raise WorkflowError(f"session {row['session']}: expected one active source, found {len(matches)}")
        source,meta=matches[0]
        if meta.get('session') not in (None,str(row['session'])):raise WorkflowError('source session mismatch')
        audio=_artifact(dirs,source.stem,'.mp3');vtt=_artifact(dirs,source.stem,'.vtt')
        identity=dict(row,source=str(source))
        if audio is None:out['missing_audio'].append(identity);continue
        if vtt is not None:out['existing_vtt'].append(dict(identity,audio=str(audio),vtt=str(vtt)));continue
        if len(out['selected'])>=count:continue
        metadata=_artifact(dirs,source.stem+'.tts-metadata','.json')
        master=_artifact(dirs,source.stem+' - narration-only','.mp3')
        if metadata is None or master is None:raise WorkflowError(f"session {row['session']}: incomplete audio triple")
        md=_json(metadata)
        if md.get('session')!=row['session']:raise WorkflowError('metadata session mismatch')
        script=Path(md.get('staged_transcript',''))
        if not script.is_absolute():script=root/script
        if not script.is_file() or sha(script)!=md.get('script_hash'):raise WorkflowError('missing or mismatched original staged script')
        if md.get('sha256',md.get('final_sha256'))!=sha(audio) or md.get('narration_only_sha256')!=sha(master):raise WorkflowError('metadata/audio hash mismatch')
        out['selected'].append(dict(identity,audio=str(audio),metadata=str(metadata),narration_only=str(master),script=str(script.resolve()),transcript=str(audio.with_suffix('.transcript.txt')),vtt=str(audio.with_suffix('.vtt'))))
    out['shortfall']=max(0,count-len(out['selected']));return out

@contextlib.contextmanager
def book_lease(index,blocking=False):
    with (Path(index).resolve().parent/'.narration-review.lock').open('a+') as f:
        try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|(0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError as e:raise WorkflowError('another owner holds the book lease') from e
        yield # never remove the shared lock inode

def _owner(index):return Path(index).resolve().parent/'.narration-review-owner.json'

SCOPES=('audio_only','content_plus_audio')

def create_run(index,count,run_dir,allow_repair=False,review_scope=None):
    index=Path(index).resolve();run_dir=Path(run_dir).resolve()
    if review_scope is not None and review_scope not in SCOPES:raise WorkflowError(f'review_scope must be one of {SCOPES}')
    with book_lease(index):
        if (run_dir/'manifest.json').exists():raise WorkflowError('run exists; resume it')
        owner=_owner(index)
        if owner.exists() and _json(owner).get('active'):raise WorkflowError(f"existing book owner: {_json(owner)['run_dir']}; resume or explicitly abandon")
        found=discover(index,count)
        if not found['selected']:raise WorkflowError('no eligible missing-VTT sessions')
        targets={Path(s[k]).resolve() for s in found['selected'] for k in INPUTS+('vtt','transcript')}
        controls=[_snap(p) for p in index.parent.rglob('*') if p.is_file() and not any(x.startswith('.') for x in p.relative_to(index.parent).parts) and p.suffix.lower() in ('.md','.mp3','.json','.txt','.vtt') and p.resolve() not in targets and p.resolve()!=index]
        for s in found['selected']:s['inputs']={k:_snap(s[k]) for k in INPUTS}
        manifest=dict(version=2,run_dir=str(run_dir),index=_snap(index),allow_repair=bool(allow_repair),selection=found,controls=controls,models={'routine':{'provider':'openai-codex','model':'gpt-6-luna','reasoning_effort':'high'},'orchestrator':{'provider':'openai-codex','model':'gpt-6.1-sol'}})
        if review_scope is not None:manifest['review_scope']=review_scope # absent = legacy schema/behavior
        _atomic_json(run_dir/'manifest.json',manifest)
        _atomic_json(run_dir/'state.json',{'manifest_sha256':sha(run_dir/'manifest.json'),'sessions':{str(s['session']):{'state':'selected','receipts':{},'installed':{}} for s in found['selected']}})
        _atomic_json(owner,{'active':True,'run_dir':str(run_dir)})
        return manifest

def _load(run_dir):
    root=Path(run_dir);state=_json(root/'state.json')
    if sha(root/'manifest.json')!=state['manifest_sha256']:raise WorkflowError('immutable manifest changed')
    return _json(root/'manifest.json'),state

def _session(manifest,state,session):
    matches=[s for s in manifest['selection']['selected'] if s['session']==int(session)]
    if len(matches)!=1:raise WorkflowError('session outside frozen scope')
    return matches[0],state['sessions'][str(session)]

def _evidence(data,overrides=None):
    if not isinstance(data.get('evidence'),list) or not data['evidence']:raise WorkflowError('hash-bound evidence required')
    for ref in data['evidence']:_verify(ref,overrides)

def _check(manifest,state,partial=False):
    if not all(s['state']=='installed' for s in state['sessions'].values()):
        owner=_json(_owner(manifest['index']['path']))
        if owner.get('active') is not True or owner.get('run_dir')!=manifest['run_dir']:raise WorkflowError('run no longer holds book owner record')
    _verify(manifest['index'])
    for ref in manifest['controls']:_verify(ref)
    for s in manifest['selection']['selected']:
        st=state['sessions'][str(s['session'])]
        if st.get('transaction') and st['state']!='installed' and not partial:raise WorkflowError('pending transaction; recover before resume')
        overrides=st.get('installed',{})
        if partial and st.get('transaction'):
            continue # recovery separately checks each exact old/new target hash
        for ref in s['inputs'].values():_verify(ref,overrides)
        for record in st['receipts'].values():
            _verify(record);d=_json(record['path']);_evidence(d,overrides)
            if d.get('passed') is not True or d.get('unresolved_findings')!=[]:raise WorkflowError('review receipt no longer passes')
        for record in st.get('candidates',{}).values():_verify(record,overrides)
        if st.get('build'):
            for key in ('report','manifest','generation_status','vtt'):_verify(st['build'][key],overrides)

def open_run(run_dir):
    m,s=_load(run_dir);_check(m,s);return {'manifest':m,'state':s}

def _bundle(s,bundle):
    if set(bundle)!=set(INPUTS):raise WorkflowError('repair requires exact source/audio/master/metadata/script bundle')
    refs={k:_snap(v) for k,v in bundle.items()}
    if _frontmatter(bundle['source'])[1]!=_frontmatter(s['source'])[1]:raise WorkflowError('source body correction must be separately reviewed/restaged before this repair lane')
    md=_json(bundle['metadata']);old=_json(s['metadata'])
    if md.get('session')!=s['session'] or md.get('no_music') is not True:raise WorkflowError('only verified same-edition dry repair bundle is supported')
    if sha(bundle['audio'])!=sha(bundle['narration_only']):raise WorkflowError('dry repair master mismatch')
    if sha(bundle['script'])!=old['script_hash'] or md.get('script_hash')!=old['script_hash']:raise WorkflowError('changed spoken script requires new production review, not cached repair closure')
    if md.get('sha256',md.get('final_sha256'))!=sha(bundle['audio']) or md.get('narration_only_sha256')!=sha(bundle['narration_only']):raise WorkflowError('repair metadata final hash mismatch')
    if md.get('source_sha256')!=sha(bundle['source']) or not isinstance(md.get('duration_seconds'),(int,float)) or md['duration_seconds']<=0:raise WorkflowError('repair metadata source/duration mismatch')
    version=md.get('cache_version','')
    oldtext=Path(s['source']).read_text();newtext=Path(bundle['source']).read_text()
    if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',version) or version in oldtext or not re.search(r'^  cache_version:\s*[\"\']?'+re.escape(version)+r'[\"\']?\s*$',newtext,re.M):raise WorkflowError('repair needs a fresh matching cache_version')
    if md.get('staged_transcript')!=s['transcript']:raise WorkflowError('repair needs stable canonical script path')
    if md.get('voice_cast')!=old.get('voice_cast') or md.get('playback_speed_policy')!=old.get('playback_speed_policy'):raise WorkflowError('repair cannot silently change cast or pace')
    return refs

def _coverage_gate(s,d):
    """Audio-only text gate: deterministic retained-coverage identity, never a content review claim."""
    if d.get('source_sha256')!=s['inputs']['source']['sha256'] or d.get('script_sha256')!=s['inputs']['script']['sha256']:raise WorkflowError('coverage preflight must bind the frozen source and original script')
    if d.get('complete_source_review') is not False or d.get('complete_script_review') is not False or d.get('model_calls')!=0 or d.get('semantic_review')!='not_performed':raise WorkflowError('coverage preflight must not claim semantic/model review')
    if d.get('discrepancies')!=[] or d.get('excluded_heading_proposals')!=[]:raise WorkflowError('coverage preflight has unresolved discrepancies/proposals')
    bound={e['path']:e['sha256'] for e in d['evidence']}
    if bound.get(str(Path(s['source']).resolve()))!=d['source_sha256'] or bound.get(str(Path(s['script']).resolve()))!=d['script_sha256']:raise WorkflowError('coverage preflight evidence must hash-bind the frozen source and script')
    return {'manifest_sha256':d.get('manifest_sha256'),'generation_status_sha256':d.get('generation_status_sha256')}

def run_preflight(run_dir,session,manifest_path,generation_status_path):
    """Read-only on inputs; writes one receipt under the run's reviews dir. No model/ASR."""
    import coverage_preflight as cp
    m,st=_load(run_dir);_check(m,st);s,_=_session(m,st,session)
    r=cp.preflight(s['source'],s['script'],manifest_path,generation_status_path,int(session))
    if r['source_sha256']!=s['inputs']['source']['sha256'] or r['script_sha256']!=s['inputs']['script']['sha256']:raise WorkflowError('source/script changed since freeze')
    receipt=cp.write_receipt(r,Path(run_dir).resolve()/'reviews'/f'session-{session}')
    return dict(cp.compact(r,receipt),discrepancies=r['discrepancies'],excluded_heading_proposals=r['excluded_heading_proposals'])

def record_receipt(run_dir,session,gate,receipt_path):
    m,st=_load(run_dir)
    with book_lease(m['index']['path']):
        _check(m,st);s,state=_session(m,st,session)
        if gate not in ('text_reviewed','audio_verified') or STATES.index(state['state'])+1!=STATES.index(gate):raise WorkflowError('invalid gate transition')
        d=_json(receipt_path);kind='text_review' if gate=='text_reviewed' else 'audio_review'
        scope=m.get('review_scope') # None = legacy run: unchanged gate
        if gate=='text_reviewed' and scope=='audio_only':kind='coverage_preflight'
        if d.get('kind')!=kind or d.get('passed') is not True or d.get('unresolved_findings')!=[]:raise WorkflowError(f'receipt must be a passing {kind} with no unresolved findings')
        _evidence(d)
        if gate=='text_reviewed' and kind=='coverage_preflight':
            state['preflight']=_coverage_gate(s,d);state['text_gate']='coverage_preflight'
        elif gate=='text_reviewed':
            if d.get('source_sha256')!=s['inputs']['source']['sha256'] or d.get('script_sha256')!=s['inputs']['script']['sha256'] or d.get('complete_source_review') is not True or d.get('complete_script_review') is not True:raise WorkflowError('complete current source and script review required')
            if scope:state['text_gate']='complete_review'
        else:
            candidate=Path(d.get('candidate_path',s['audio'])).resolve()
            if d.get('original_audio_sha256')!=s['inputs']['audio']['sha256'] or d.get('candidate_sha256')!=sha(candidate):raise WorkflowError('audio receipt hash mismatch')
            if any(d.get('gates',{}).get(k) is not True for k in GATES):raise WorkflowError('all audio gates required')
            changed=sha(candidate)!=s['inputs']['audio']['sha256']
            if changed:
                if not m['allow_repair'] or not d.get('repair_evidence'):raise WorkflowError('changed audio requires authorized demonstrated repair')
                for ref in d['repair_evidence']:_verify(ref)
                refs=_bundle(s,d.get('repair_bundle',{}))
                if refs['audio']['sha256']!=sha(candidate):raise WorkflowError('candidate/bundle mismatch')
                state['candidates']=refs
            else:
                if candidate!=Path(s['audio']).resolve():raise WorkflowError('unchanged lane must use exact canonical audio')
                state['candidates']={k:s['inputs'][k] for k in INPUTS}
        state['receipts'][gate]=_snap(receipt_path);state['state']=gate
        _atomic_json(Path(run_dir)/'state.json',st);return {'session':session,'state':gate}

def _build_vtt(*args,**kwargs):
    import reviewed_vtt
    return reviewed_vtt.build_manifest(*args,**kwargs)

def build_session(run_dir,session,manifest_path,generation_status_path,model='medium.en',cache_dir=None):
    m,st=_load(run_dir)
    with book_lease(m['index']['path']):
        _check(m,st);s,state=_session(m,st,session)
        if state['state']!='audio_verified':raise WorkflowError('build requires text and audio gates')
        c=state['candidates'];source=Path(c['source']['path']);audio=Path(c['audio']['path'])
        production=_snap(manifest_path);generation=_snap(generation_status_path)
        pf=state.get('preflight')
        if pf and (pf['manifest_sha256']!=production['sha256'] or pf['generation_status_sha256']!=generation['sha256']):raise WorkflowError('build manifest/status differ from the coverage preflight that satisfied the text gate')
        units,applied=wu.view_for_paths(source,manifest_path,generation_status_path,session)
        output=Path(run_dir)/'staging'/f'session-{session}.vtt';report_path=output.with_suffix('.report.json')
        report=_build_vtt(source,audio,Path(manifest_path),Path(generation_status_path),int(session),output,report_path,c['audio']['sha256'],model,cache_dir=cache_dir)
        _check(m,st);_verify(production);_verify(generation)
        if report.get('status')!='verified' or not output.is_file() or len(report.get('spot_checks',[]))!=3 or any(x.get('passed') is not True for x in report['spot_checks']):raise WorkflowError('VTT verification failed')
        if report.get('written_unit_exclusions',[])!=applied:raise WorkflowError('builder report written_unit_exclusions differ from the validated manifest exclusions')
        vt.structural_check(output.read_text(),wu.expected_sentences(units),sha(audio),float(report['duration_seconds']))
        report.update(source_sha256=sha(source),audio_sha256=sha(audio),vtt_sha256=sha(output))
        _atomic_json(report_path,report)
        state['build']={'report':_snap(report_path),'manifest':production,'generation_status':generation,'vtt':_snap(output)}
        state['state']='vtt_verified';_atomic_json(Path(run_dir)/'state.json',st);return report

def _metadata(s,state,report,vtt):
    md=_json(state['candidates']['metadata']['path'])
    md.update(transcript_vtt=s['vtt'],transcript_vtt_sha256=sha(vtt),transcript_vtt_cues=report['cue_count'],transcript_vtt_flagged_paragraphs=report.get('flagged_paragraphs',[]))
    return md

def install_session(run_dir,session,interrupt_after=None):
    run_dir=Path(run_dir).resolve();m,st=_load(run_dir)
    with book_lease(m['index']['path']):
        _check(m,st);s,state=_session(m,st,session)
        if state['state']!='vtt_verified':raise WorkflowError('install requires verified VTT')
        if Path(s['vtt']).exists():raise WorkflowError('refusing to overwrite existing canonical VTT')
        report=_json(state['build']['report']['path']);c=state['candidates'];vtt=Path(state['build']['vtt']['path'])
        units,applied=wu.view_for_paths(c['source']['path'],state['build']['manifest']['path'],state['build']['generation_status']['path'],session)
        if report.get('written_unit_exclusions',[])!=applied:raise WorkflowError('builder report written_unit_exclusions differ from the validated manifest exclusions')
        vt.structural_check(vtt.read_text(),wu.expected_sentences(units),c['audio']['sha256'],float(report['duration_seconds']))
        if report['audio_sha256']!=c['audio']['sha256'] or report['source_sha256']!=c['source']['sha256'] or report['vtt_sha256']!=sha(vtt):raise WorkflowError('report/input mismatch')
        repaired=c['audio']['sha256']!=s['inputs']['audio']['sha256']
        if repaired:
            _bundle(s,{k:v['path'] for k,v in c.items()})
            if abs(_json(c['metadata']['path'])['duration_seconds']-report['duration_seconds'])>0.1:raise WorkflowError('repair duration differs from VTT audio')
        meta=run_dir/'staging'/f'session-{session}.metadata.json';_atomic_json(meta,_metadata(s,state,report,vtt))
        mapping={s['metadata']:meta,s['vtt']:vtt}
        if repaired:mapping.update({s['audio']:Path(c['audio']['path']),s['narration_only']:Path(c['narration_only']['path']),s['source']:Path(c['source']['path']),s['transcript']:Path(c['script']['path'])})
        entries=[]
        for n,(target,stage) in enumerate(sorted(mapping.items())):
            target=Path(target).resolve();stage=Path(stage).resolve()
            if target==stage:raise WorkflowError('staging target alias')
            old=sha(target) if target.exists() else None
            backup=run_dir/'backups'/f'session-{session}-{n}'
            if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,backup)
            entries.append({'target':str(target),'stage':str(stage),'sha256':sha(stage),'old_sha256':old,'backup':_snap(backup) if old is not None else None})
        journal=run_dir/'transactions'/f'session-{session}.json'
        _atomic_json(journal,{'session':int(session),'entries':entries})
        state['transaction']=_snap(journal);_atomic_json(run_dir/'state.json',st)
        return _finish(run_dir,m,st,s,state,interrupt_after)

def _finish(run_dir,m,st,s,state,interrupt_after=None):
    tx=state['transaction'];_verify(tx);journal=_json(tx['path'])
    allowed={str(Path(s[k]).resolve()) for k in INPUTS if k!='script'}|{str(Path(s[k]).resolve()) for k in ('vtt','transcript')}
    entries=journal['entries']
    if not entries or len({x['target'] for x in entries})!=len(entries) or any(x['target'] not in allowed for x in entries):raise WorkflowError('transaction outside exact target allowlist')
    _check(m,st,partial=True)
    pending={e['target']:e['sha256'] for e in entries if Path(e['target']).is_file() and sha(e['target'])==e['sha256']}
    for ref in state['receipts'].values():_verify(ref);_evidence(_json(ref['path']),pending)
    for ref in state['candidates'].values():_verify(ref,pending)
    for key in ('report','manifest','generation_status','vtt'):_verify(state['build'][key])
    for e in entries:
        target=Path(e['target']);current=sha(target) if target.exists() else None
        if current not in (e['old_sha256'],e['sha256']):raise WorkflowError('transaction target drift')
        _verify({'path':e['stage'],'sha256':e['sha256']})
        if e['backup']:_verify(e['backup'])
    if interrupt_after==0:return {'session':s['session'],'state':'installing'}
    for n,e in enumerate(entries,1):
        target=Path(e['target'])
        if not target.exists() or sha(target)!=e['sha256']:
            fd,tmp=tempfile.mkstemp(prefix='.narration-install-',dir=target.parent);os.close(fd)
            try:
                shutil.copyfile(e['stage'],tmp)
                with open(tmp,'rb') as f:os.fsync(f.fileno())
                os.replace(tmp,target)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        _verify({'path':str(target),'sha256':e['sha256']})
        if interrupt_after is not None and n>=interrupt_after:return {'session':s['session'],'state':'installing'}
    state['installed']={e['target']:e['sha256'] for e in entries};state['state']='installed'
    _atomic_json(Path(run_dir)/'state.json',st);_check(m,st)
    if all(x['state']=='installed' for x in st['sessions'].values()):_atomic_json(_owner(m['index']['path']),{'active':False,'run_dir':str(Path(run_dir).resolve())})
    return {'session':s['session'],'state':'installed','vtt_sha256':sha(s['vtt'])}

def recover_transaction(run_dir):
    m,st=_load(run_dir);count=0
    with book_lease(m['index']['path']):
        for s in m['selection']['selected']:
            state=st['sessions'][str(s['session'])]
            if state.get('transaction') and state['state']!='installed':_finish(Path(run_dir),m,st,s,state);count+=1
        _check(m,st)
    return {'recovered':count}

def abandon(run_dir):
    m,st=_load(run_dir)
    with book_lease(m['index']['path']):
        if any(x.get('transaction') and x['state']!='installed' for x in st['sessions'].values()):raise WorkflowError('recover pending transaction before abandoning')
        owner=_owner(m['index']['path'])
        if _json(owner).get('run_dir')!=str(Path(run_dir).resolve()):raise WorkflowError('not book owner')
        _atomic_json(owner,{'active':False,'run_dir':str(Path(run_dir).resolve()),'abandoned':True})
    return {'abandoned':True}

def status(run_dir):
    d=open_run(run_dir);m,st=d['manifest'],d['state']
    out={'sessions':[{'session':s['session'],'passage':s['passage'],'state':st['sessions'][str(s['session'])]['state']} for s in m['selection']['selected']],**{k:m['selection'][k] for k in ('requested','shortfall','missing_audio','existing_vtt')}}
    if 'review_scope' in m:
        out['review_scope']=m['review_scope']
        for row in out['sessions']:row['text_gate']=st['sessions'][str(row['session'])].get('text_gate')
    return out

def compact_selection(selection):
    selected=[{k:v for k,v in s.items() if k!='inputs'} for s in selection['selected']]
    return {**{k:selection[k] for k in ('requested','shortfall','missing_audio')},'selected':selected,'missing_audio_count':len(selection['missing_audio']),'existing_vtt_count':len(selection['existing_vtt']),'production_approved':False}

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    inventory=sub.add_parser('inventory');inventory.add_argument('--index',required=True);inventory.add_argument('--count',type=int,required=True)
    init=sub.add_parser('init');init.add_argument('--index',required=True);init.add_argument('--count',type=int,required=True);init.add_argument('--allow-repair',action='store_true');init.add_argument('--compact',action='store_true');init.add_argument('--review-scope',choices=SCOPES)
    for name in ('init','status','text','audio','preflight','build','install','recover','abandon'):
        cmd=init if name=='init' else sub.add_parser(name);cmd.add_argument('--run-dir',required=True)
        if name in ('text','audio','preflight','build','install'):cmd.add_argument('--session',type=int,required=True)
        if name in ('text','audio'):cmd.add_argument('--receipt',required=True)
        if name in ('preflight','build'):cmd.add_argument('--manifest',required=True);cmd.add_argument('--generation-status',required=True)
        if name=='build':cmd.add_argument('--model',default='medium.en');cmd.add_argument('--cache-dir')
    a=p.parse_args()
    try:
        if a.command=='inventory':out=compact_selection(discover(a.index,a.count))
        elif a.command=='preflight':
            out=run_preflight(a.run_dir,a.session,a.manifest,a.generation_status)
            out={k:v for k,v in out.items() if k not in ('discrepancies','excluded_heading_proposals')}|{'discrepancies':[{k:d[k] for k in ('id','type','source_unit_index','segment_order','segment_role','numeric','written_context','staged_context','detail') if k in d} for d in out['discrepancies']],'excluded_heading_proposals':[{k:x[k] for k in ('id','source_unit_index','text','accepted')} for x in out['excluded_heading_proposals']]}
        elif a.command=='init':
            out=create_run(a.index,a.count,a.run_dir,a.allow_repair,a.review_scope)
            if a.compact:out={**compact_selection(out['selection']),'manifest_path':str(Path(a.run_dir).resolve()/'manifest.json'),'manifest_sha256':sha(Path(a.run_dir)/'manifest.json'),'models':out['models'],**({'review_scope':out['review_scope']} if 'review_scope' in out else {})}
        elif a.command in ('text','audio'):out=record_receipt(a.run_dir,a.session,'text_reviewed' if a.command=='text' else 'audio_verified',a.receipt)
        elif a.command=='build':out=build_session(a.run_dir,a.session,a.manifest,a.generation_status,a.model,a.cache_dir)
        elif a.command=='install':out=install_session(a.run_dir,a.session)
        else:out={'status':status,'recover':recover_transaction,'abandon':abandon}[a.command](a.run_dir)
        print(json.dumps(out,ensure_ascii=False))
    except (WorkflowError,OSError,ValueError,KeyError) as e:
        print(json.dumps({'error':str(e)}));raise SystemExit(2)

if __name__=='__main__':main()
