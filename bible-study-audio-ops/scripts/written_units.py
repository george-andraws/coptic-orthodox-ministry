#!/usr/bin/env python3
"""Single shared written view for reviewed VTT builds and checks.

Default: exactly ``make_narration_vtt.extract_written_units``. Opt-in only:
a production manifest may list ``written_unit_exclusions`` for unspoken
headings. Each entry binds session, frontmatter-independent source body SHA,
exact unit index/kind/text and a reason. A heading whose normalized tokens are
absent from that session's staged segments may be excluded. A heading phrase
also spoken elsewhere may be excluded only when its own source position is
proven unspoken: the whole last sentence of the preceding unit and the whole
first sentence of the following unit (both non-heading, >= MIN_ANCHOR_TOKENS)
each occur exactly once in staging (written tokens, or the installed spoken
Scripture-reference form), in order, with zero staged tokens between them, and
the ordered SequenceMatcher map of the whole written view places both anchors
in those spans with >= ALIGN_MIN coverage on each side. No nearest-passage
search. Every other unit is kept exactly and in order. No implicit drops, no
prose exclusions.
"""
from __future__ import annotations
import argparse
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

import make_narration_vtt as vt

FIELD = 'written_unit_exclusions'
KEYS = frozenset(('session', 'source_body_sha256', 'source_unit_index', 'kind', 'text', 'reason'))


def source_body(markdown: str) -> str:
    """The exact body the builder parses: same frontmatter split, separator dropped."""
    if markdown.startswith('---\n') and '\n---\n' in markdown:
        return markdown.split('\n---\n', 1)[1]
    return markdown


def source_body_sha256(markdown: str) -> str:
    return hashlib.sha256(source_body(markdown).encode('utf-8')).hexdigest()


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def parse_exclusions(manifest: dict) -> list[dict]:
    """Validate every entry (all sessions), fail closed on anything unexpected."""
    if FIELD not in manifest:
        return []
    entries = manifest[FIELD]
    if not isinstance(entries, list):
        raise ValueError(f'{FIELD} must be a list')
    sessions = {s.get('session') for s in manifest.get('sessions', []) if isinstance(s, dict)}
    seen = set()
    for e in entries:
        if not isinstance(e, dict) or set(e) != KEYS:
            raise ValueError(f'{FIELD} entry must have exactly keys {sorted(KEYS)}')
        if not _int(e['session']) or e['session'] not in sessions:
            raise ValueError(f'{FIELD} entry names unknown session {e["session"]!r}')
        if not isinstance(e['source_body_sha256'], str) or not re.fullmatch('[0-9a-f]{64}', e['source_body_sha256']):
            raise ValueError(f'{FIELD} entry needs a lowercase hex source_body_sha256')
        if not _int(e['source_unit_index']) or e['source_unit_index'] < 0:
            raise ValueError(f'{FIELD} entry needs a nonnegative integer source_unit_index')
        if e['kind'] != 'heading':
            raise ValueError(f"{FIELD} permits only kind 'heading', not {e['kind']!r}")
        if not isinstance(e['text'], str) or not vt.tokens(e['text']):
            raise ValueError(f'{FIELD} entry needs nonempty heading text')
        if not isinstance(e['reason'], str) or not e['reason'].strip():
            raise ValueError(f'{FIELD} entry needs a reason')
        key = (e['session'], e['source_unit_index'])
        if key in seen:
            raise ValueError(f'duplicate {FIELD} entry for session/index {key}')
        seen.add(key)
    return entries


def _contains(stream: list[str], needle: list[str]) -> bool:
    return any(all(vt.equivalent(a, b) for a, b in zip(stream[i:i + len(needle)], needle))
               for i in range(len(stream) - len(needle) + 1))


def _find_all(stream: list[str], needle: list[str]) -> list[int]:
    return [i for i in range(len(stream) - len(needle) + 1)
            if all(vt.equivalent(a, b) for a, b in zip(stream[i:i + len(needle)], needle))]


# Anchored exception for a heading phrase that is also spoken elsewhere in the
# prose. It never searches for a "nearby" passage: the heading's own source
# position must be proven unspoken from the exact whole adjacent sentences.
MIN_ANCHOR_TOKENS = 8


def _canon(token: str) -> str:
    for pair in vt.EQUIVALENT:
        if token in pair:
            return min(pair)
    return token


def _anchor_variants(sentence: str) -> list[tuple[str, list[str]]]:
    """Exact written tokens, plus the installed spoken Scripture-reference form if it differs."""
    variants = [('written', vt.tokens(sentence))]
    try:
        from spoken_refs_and_debreath import unsay_scripture_colons
    except ImportError:  # no reviewed normalizer: written form only (fail closed on spoken drift)
        return variants
    spoken = vt.tokens(unsay_scripture_colons(sentence))
    if spoken != variants[0][1]:
        variants.append(('spoken_scripture_reference', spoken))
    return variants


