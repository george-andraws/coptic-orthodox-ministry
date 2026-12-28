#!/usr/bin/env python3
"""Deterministic audio-only coverage preflight. No model, ASR or TTS calls.

Compares the shared written view (``written_units``: the builder's own
``extract_written_units`` plus validated manifest exclusions) with the frozen
production manifest's ordered role segments, the original consumed staging
script and the generation-status text hashes. Every unmatched token run is
reported at once with source-unit and segment identity. A whole source heading
absent from staging becomes a *proposal* (never an accepted exclusion). Scripture
references are compared after the installed spoken-reference verbalization on
both sides; distinct numbers are never equated. Passing proves retained-coverage
identity only, not theological/source correctness: the receipt says so.
"""
from __future__ import annotations
import argparse
import copy
import difflib
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import make_narration_vtt as vt
import written_units as wu
from spoken_refs_and_debreath import unsay_scripture_colons

PROPOSED_REASON = 'PROPOSED: heading absent from original consumed staging at this source position; requires review'
LIMITATIONS = [
    'Deterministic text-identity coverage only; no theological, source-accuracy or Scripture-wording review.',
    'Compares texts, not audio: spoken-audio defects (e.g. a misread reference) need ASR/listening evidence.',
    'Proposals are not accepted exclusions; prose is never dropped automatically.',
]


def sha(path):
    return vt.sha256_file(Path(path))


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _norm_tokens(text):
    return vt.tokens(unsay_scripture_colons(text))


def _stream(pieces):
    """[(owner, text)] -> (canon tokens, raw tokens, owner per token, changed-by-verbalization count)."""
    canon, raw, owner, changed = [], [], [], 0
    for key, text in pieces:
        toks = _norm_tokens(text)
        changed += toks != vt.tokens(text)
        canon += [wu._canon(t) for t in toks]
        raw += toks
        owner += [key] * len(toks)
    return canon, raw, owner, changed


def _slide_to_heading(i, j, canon, owner, units):
    """Equivalent placement of a pure deletion [i,j) that exactly covers one heading, if any."""
    lo, hi = i, j
    while lo > 0 and canon[lo - 1] == canon[hi - 1]:
        lo, hi = lo - 1, hi - 1
    left = lo
    lo, hi = i, j
    while hi < len(canon) and canon[lo] == canon[hi]:
        lo, hi = lo + 1, hi + 1
    for start in range(left, lo + 1):
        end = start + (j - i)
        keys = set(owner[start:end])
        if len(keys) == 1:
            k = next(iter(keys))
            span = [n for n, o in enumerate(owner) if o == k]
            if units[k]['kind'] == 'heading' and span == list(range(start, end)):
                return start, end
    return i, j


def _context(raw, a, b, width=6):
    return ' '.join(raw[max(0, a - width):a]) + ' [' + ' '.join(raw[a:b]) + '] ' + ' '.join(raw[b:b + width])


