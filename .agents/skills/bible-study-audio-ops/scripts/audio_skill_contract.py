"""Offline additive load-set planner and lossless coverage checker. Never runs production."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def route(manifest, contract):
    allowed = {'operation','source_shape','providers','flags','mix_policy','bed_path','producer_count','authorizations'}
    if not isinstance(manifest, dict) or set(manifest) - {'review_scope'} != allowed:
        raise ValueError('Missing or unknown routing fields; investigate before production')
    scope = manifest.get('review_scope', 'content_plus_audio')  # absent = unchanged legacy route
    if not isinstance(scope, str) or scope not in contract['review_scopes']:
        raise ValueError('review_scope must be audio_only or content_plus_audio')
    op, shape = manifest['operation'], manifest['source_shape']
    if not isinstance(op, str) or op not in contract['operations']:
        raise ValueError('Unknown, absent, or conflicting operation')
    if not isinstance(shape, str) or shape not in contract['source_shapes']:
        raise ValueError('Unsupported source shape; no generic heuristic route')
    flags, providers, auth = manifest['flags'], manifest['providers'], manifest['authorizations']
    if not isinstance(flags, list) or not isinstance(providers, list) or not isinstance(auth, dict):
        raise ValueError('Routing collections must have declared types')
    for values, table in [(flags, contract['flags']), (providers, contract['providers'])]:
        if any(not isinstance(x, str) or x not in table for x in values) or len(set(values)) != len(values):
            raise ValueError('Unknown or duplicate flags/providers')
    auth_keys = {'regenerate','repair','remix','publish','fallback','parallel'}
    if set(auth) - auth_keys or any(type(v) is not bool for v in auth.values()):
        raise ValueError('Unknown or non-boolean authorization')
    mix = manifest['mix_policy']
    bed = manifest['bed_path']
    if mix not in ('dry','approved_bed','custom_music') or not isinstance(bed, str):
        raise ValueError('Explicit mix policy required')
    if (mix == 'dry' and bed) or (mix != 'dry' and not bed):
        raise ValueError('Bed and mix policy conflict')
    count = manifest['producer_count']
    if type(count) is not int or count < 1 or (count > 1 and auth.get('parallel') is not True):
        raise ValueError('Parallel production requires explicit isolated-run authorization')
    required_auth = []
    if op in contract['authorization_modes']:
        required_auth.append(contract['authorization_modes'][op])
    required_auth += [contract['authorization_flags'][f] for f in flags if f in contract['authorization_flags']]
    if any(auth.get(key) is not True for key in required_auth):
        raise ValueError('Requested side-effect branch is not authorized')
    if 'provider_fallback' in flags and providers != ['openai-api']:
        raise ValueError('Only the existing explicit OpenAI fallback is described; investigate other fallback capabilities')
    if op == 'vtt_only' and ('provider_fallback' in flags or 'custom_music' in flags):
        raise ValueError('VTT-only cannot request fallback synthesis or remix')
    if scope == 'audio_only':
        # Frozen approved source/cast: lean self-contained gate reference replaces the
        # content-design baseline; stage/provider/bed/batch branches stay additive.
        profile = contract['audio_only_profile']
        if op not in profile['operations']:
            raise ValueError(f'audio_only supports {sorted(profile["operations"])}; use content_plus_audio for {op}')
        if op == 'vtt_only' and providers:
            raise ValueError('Audio-only VTT review cannot load a synthesis provider')
        groups = set(profile['baseline']) | set(profile['operations'][op])
        for value in flags:
            groups.update(profile['flag_overrides'].get(value, contract['flags'][value]))
    else:
        groups = set(contract['baseline']) | set(contract['operations'][op]) | set(contract['source_shapes'][shape])
        for value in flags:
            groups.update(contract['flags'][value])
    for provider in providers:
        groups.update(contract['providers'][provider])
    if bed:
        groups.add('music')
    if count > 1:
        groups.add('batch_resume')
    refs = sorted(set().union(*(set(contract['groups'][g]) for g in groups)))
    return {'groups': sorted(groups), 'required_references': refs, 'production_approved': False,
            'limitation': 'Computed loads only; agent must inspect source semantics, approvals, reference-load evidence, and tested generator capabilities.'}


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def _identity(value):
    return _digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def _archive_root(data):
    return Path(data['original_path']).parent


SUCCESSOR_REVISION = 'audio-20261105-v2'
# The release packet externally authenticates this verifier (the trust root).
# Exclude only its own new digest from this pin to avoid a self-hash cycle.
SUCCESSOR_DELTA_ID = '847e309de33ce852bf94e68ce282786476262f6d0a8705074ea26f46bb6223c0'
PREDECESSOR_SHA256 = 'e67041e5530bc8dbd3540a33c8cf40b47e5f21b95311d351292ac6eb89696c8a'
PREVIOUS_MOVES_SHA256 = '7bc02467a8e652e192f910a7c5262b6637aa3c20a2e2350d9baa2f5f00f5e903'


def _successor_projection(deltas):
    return {rel: {k: v for k, v in row.items()
                  if k != 'decision' and not (rel == 'scripts/audio_skill_contract.py' and k == 'to_sha256')}
            for rel, row in deltas.items()}


def _verify_successor(root, revision):
    previous_bytes = (root / 'references/conservation-revisions.previous.json').read_bytes()
    if _digest(previous_bytes) != PREDECESSOR_SHA256:
        raise ValueError('Successor predecessor archive changed')
    previous = json.loads(previous_bytes)
    for key in ('conservation_map_sha256', 'baseline_inventory', 'baseline_blocks',
                'block_revisions', 'support_revisions', 'frontmatter_revision'):
        if revision[key] != previous[key]:
            raise ValueError('Successor historical provenance changed: ' + key)
    deltas = revision['deltas']
    if _identity(_successor_projection(deltas)) != SUCCESSOR_DELTA_ID:
        raise ValueError('Successor exact delta authorization changed')
    expected = dict(previous['current_files'])
    for rel, row in deltas.items():
        if row['from_sha256'] != expected.get(rel):
            raise ValueError('Successor predecessor binding changed: ' + rel)
        allowed = ('parent_review_pending', 'parent_accepted') if row['requires_parent'] else ('qualified_candidate',)
        if row['decision'] not in allowed:
            raise ValueError('Invalid successor qualification: ' + rel)
        expected[rel] = row['to_sha256']
    if revision['current_files'] != expected:
        raise ValueError('Successor current inventory differs from exact deltas')
    _verify_moves(root)
    return sorted(rel for rel, row in deltas.items() if row['decision'] == 'parent_review_pending')


def _verify_moves(root):
    old_bytes = (root / 'references/core-policy-moves.previous.json').read_bytes()
    if _digest(old_bytes) != PREVIOUS_MOVES_SHA256:
        raise ValueError('Move-map historical archive changed')
    old = json.loads(old_bytes)
    current = json.loads((root / 'references/core-policy-moves.json').read_text())
    if current['active_revision']['previous_sha256'] != PREVIOUS_MOVES_SHA256:
        raise ValueError('Move-map predecessor binding changed')
    if len(current['records']) != len(old['records']):
        raise ValueError('Move-map record membership changed')
    base = Path(old['baseline_root'])
    for before, after in zip(old['records'], current['records']):
        if ({k:v for k,v in before.items() if k != 'destinations'} !=
                {k:v for k,v in after.items() if k != 'destinations'}):
            raise ValueError('Move-map historical source changed')
        source = before['source']; raw = (base / source['path']).read_bytes(); extent = source['extent']
        if (_digest(raw) != source['file_sha256'] or
                _digest(raw[extent['start_utf8_byte']:extent['end_utf8_byte_exclusive']]) != extent['sha256']):
            raise ValueError('Move-map source archive changed')
        if len(before['destinations']) != len(after['destinations']):
            raise ValueError('Move-map destination membership changed')
        for dest in after['destinations']:
            path = (root / dest['path']).resolve()
            if not path.is_relative_to(root):
                raise ValueError('Move-map destination escapes package')
            raw = path.read_bytes(); e = dest['extent']; a = e['start_utf8_byte']; b = e['end_utf8_byte_exclusive']
            if (type(a) is not int or type(b) is not int or not 0 <= a < b <= len(raw)
                    or _digest(raw) != dest['file_sha256'] or _digest(raw[a:b]) != e['sha256']
                    or e['start_line'] != raw[:a].count(b'\n') + 1
                    or e['end_line'] != raw[:b].count(b'\n') + (not raw[:b].endswith(b'\n'))):
                raise ValueError('Move-map active destination changed: ' + dest['path'])

    if len(old['concurrent_additions']) != len(current['concurrent_additions']):
        raise ValueError('Concurrent-addition membership changed')
    active_fields = {'destination_extent', 'destination_lines', 'destination_file_sha256',
                     'destination_text_sha256', 'active_relation'}
    for before, after in zip(old['concurrent_additions'], current['concurrent_additions']):
        if ({k:v for k,v in before.items() if k not in active_fields} !=
                {k:v for k,v in after.items() if k not in active_fields}):
            raise ValueError('Concurrent-addition historical source changed')
        source = Path(before['source_snapshot']).read_bytes(); a, b = before['source_extent']
        if (_digest(source) != before['source_file_sha256'] or
                _digest(source[a:b]) != before['source_text_sha256']):
            raise ValueError('Concurrent-addition source archive changed')
        path = (root / after['destination']).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Concurrent-addition destination escapes package')
        raw = path.read_bytes(); a, b = after['destination_extent']
        if (type(a) is not int or type(b) is not int or not 0 <= a < b <= len(raw)
                or _digest(raw) != after['destination_file_sha256']
                or _digest(raw[a:b]) != after['destination_text_sha256']
                or after['destination_lines'] != [raw[:a].count(b'\n') + 1,
                    raw[:b].count(b'\n') + (not raw[:b].endswith(b'\n'))]):
            raise ValueError('Concurrent-addition active destination changed')

def verify_historical(root=ROOT, require_qualified=True):
    """Authenticate history, explicit modern deltas, and a reviewed frozen package.

    The overlay is reviewed release input, not an auto-refreshable cache. Its
    current_files must be finalized by the owner after all package writers stop.
    Historical hashes and baseline provenance cannot be updated by the overlay.
    """
    root = Path(root).resolve()
    map_bytes = (root / 'references/conservation-map.json').read_bytes()
    if _digest(map_bytes) != '0eb48be0adc1848a22b26e08d256ea53d1956344d9f752cf3ec5ce9e9f80dd30':
        raise ValueError('Original conservation map changed')
    data = json.loads(map_bytes)
    revision = json.loads((root / 'references/conservation-revisions.json').read_text())
    successor = revision.get('revision') == SUCCESSOR_REVISION
    if (revision.get('schema_version') != (2 if successor else 1)
            or revision.get('revision') not in ('audio-20261104-v1', SUCCESSOR_REVISION)
            or revision.get('status') != 'finalized'):
        raise ValueError('Unknown or unfinalized conservation revision')
    holds = _verify_successor(root, revision) if successor else []
    if revision.get('conservation_map_sha256') != _digest(map_bytes):
        raise ValueError('Revision conservation map hash mismatch')
    baseline = revision['baseline_inventory']
    baseline_blocks = revision['baseline_blocks']
    if (_identity(baseline) != 'dddcb9b50b9b4ffdbb82a3348656f236ee94ae8426629c54cd6b0d4e843f0343'
            or _identity(baseline_blocks) != '7c60d6cabd056c31954936e5982b66d75c32f9c38283c2a68e60c06cf3ec3242'):
        raise ValueError('Frozen baseline provenance changed')
    archive = _archive_root(data)
    for rel, expected in data['original_support_hashes'].items():
        if not (archive / rel).is_file() or _digest((archive / rel).read_bytes()) != expected:
            raise ValueError('Original archive hash changed: ' + rel)
    lines = (archive / 'SKILL.md').read_text().splitlines(keepends=True)
    if len(lines) != data['original_line_count']:
        raise ValueError('Original archive line count changed')
    expected_revisions = {b['id']: {'original_sha256': b['sha256'], 'current_sha256': baseline_blocks[b['id']]}
                          for b in data['blocks'] if b['sha256'] != baseline_blocks[b['id']]}
    if revision['block_revisions'] != expected_revisions:
        raise ValueError('Unapproved block revision')
    expected_support = {rel: {'original_sha256': old, 'baseline_sha256': baseline[rel]}
                        for rel, old in data['original_support_hashes'].items()
                        if rel != 'SKILL.md' and not rel.endswith('.pyc') and baseline[rel] != old}
    if revision['support_revisions'] != expected_support:
        raise ValueError('Unapproved support revision')
    counts = Counter()
    for block in data['blocks']:
        content = (root / block['home']).read_text()
        if content.count(block['begin']) != 1 or content.count(block['end']) != 1:
            raise ValueError('Missing or duplicate conservation block markers')
        retained = content.split(block['begin'], 1)[1].split(block['end'], 1)[0]
        historical = ''.join(lines[block['original_start']-1:block['original_end']])
        if _digest(historical.encode()) != block['sha256']:
            raise ValueError('Original archive block hash changed')
        if _digest(retained.encode()) != baseline_blocks[block['id']]:
            raise ValueError('Original text not conserved or explicitly revised: ' + block['id'])
        counts.update(range(block['original_start'], block['original_end']+1))
    first, last = data['frontmatter_original_lines']
    metadata = revision['frontmatter_revision']
    if metadata != {'original_sha256': _digest(''.join(lines[first-1:last]).encode()),
                    'current_sha256': 'd0af9dad53bb8d25887916a488f5a94705d475235e85cccefae3a8abe232ea57'}:
        raise ValueError('Unapproved metadata revision')
    text = (root / 'SKILL.md').read_text()
    current_metadata = '---\n' + text.split('---\n', 2)[1] + '---\n'
    if not text.startswith('---\n') or _digest(current_metadata.encode()) != metadata['current_sha256']:
        raise ValueError('Current metadata revision changed')
    counts.update(range(first, last+1))
    missing = [i for i in range(1, len(lines)+1) if counts[i] == 0]
    duplicates = [i for i, n in counts.items() if n != 1]
    if missing or duplicates:
        raise ValueError(f'Conservation failure: missing={missing}, duplicates={duplicates}')
    contract = json.loads((root / 'references/routing-contract.json').read_text())
    for refs in contract['groups'].values():
        for rel in refs:
            path = (root / rel).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError('Missing required reference: ' + rel)
    # Ignore runtime bytecode only in the active package, never in the archive.
    current = {}
    for path in root.rglob('*'):
        if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        rel = path.relative_to(root).as_posix()
        if rel == 'references/conservation-revisions.json':
            continue
        if not path.resolve().is_relative_to(root):
            raise ValueError('Current file escapes package: ' + rel)
        current[rel] = _digest(path.read_bytes())
    if current != revision['current_files']:
        changed = sorted(k for k in current.keys() | revision['current_files'].keys()
                         if current.get(k) != revision['current_files'].get(k))
        raise ValueError('Unapproved current file drift: ' + ', '.join(changed))
    if holds and require_qualified:
        raise ValueError('Successor pending parent qualification: ' + ', '.join(holds))
    return {'conserved_lines': len(counts), 'blocks': len(data['blocks']),
            'missing_lines': missing, 'duplicate_lines': duplicates,
            'changed_original_support_files': [], 'archived_support_files': len(data['original_support_hashes']),
            'revision': revision['revision'], 'structural_valid': True,
            'parent_qualification_pending': holds, 'promotion_approved': False}


HISTORICAL_ROOT = Path.home() / '.hermes/audio_cache/narration-skill-qualified-20261105/candidate'
RELEASE_PIN = '83d9badc464502ce131691e897188dfeee5c727d8bdcfd56331611a390e5968e'
DIAGNOSIS = '9f1495b1ea51cc2924b634a383c7a68b6d68c851968c95a1a95da18d45085e15'


def release_digest(path: Path, relative: str) -> str:
    raw = path.read_bytes()
    if relative == 'scripts/audio_skill_contract.py':
        # A verifier cannot include its own release digest in the pinned bytes.
        assignment = f"RELEASE_PIN = '{RELEASE_PIN}'".encode()
        if raw.count(assignment) != 1:
            raise ValueError('Release pin changed')
        raw = raw.replace(assignment, b"RELEASE_PIN = 'PENDING'")
    return _digest(raw)


def verify_portable(root: Path = ROOT) -> dict:
    """Check installed policy and content independently of the owner's archives."""
    root = root.resolve()
    ledger = 'references/conservation-revisions.json'
    raw = (root / ledger).read_bytes()
    if _digest(raw) != RELEASE_PIN:
        raise ValueError('Release authorization changed')
    release = json.loads(raw)
    prior = json.loads((root / 'references/conservation-revisions.v2.json').read_bytes())
    mapping = json.loads((root / 'references/conservation-map.json').read_bytes())
    for block in mapping['blocks']:
        relative = block['home']
        if relative not in release['current_files']:
            raise ValueError('Unknown conservation destination')
        content = (root / relative).read_text()
        start, end = block['begin'], block['end']
        if content.count(start) != 1 or content.count(end) != 1:
            raise ValueError('Missing or duplicate conservation block markers')
        retained = content.split(start, 1)[1].split(end, 1)[0]
        expected = prior['baseline_blocks'][block['id']]
        if block['id'] == 'A285-A313':
            expected = DIAGNOSIS
        if _digest(retained.encode()) != expected:
            raise ValueError('Original text not conserved: ' + block['id'])

    for path in root.rglob('*'):
        if path.is_symlink():
            raise ValueError(f'Unexpected link: {path}')
        if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        relative = path.relative_to(root).as_posix()
        if relative != ledger and relative not in release['current_files']:
            raise ValueError('Unexpected release file: ' + relative)
    for relative, expected in release['current_files'].items():
        if release_digest(root / relative, relative) != expected:
            raise ValueError('Unapproved current file drift: ' + relative)
    groups = json.loads((root / 'references/routing-contract.json').read_bytes())['groups']
    for paths in groups.values():
        for relative in paths:
            if relative not in release['current_files']:
                raise ValueError('Untracked route: ' + relative)
    return dict(revision=release['revision'], structural_valid=True,
                historical_verified=False, promotion_approved=False)