def _locate_anchor(role: str, unit_index: int, sentence: str, staged: list[str]) -> dict:
    variants = _anchor_variants(sentence)
    if len(variants[0][1]) < MIN_ANCHOR_TOKENS:
        raise ValueError(f'{role} anchor sentence has fewer than {MIN_ANCHOR_TOKENS} tokens: {sentence!r}')
    hits = sorted({(start, start + len(toks), name) for name, toks in variants for start in _find_all(staged, toks)})
    spans = {(a, b) for a, b, _ in hits}
    if len(spans) != 1:
        state = 'not found' if not spans else f'ambiguous ({len(spans)} staged spans)'
        raise ValueError(f'{role} anchor sentence {state}: {sentence!r}')
    start, end, name = hits[0]
    return {'source_unit_index': unit_index, 'sentence': sentence, 'variant': name,
            'tokens': end - start, 'staged_token_span': [start, end]}


def _anchored_evidence(units, kept_tokens_before, kept_tokens, staged, staged_canon, entry) -> dict:
    """Prove the heading's own source position is unspoken in ordered staging, or raise."""
    i = entry['source_unit_index']
    heading = vt.tokens(entry['text'])
    try:
        if i == 0 or i + 1 >= len(units):
            raise ValueError('anchor missing: heading has no preceding/following source unit')
        prev_u, next_u = units[i - 1], units[i + 1]
        if prev_u['kind'] == 'heading' or next_u['kind'] == 'heading' or not prev_u['sentences'] or not next_u['sentences']:
            raise ValueError('anchor neighbors must both be substantive non-heading source units')
        prev = _locate_anchor('previous', i - 1, prev_u['sentences'][-1], staged)
        nxt = _locate_anchor('next', i + 1, next_u['sentences'][0], staged)
        p_end, n_start = prev['staged_token_span'][1], nxt['staged_token_span'][0]
        if p_end > n_start:
            raise ValueError('anchor order: previous anchor is staged after the next anchor')
        gap = staged[p_end:n_start]
        if gap and _contains(gap, heading):
            raise ValueError('the heading is spoken between its anchors')
        if gap:
            raise ValueError(f'anchors are not contiguous: {len(gap)} staged tokens between them')
        # Whole ordered written-view mapping must agree: anchor tokens map only into their
        # unique spans and each side of the boundary maps to its own side of staging.
        matcher = difflib.SequenceMatcher(None, [_canon(t) for t in kept_tokens], staged_canon, autojunk=False)
        mapping = {a + k: b + k for a, b, n in matcher.get_matching_blocks() for k in range(n)}
        boundary = kept_tokens_before
        for anchor, lo, hi in ((prev, boundary - len(vt.tokens(prev['sentence'])), boundary),
                               (nxt, boundary, boundary + len(vt.tokens(nxt['sentence'])))):
            mapped = [mapping[k] for k in range(lo, hi) if k in mapping]
            a, b = anchor['staged_token_span']
            if len(mapped) < vt.ALIGN_MIN * (hi - lo) or any(not a <= m < b for m in mapped):
                raise ValueError('ordered written-view mapping does not place the anchor at its unique staged span')
        before = sum(1 for k in range(boundary) if mapping.get(k, n_start) < n_start)
        after = sum(1 for k in range(boundary, len(kept_tokens)) if mapping.get(k, -1) >= n_start)
        cover = (before / boundary if boundary else 1.0,
                 after / (len(kept_tokens) - boundary) if len(kept_tokens) > boundary else 1.0)
        if min(cover) < vt.ALIGN_MIN:
            raise ValueError(f'ordered written-view mapping coverage {min(cover):.3f} < {vt.ALIGN_MIN:.2f} around the boundary')
    except ValueError as error:
        raise ValueError(f'heading {entry["text"]!r} is present in staging and its source position is not proven '
                         f'unspoken; it must be cued, not excluded: {error}') from None
    return {'source_unit_index': i, 'text': entry['text'], 'method': 'anchored_source_position',
            'previous_anchor': prev, 'next_anchor': nxt, 'staged_boundary_token': n_start,
            'heading_occurrences_elsewhere_in_staging': len(_find_all(staged, heading)),
            'written_view_order_coverage': {'before': round(cover[0], 4), 'after': round(cover[1], 4)}}