def preflight(source, script, manifest_path, generation_status_path, session):
    source, script = Path(source).resolve(), Path(script).resolve()
    manifest_path, generation_status_path = Path(manifest_path).resolve(), Path(generation_status_path).resolve()
    hashes = {k: sha(p) for k, p in (('source', source), ('script', script), ('manifest', manifest_path),
                                      ('generation_status', generation_status_path))}
    markdown = source.read_text(encoding='utf-8')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    status = json.loads(generation_status_path.read_text(encoding='utf-8'))
    plan = vt.manifest_session_plan(manifest, status, session)  # fail closed on incomplete evidence
    units = vt.extract_written_units(markdown)
    _kept, applied, evidence = wu.build_view_with_evidence(markdown, manifest, status, session)  # validates exclusions
    drop = {e['source_unit_index'] for e in applied}
    w_canon, w_raw, w_owner, w_changed = _stream([(i, ' '.join(u['sentences'])) for i, u in enumerate(units) if i not in drop])
    s_canon, s_raw, s_owner, s_changed = _stream([(n, seg['text']) for n, seg in enumerate(plan)])
    discrepancies, proposals = [], []

    def seg(n):
        return {'segment_order': plan[n]['order'], 'segment_role': plan[n].get('role')} if n is not None else {}

    def finding(tag, i1, i2, j1, j2):
        written = w_raw[i1:i2]
        staged = s_raw[j1:j2]
        anchor = s_owner[j1] if j1 < j2 else (s_owner[j1 - 1] if j1 else None)
        item = {'type': {'delete': 'missing_from_staging', 'insert': 'extra_in_staging', 'replace': 'substitution'}[tag],
                'source_unit_index': w_owner[i1] if i1 < i2 else (w_owner[i1 - 1] if i1 else None),
                'source_unit_kind': None, 'written_tokens': written, 'staged_tokens': staged,
                'numeric': any(any(c.isdigit() for c in t) for t in written + staged),
                'written_context': _context(w_raw, i1, i2), 'staged_context': _context(s_raw, j1, j2),
                'decision': 'escalate', **seg(anchor)}
        if item['source_unit_index'] is not None:
            item['source_unit_kind'] = units[item['source_unit_index']]['kind']
        if tag == 'insert':
            needle = s_canon[j1:j2]
            rest = s_canon[:j1] + ['\0'] + s_canon[j2:]
            item['duplicate'] = any(rest[x:x + len(needle)] == needle for x in range(len(rest) - len(needle) + 1)) or \
                any(w_canon[x:x + len(needle)] == needle for x in range(len(w_canon) - len(needle) + 1))
        discrepancies.append(item)

    def whole_heading(a, b):
        u = w_owner[a]
        return units[u]['kind'] == 'heading' and [n for n, o in enumerate(w_owner) if o == u] == list(range(a, b))

    matcher = difflib.SequenceMatcher(None, w_canon, s_canon, autojunk=False)
    matched = sum(b.size for b in matcher.get_matching_blocks())
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            continue
        if tag != 'delete':
            finding(tag, i1, i2, j1, j2)
            continue
        i1, i2 = _slide_to_heading(i1, i2, w_canon, w_owner, units)
        k = i1
        while k < i2:  # one finding/proposal per source unit
            e = k
            while e < i2 and w_owner[e] == w_owner[k]:
                e += 1
            if whole_heading(k, e):
                u = w_owner[k]
                entry = dict(session=session, source_body_sha256=wu.source_body_sha256(markdown), source_unit_index=u,
                             kind='heading', text=units[u]['text'], reason=PROPOSED_REASON)
                proposals.append({'source_unit_index': u, 'text': units[u]['text'], 'accepted': False,
                                  'entry': entry, 'context': _context(w_raw, k, e)})
            else:
                finding('delete', k, e, j1, j1)
            k = e

    # Original consumed staging script must be the same ordered segments (token identity).
    paragraphs = [p.strip() for p in script.read_text(encoding='utf-8').split('\n\n') if p.strip()]
    if len(paragraphs) != len(plan):
        discrepancies.append({'type': 'staging_script_mismatch', 'detail': f'{len(paragraphs)} script paragraphs != {len(plan)} manifest segments', 'decision': 'escalate', 'numeric': False})
    else:
        for n, (p, segment) in enumerate(zip(paragraphs, plan)):
            if vt.tokens(p) != vt.tokens(segment['text']):
                discrepancies.append({'type': 'staging_script_mismatch', 'detail': 'script paragraph differs from manifest segment', 'decision': 'escalate', 'numeric': False, **seg(n)})
    by_order = {r.get('order'): r for r in status.get('results', []) if r.get('session') == session}
    unhashed = 0
    for n, segment in enumerate(plan):
        expected = by_order[segment['order']].get('text_hash')
        if expected is None:
            unhashed += 1
        elif expected != hashlib.sha256(segment['text'].encode('utf-8')).hexdigest():
            discrepancies.append({'type': 'segment_text_hash_mismatch', 'decision': 'escalate', 'numeric': False, **seg(n)})
    for item in discrepancies:
        item['id'] = 'D' + _digest(item)[:10]
    for p in proposals:
        p['id'] = 'H' + _digest(p['entry'])[:10]
        trial = copy.deepcopy(manifest)
        trial[wu.FIELD] = list(trial.get(wu.FIELD, [])) + [p['entry']]
        try:
            wu.build_view_with_evidence(markdown, trial, status, session)
            p['would_validate_under_exclusion_contract'] = True
        except ValueError as error:
            p['would_validate_under_exclusion_contract'] = False
            p['contract_error'] = str(error)
    unresolved = [d['id'] for d in discrepancies] + [p['id'] for p in proposals]
    limitations = list(LIMITATIONS) + ([f'{unhashed} segments lack generation-status text_hash'] if unhashed else [])
    core = {'session': session, 'input_sha256': hashes, 'discrepancies': discrepancies,
            'excluded_heading_proposals': proposals, 'applied_exclusions': applied}
    return {
        'kind': 'coverage_preflight', 'session': session, 'passed': not unresolved, 'unresolved_findings': unresolved,
        'source_sha256': hashes['source'], 'script_sha256': hashes['script'],
        'manifest_sha256': hashes['manifest'], 'generation_status_sha256': hashes['generation_status'],
        'source_body_sha256': wu.source_body_sha256(markdown),
        'complete_source_review': False, 'complete_script_review': False,
        'semantic_review': 'not_performed', 'model_calls': 0,
        'coverage': {'written_tokens': len(w_canon), 'staged_tokens': len(s_canon), 'matched_tokens': matched,
                     'written_units': len(units), 'manifest_segments': len(plan),
                     'roles': sorted({s.get('role') for s in plan if s.get('role')})},
        'normalizations': {'reference_verbalization': {'written_units': w_changed, 'staged_segments': s_changed}},
        'discrepancies': discrepancies, 'excluded_heading_proposals': proposals,
        'applied_exclusions': applied, 'exclusion_evidence': evidence,
        'evidence': [{'path': str(p), 'sha256': hashes[k]} for k, p in (('source', source), ('script', script),
                     ('manifest', manifest_path), ('generation_status', generation_status_path))],
        'limitations': limitations, 'fingerprint': _digest(core),
    }