def verify_coverage(root: Path = ROOT, require_qualified: bool = True) -> dict:
    root = root.resolve()
    current = verify_portable(root)
    ledger = 'references/conservation-revisions.json'
    if (HISTORICAL_ROOT / ledger).read_bytes() != (root / 'references/conservation-revisions.v2.json').read_bytes():
        raise ValueError('Historical release identity changed')
    history = verify_historical(HISTORICAL_ROOT, require_qualified)
    return {**history, **current, 'historical_revision': history['revision'],
            'historical_verified': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--manifest', type=Path)
    mode.add_argument('--coverage', action='store_true')
    mode.add_argument('--provenance', action='store_true', help='Inspect structure and exact pending deltas; never grants promotion')
    mode.add_argument('--portable', action='store_true', help='Verify the installed release without historical archives')
    args = parser.parse_args()
    try:
        if args.portable:
            result = verify_portable()
        elif args.coverage or args.provenance:
            result = verify_coverage(require_qualified=not args.provenance)
        elif args.manifest:
            result = route(json.loads(args.manifest.read_text()), json.loads((ROOT/'references/routing-contract.json').read_text()))
        else:
            parser.error('Choose --coverage or --manifest; no production command exists')
        print(json.dumps(result,indent=2))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f'BLOCKED: {exc}\n')


if __name__ == '__main__':
    main()
