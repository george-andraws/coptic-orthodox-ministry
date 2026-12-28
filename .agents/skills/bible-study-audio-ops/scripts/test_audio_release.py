"""Exercise current release controls separately from the archived v1/v2 fixtures."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audio_skill_contract as contract


class ReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve() / 'skill'
        shutil.copytree(contract.ROOT, self.root, ignore=shutil.ignore_patterns('__pycache__'))
        self.ledger = self.root / 'references/conservation-revisions.json'
        self.release = json.loads(self.ledger.read_bytes())
        contract.verify_portable(self.root)

    def test_history_unavailable_never_grants_full_coverage(self) -> None:
        with patch.object(contract, 'HISTORICAL_ROOT', self.root / 'missing'):
            result = contract.verify_portable(self.root)
            self.assertFalse(result['historical_verified'])
            self.assertFalse(result['promotion_approved'])
            with self.assertRaises(FileNotFoundError):
                contract.verify_coverage(self.root)

    def test_version_and_cast_cannot_be_reapproved_by_rehash(self) -> None:
        for name, original, replacement in [
            ('SKILL.md', 'version: 1.0.54', 'version: 1.0.53'),
            ('references/operating-rules.md', 'Google / Sulafat', 'unapproved narrator'),
            ('scripts/audio_skill_contract.py', 'promotion_approved=False', 'promotion_approved=True'),
        ]:
            with self.subTest(name=name):
                path = self.root / name
                before = path.read_text()
                self.assertIn(original, before)
                path.write_text(before.replace(original, replacement))
                with self.assertRaisesRegex(ValueError, 'drift'):
                    contract.verify_portable(self.root)
                altered = json.loads(self.ledger.read_bytes())
                altered['current_files'][name] = contract._digest(path.read_bytes())
                self.ledger.write_text(json.dumps(altered))
                with self.assertRaisesRegex(ValueError, 'authorization'):
                    contract.verify_portable(self.root)
                path.write_text(before)
                self.ledger.write_bytes((contract.ROOT / self.ledger.relative_to(self.root)).read_bytes())

    def test_diagnosis_exception_is_exact(self) -> None:
        path = self.root / 'references/workflow-diagnosis.md'
        path.write_text(path.read_text().replace('Do not assume that', 'Assume that'))
        with self.assertRaisesRegex(ValueError, 'A285-A313'):
            contract.verify_portable(self.root)

    def test_unknown_and_missing_files(self) -> None:
        extra = self.root / 'extra.md'
        extra.touch()
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            contract.verify_portable(self.root)
        extra.unlink()
        (self.root / 'references/review-recovery.md').unlink()
        with self.assertRaises(FileNotFoundError):
            contract.verify_portable(self.root)

    def test_only_reviewed_files_differ_from_published_snapshot(self) -> None:
        expected = {'SKILL.md', 'scripts/audio_skill_contract.py',
                    'scripts/test_conservation_revisions.py', 'scripts/test_conservation_successor.py',
                    'references/routing-contract.json', 'references/audio-only-review.md',
                    'references/workflow-storage.md', 'references/workflow-diagnosis.md',
                    'references/workflow-delivery.md'}
        published = self.release['published_files']
        self.assertEqual(expected, {name for name, digest in published.items()
                                    if contract._digest((self.root / name).read_bytes()) != digest})

    def test_required_continuations(self) -> None:
        groups = json.loads((self.root / 'references/routing-contract.json').read_bytes())['groups']
        for group in ('baseline', 'audio_only'):
            self.assertTrue({'references/operating-rules.md',
                             'references/provider-and-caption-rules.md'} <= set(groups[group]))
        self.assertTrue({'references/review-recovery.md',
                         'references/review-alignment.md'} <= set(groups['audio_only']))
