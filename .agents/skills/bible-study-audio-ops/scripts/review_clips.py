#!/usr/bin/env python3
"""Extract hash-bound before/after listening clips from ORIGINAL and CORRECTED final masters.

Decode-side accurate seek (``-ss`` after ``-i``), PCM WAV out, no filters,
normalization, tempo change or provider call. Masters are only read. Every range
is validated against the measured master duration (never silently clipped) and
every clip is fully decoded and duration-checked. Clips live under a stable
no-space key directory (default ``~/.hermes/audio_cache/review-clips/<key>``),
not prunable scratch. The receipt records what to listen for; it never records a
perceptual judgement (``perceptual_assessment: not_assessed``).
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_ROOT = Path.home() / '.hermes' / 'audio_cache' / 'review-clips'
MAX_CLIP_SECONDS = 60.0
DURATION_TOLERANCE = 0.05
VERSIONS = ('original', 'corrected')
ID_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _probe_duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(path)],
                         check=True, capture_output=True, text=True).stdout
    value = float(json.loads(out)['format']['duration'])
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f'unusable duration for {path}')
    return value


def _full_decode(path):
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-f', 'null', '-'], check=True, capture_output=True)
    return True


def _extract_clip(src, start, end, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', str(src), '-ss', f'{start:.6f}', '-t', f'{end - start:.6f}',
                    '-map', '0:a:0', '-c:a', 'pcm_s16le', str(out)], check=True, capture_output=True)


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name} must be a nonempty string')
    return value


def _parent(ref, name):
    if not isinstance(ref, dict) or not isinstance(ref.get('path'), str):
        raise ValueError(f'{name} master needs a path')
    path = Path(ref['path']).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'{name} master missing: {path}')
    expected = ref.get('sha256')
    if expected is not None and not (isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected)):
        raise ValueError(f'{name} expected sha256 must be lowercase hex')
    actual = sha(path)
    if expected is not None and actual != expected:
        raise ValueError(f'{name} master sha256 {actual} != expected {expected}')
    return {'path': str(path), 'sha256': actual, 'expected_sha256': expected, 'duration_seconds': round(_probe_duration(path), 6)}


def _evidence(refs):
    if not isinstance(refs, list) or not refs:
        raise ValueError('demonstrated_fault needs nonempty hash-bound evidence')
    for ref in refs:
        if not isinstance(ref, dict) or not Path(str(ref.get('path'))).is_file() or sha(ref['path']) != ref.get('sha256'):
            raise ValueError('demonstrated_fault evidence missing or hash mismatch')
    return refs


def _validate(spec, masters):
    clips = spec.get('clips') if isinstance(spec, dict) else None
    if not isinstance(clips, list) or not clips:
        raise ValueError('spec needs a nonempty clips list')
    ids = set()
    for clip in clips:
        if not isinstance(clip, dict):
            raise ValueError('clip must be an object')
        if not isinstance(clip.get('id'), str) or not ID_RE.fullmatch(clip['id']) or clip['id'] in ids:
            raise ValueError(f'clip id must be unique [A-Za-z0-9_-], got {clip.get("id")!r}')
        ids.add(clip['id'])
        _text(clip.get('claim'), 'claim'); _text(clip.get('listen_for'), 'listen_for')
        if len(masters) == 1 and (clip.get('ambiguous') is not True or 'corrected' in clip or 'demonstrated_fault' in clip):
            raise ValueError('ambiguity_only requires unresolved ambiguity without corrected ranges or a demonstrated fault')
        for version in masters:
            r = clip.get(version)
            if not isinstance(r, dict) or set(r) != {'start', 'end'} or not all(_number(r[k]) for k in r):
                raise ValueError(f'{clip["id"]}: {version} needs numeric start/end')
            if r['start'] < 0 or r['end'] <= r['start']:
                raise ValueError(f'{clip["id"]}: {version} range must satisfy 0 <= start < end')
            if r['end'] - r['start'] > MAX_CLIP_SECONDS:
                raise ValueError(f'{clip["id"]}: {version} range exceeds {MAX_CLIP_SECONDS}s')
            if r['end'] > masters[version]['duration_seconds'] + 1e-6:
                raise ValueError(f'{clip["id"]}: {version} end {r["end"]} beyond master duration {masters[version]["duration_seconds"]}; refusing to clip silently')
        if clip.get('ambiguous'):
            alts = clip.get('alternatives')
            if not isinstance(alts, list) or len(alts) < 2 or len(set(alts)) != len(alts) or not all(isinstance(a, str) and a.strip() for a in alts):
                raise ValueError(f'{clip["id"]}: ambiguous clip needs >=2 distinct alternatives')
            _text(clip.get('question'), 'question')
        if 'demonstrated_fault' in clip:
            fault = clip['demonstrated_fault']
            _evidence(fault.get('evidence') if isinstance(fault, dict) else None)


def key_for(spec, original_sha, corrected_sha):
    return _digest({'original_sha256': original_sha, 'corrected_sha256': corrected_sha, 'clips': spec['clips']})[:16]


def _reuse(key_dir):
    receipt = key_dir / 'receipt.json'
    data = json.loads(receipt.read_text(encoding='utf-8'))
    for clip in data['clips']:
        for version in (v for v in VERSIONS if v in clip):
            v = clip[version]
            if not Path(v['path']).is_file() or sha(v['path']) != v['clip_sha256']:
                raise ValueError(f'existing clip changed or missing: {v["path"]}')
    return data, {'path': str(receipt), 'sha256': sha(receipt)}


def extract(spec, out_root=DEFAULT_ROOT):
    mode = spec.get('mode', 'comparison') if isinstance(spec, dict) else None
    if mode not in ('comparison', 'ambiguity_only'):
        raise ValueError('mode must be comparison or ambiguity_only')
    if mode == 'ambiguity_only' and 'corrected' in spec:
        raise ValueError('ambiguity_only cannot contain a corrected master')
    versions = ('original',) if mode == 'ambiguity_only' else VERSIONS
    masters = {v: _parent(spec.get(v), v) for v in versions}
    if mode == 'comparison' and (masters['original']['path'] == masters['corrected']['path'] or masters['original']['sha256'] == masters['corrected']['sha256']):
        raise ValueError('original and corrected masters are the same file/bytes; nothing to compare')
    _validate(spec, masters)
    root = Path(out_root).expanduser().resolve()
    key = key_for(spec, masters['original']['sha256'], masters.get('corrected', {}).get('sha256'))
    key_dir = root / key
    if re.search(r'\s', str(key_dir)):
        raise ValueError(f'clip directory must be a no-space path: {key_dir}')
    for m in masters.values():
        if Path(m['path']).is_relative_to(key_dir) or Path(m['path']).is_relative_to(root):
            raise ValueError('output directory would contain or alias a master; refusing')
    if (key_dir / 'receipt.json').is_file():
        data, receipt = _reuse(key_dir)
        return {'receipt': receipt, 'media': [c[v]['path'] for c in data['clips'] for v in versions], 'reused': True,
                'perceptual_assessment': 'not_assessed', 'clips': data['clips']}
    if key_dir.exists():
        raise ValueError(f'existing incomplete clip directory without receipt: {key_dir}')
    root.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.stage-', dir=root))
    try:
        records = []
        for clip in spec['clips']:
            record = {k: clip[k] for k in ('id', 'claim', 'listen_for') if k in clip}
            for k in ('expected', 'question', 'alternatives'):
                if k in clip:
                    record[k] = clip[k]
            record['decision_required'] = bool(clip.get('ambiguous'))
            record['repair_hold'] = bool(clip.get('ambiguous'))
            for version in versions:
                r = clip[version]
                name = f'{clip["id"]}-{version}.wav'
                tmp = stage / name
                _extract_clip(Path(masters[version]['path']), float(r['start']), float(r['end']), tmp)
                measured = _probe_duration(tmp)
                _full_decode(tmp)
                if abs(measured - (r['end'] - r['start'])) > DURATION_TOLERANCE:
                    raise ValueError(f'{name}: measured duration {measured:.3f}s != requested {r["end"] - r["start"]:.3f}s')
                label = version if version == 'corrected' else ('wrong' if 'demonstrated_fault' in clip else 'original')
                record[version] = {'label': label, 'path': str(key_dir / name), 'start': r['start'], 'end': r['end'],
                                   'measured_seconds': round(measured, 6), 'full_decode_ok': True, 'clip_sha256': sha(tmp),
                                   'parent_path': masters[version]['path'], 'parent_sha256': masters[version]['sha256']}
            if 'demonstrated_fault' in clip:
                record['demonstrated_fault'] = clip['demonstrated_fault']
            records.append(record)
        for version, m in masters.items():
            if sha(m['path']) != m['sha256']:
                raise ValueError(f'{version} master changed during extraction')
        version_line = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0]
        receipt = {'kind': 'review_clips', 'key': key, 'mode': mode, 'original_master': masters['original'], 'corrected_master': masters.get('corrected'),
                   'clips': records, 'method': 'ffmpeg decode-side seek (-ss after -i), pcm_s16le, no filters/normalization/tempo',
                   'ffmpeg': version_line, 'perceptual_assessment': 'not_assessed',
                   'note': 'Clips are for human/model listening; this tool makes no perceptual judgement.'}
        with open(stage / 'receipt.json', 'w', encoding='utf-8') as f:
            json.dump(receipt, f, ensure_ascii=False, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(stage, key_dir)  # atomic publish of the complete set
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    path = key_dir / 'receipt.json'
    return {'receipt': {'path': str(path), 'sha256': sha(path)}, 'media': [c[v]['path'] for c in records for v in versions],
            'reused': False, 'perceptual_assessment': 'not_assessed', 'clips': records}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--spec', required=True, help='JSON: {original:{path,sha256?}, corrected:{path,sha256?}, clips:[...]}')
    p.add_argument('--out-root', default=str(DEFAULT_ROOT))
    a = p.parse_args(argv)
    try:
        r = extract(json.loads(Path(a.spec).read_text(encoding='utf-8')), a.out_root)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        print(json.dumps({'error': str(error)}))
        return 2
    summary = [{'id': c['id'], 'original_label': c['original']['label'], 'listen_for': c['listen_for'],
                'decision_required': c['decision_required']} for c in r['clips']]
    print(json.dumps({'receipt': r['receipt'], 'reused': r['reused'], 'perceptual_assessment': 'not_assessed',
                      'clips': summary, 'media': r['media']}, ensure_ascii=False))
    for m in r['media']:
        print('MEDIA:' + m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