def build_view_with_evidence(markdown: str, manifest: dict, generation_status: dict, session: int):
    """Return (kept units, applied exclusions sorted by source index, per-exclusion evidence)."""
    units = vt.extract_written_units(markdown)
    chosen = [e for e in parse_exclusions(manifest) if e['session'] == session]
    if not chosen:
        return units, [], []
    body_sha = source_body_sha256(markdown)
    if any(e['source_body_sha256'] != body_sha for e in chosen):
        raise ValueError(f'source body drift: {FIELD} bound to a different source body')
    staged = [t for s in vt.manifest_session_plan(manifest, generation_status, session) for t in vt.tokens(s['text'])]
    chosen = sorted(chosen, key=lambda e: e['source_unit_index'])
    anchored = []
    for e in chosen:
        i = e['source_unit_index']
        if i >= len(units):
            raise ValueError(f'source_unit_index {i} out of range ({len(units)} units)')
        if units[i]['kind'] != 'heading':
            raise ValueError(f"source_unit_index {i} is {units[i]['kind']}, not a heading")
        if units[i]['text'] != e['text']:
            raise ValueError(f'source_unit_index {i} text mismatch: {units[i]["text"]!r} != {e["text"]!r}')
        if _contains(staged, vt.tokens(e['text'])):
            anchored.append(e)
    drop = {e['source_unit_index'] for e in chosen}
    kept = [u for i, u in enumerate(units) if i not in drop]
    if not kept:
        raise ValueError('written view would be empty')
    unit_tokens = [vt.tokens(' '.join(u['sentences'])) for u in units]
    kept_tokens = [t for i, toks in enumerate(unit_tokens) if i not in drop for t in toks]
    staged_canon = [_canon(t) for t in staged]
    evidence = {}
    for e in anchored:
        i = e['source_unit_index']
        before = sum(len(toks) for k, toks in enumerate(unit_tokens[:i]) if k not in drop)
        evidence[i] = _anchored_evidence(units, before, kept_tokens, staged, staged_canon, e)
    report = [evidence.get(e['source_unit_index'], {'source_unit_index': e['source_unit_index'], 'text': e['text'],
                                                      'method': 'absent_from_staging'}) for e in chosen]
    return kept, [dict(e) for e in chosen], report


def build_view(markdown: str, manifest: dict, generation_status: dict, session: int) -> tuple[list[dict], list[dict]]:
    """Return (kept units, applied exclusions sorted by source index)."""
    kept, applied, _evidence = build_view_with_evidence(markdown, manifest, generation_status, session)
    return kept, applied


def expected_sentences(units: list[dict]) -> list[str]:
    return [s for u in units for s in u['sentences']]


def view_with_evidence_for_paths(source, manifest_path, generation_status_path, session):
    return build_view_with_evidence(Path(source).read_text(encoding='utf-8'),
                                    json.loads(Path(manifest_path).read_text(encoding='utf-8')),
                                    json.loads(Path(generation_status_path).read_text(encoding='utf-8')), int(session))


def view_for_paths(source, manifest_path, generation_status_path, session):
    kept, applied, _evidence = view_with_evidence_for_paths(source, manifest_path, generation_status_path, session)
    return kept, applied


def main(argv=None):
    p = argparse.ArgumentParser(description='Inspect the shared written view (read-only).')
    p.add_argument('--source', required=True)
    p.add_argument('--manifest'); p.add_argument('--generation-status'); p.add_argument('--session', type=int)
    p.add_argument('--vtt', help='also require cue texts to equal the view sentences in order')
    a = p.parse_args(argv)
    text = Path(a.source).read_text(encoding='utf-8')
    units = vt.extract_written_units(text)
    out = {'source_body_sha256': source_body_sha256(text),
           'headings': [{'source_unit_index': i, 'text': u['text']} for i, u in enumerate(units) if u['kind'] == 'heading']}
    try:
        if a.manifest or a.generation_status or a.session is not None:
            if not (a.manifest and a.generation_status and a.session is not None):
                p.error('--manifest, --generation-status and --session go together')
            units, applied, evidence = view_with_evidence_for_paths(a.source, a.manifest, a.generation_status, a.session)
            sentences = expected_sentences(units)
            out.update({FIELD: applied, 'exclusion_evidence': evidence, 'expected_sentences': len(sentences),
                        'expected_sentences_sha256': hashlib.sha256(json.dumps(sentences, ensure_ascii=False).encode()).hexdigest()})
            if a.vtt:
                cues = [c['text'] for c in vt.parse_vtt(Path(a.vtt).read_text(encoding='utf-8'))]
                out['vtt_cue_text_match'] = cues == sentences
                if cues != sentences:
                    raise ValueError('VTT cue text does not match the written view in order')
        elif a.vtt:
            p.error('--vtt requires --manifest, --generation-status and --session')
    except ValueError as error:
        print(json.dumps({**out, 'error': str(error)}, ensure_ascii=False)); return 2
    print(json.dumps(out, ensure_ascii=False)); return 0


if __name__ == '__main__':
    sys.exit(main())