def write_receipt(result, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"coverage-preflight-session-{result['session']}-{result['fingerprint'][:12]}.json"
    fd, tmp = tempfile.mkstemp(prefix='.preflight-', dir=out)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return {'path': str(path.resolve()), 'sha256': sha(path)}


def compact(result, receipt):
    keep = ('id', 'type', 'source_unit_index', 'source_unit_kind', 'segment_order', 'segment_role', 'numeric',
            'duplicate', 'written_context', 'staged_context', 'detail', 'decision')
    return {'passed': result['passed'], 'session': result['session'], 'coverage': result['coverage'],
            'normalizations': result['normalizations'],
            'discrepancies': [{k: d[k] for k in keep if k in d} for d in result['discrepancies']],
            'excluded_heading_proposals': [{k: p[k] for k in ('id', 'source_unit_index', 'text', 'accepted',
                                            'would_validate_under_exclusion_contract') if k in p}
                                           for p in result['excluded_heading_proposals']],
            'applied_exclusions': [e['source_unit_index'] for e in result['applied_exclusions']],
            'complete_source_review': False, 'model_calls': 0, 'receipt': receipt}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('--source', '--script', '--manifest', '--generation-status', '--output-dir'):
        p.add_argument(name, required=True)
    p.add_argument('--session', type=int, required=True)
    a = p.parse_args(argv)
    try:
        result = preflight(a.source, a.script, a.manifest, a.generation_status, a.session)
    except (ValueError, OSError, KeyError) as error:
        print(json.dumps({'error': str(error)}))
        return 2
    print(json.dumps(compact(result, write_receipt(result, a.output_dir)), ensure_ascii=False))
    return 0 if result['passed'] else 3


if __name__ == '__main__':
    sys.exit(main())
