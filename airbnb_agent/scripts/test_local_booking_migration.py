"""Exact-target offline qualification. The fixture fence is NOT native OS proof."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from code_only_release import read_app
from code_only_transaction import ReleaseError, digest, file_state, json_bytes, replace
from code_only_runtime import PRIVATE_BACKUP_DIRECTORY, backup_directory, verify_backup_receipt
from local_booking_migration import (
    CALENDAR_TARGET, LocalBookingArtifacts, LocalBookingBinding, LocalBookingRuntime, SERVING, SERVING_TAG, TARGET,
)
from migration_rehearsal_runtime import RehearsalRuntime
from migration_release import SQLiteMigrationState
from rehearse_code_only_release import verify_sandbox
from test_migration_release import ProcessWriterFence, SYNTHETIC_RECORDS, records, seed_sources


ROOT = Path(__file__).resolve().parents[2]
BASE_SOURCE = "df10f09cfde26e081f7cce156f10b4b275bd594b"
WRITERS = {"web": "fixture-web", "scheduled_payments": "fixture-job", "manual_and_external": "fixture-operator"}
DESTINATION = "release/fixture-local-booking-32673"
HOST_SCRATCH = None


class FixtureFence(ProcessWriterFence):
    def __init__(self, root, app):
        super().__init__(root, app / 'db.sqlite3')
        self.journal = app / '.mladis-code-only/pending.json'
        self.app = app

    def validate_local_binding(self, app, checksum):
        if app != self.app or not checksum or not (app.parent / '.isolated-local-booking-fixture').is_file():
            raise ReleaseError('synthetic fence is forbidden outside the disposable fixture')


class FaultRuntime(LocalBookingRuntime):
    def __init__(self, artifacts, *, fail=None, crash=None):
        super().__init__(artifacts, sys.executable)
        self.fail, self.crash = fail, crash

    def checkpoint(self, label):
        super().checkpoint(label)
        if self.fail == 'identity-drift' and label == 'before-readiness-record':
            path = self.app / '.mladis-release-identity.json'
            identity = json.loads(path.read_bytes())
            identity['external_drift'] = True
            replace(path, json_bytes(identity), 0o600)
        if self.crash == label:
            os._exit(85)
        if self.fail == label:
            raise ReleaseError('injected local checkpoint failure')

    def health(self, side):
        if self.fail == 'private-health':
            raise ReleaseError('injected private readiness failure')
        super().health(side)


def git(root, *arguments):
    result = subprocess.run(['git', '-C', str(root), *arguments], capture_output=True, check=True,
                            env={**os.environ, 'GIT_AUTHOR_NAME': 'Synthetic fixture', 'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
                                 'GIT_COMMITTER_NAME': 'Synthetic fixture', 'GIT_COMMITTER_EMAIL': 'fixture@example.invalid'})
    return result.stdout


class LocalBookingMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory(prefix='mladis-local-binding-', dir=HOST_SCRATCH)
        cls.workspace_path = Path(cls.workspace.name).resolve()
        cls.template_root = cls.workspace_path / 'baseline'
        cls.template_root.mkdir()
        app = cls.template_root / 'airbnb_agent'
        base_files = {name.removeprefix('airbnb_agent/'): value for name, value in read_app(ROOT, BASE_SOURCE).items()}
        seed_sources('base', app, type('Artifacts', (), {'files': {'base': base_files}}))
        old = RehearsalRuntime(cls.template_root, app, '')
        old.spawn('seed')
        old.spawn('seed-records', code=SYNTHETIC_RECORDS)
        cls.target_files = {name.removeprefix('airbnb_agent/'): value for name, value in read_app(ROOT, TARGET).items()}
        seed_sources('target', app, type('Artifacts', (), {'files': {'target': cls.target_files}}))

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def setUp(self):
        self.fixture = tempfile.TemporaryDirectory(prefix='case-', dir=self.workspace_path)
        self.addCleanup(self.fixture.cleanup)
        self.root = Path(self.fixture.name)
        self.app = self.root / 'airbnb_agent'
        shutil.copytree(self.template_root / 'airbnb_agent', self.app)
        (self.root / '.isolated-local-booking-fixture').touch()
        (self.root / '.gitignore').write_text('**/__pycache__/\n**/db.sqlite3\n**/.env\n**/media/\n**/staticfiles/\n**/.mladis-code-only/\n**/.mladis-release-identity.json\n.mladis-release-backups/\n*.lock\nretained-fence.json\n*.fixture\n.isolated-local-booking-fixture\n')
        (self.root / 'owner-notes.txt').write_text('original\n')
        (self.root / 'owner-staged.txt').write_text('original\n')
        git(self.root, 'init', '-q')
        git(self.root, 'add', '.')
        git(self.root, 'commit', '-qm', 'Synthetic staged-source fixture')
        (self.root / 'owner-notes.txt').write_text('preserved unstaged owner edit\n')
        (self.root / 'owner-staged.txt').write_text('preserved staged owner edit\n')
        git(self.root, 'add', 'owner-staged.txt')
        (self.root / 'owner-untracked.txt').write_text('preserved untracked owner content\n')
        (self.app / 'scripts/test_signin_contracts.sh').write_text('# owner-only synthetic test helper\n')
        (self.app / 'bookings/services.py').chmod(0o600)
        (self.app / '.env').write_text('# synthetic; no credentials\n')
        (self.app / '.env').chmod(0o600)
        (self.app / 'media').mkdir()
        (self.app / 'media/preserve.txt').write_text('legitimate media\n')
        self.identity = self.app / '.mladis-release-identity.json'
        replace(self.identity, json_bytes({'release': SERVING_TAG, 'commit_sha': SERVING, 'rollback_target': 'legacy-unchanged'}), 0o600)
        self.artifacts = LocalBookingArtifacts(ROOT, self.app, DESTINATION, WRITERS)
        # Keep the private plan outside this fixture's checkout guard.
        self.plan_path = self.app / '.mladis-code-only/binding.json'
        self.plan_path.parent.mkdir(mode=0o700)
        self.artifacts.save(self.plan_path)
        self.plan_digest = digest(json_bytes(self.artifacts.plan))
        self.before = records(self.app / 'db.sqlite3')
        self.owner_snapshot = self.artifacts.plan['checkout']

    def binding(self, *, fail=None, crash=None, artifacts=None):
        artifacts = artifacts or self.artifacts
        fence = FixtureFence(self.root, self.app)
        runtime = FaultRuntime(artifacts, fail=fail, crash=crash)
        return LocalBookingBinding(artifacts, runtime, fence)

    def assert_private_ready(self):
        self.artifacts.verify()
        state = SQLiteMigrationState(self.app / 'db.sqlite3')
        self.assertEqual(state.schema(state.database_id()), '0034')
        self.assertEqual(json.loads(self.identity.read_bytes())['commit_sha'], SERVING)
        self.assertTrue((self.app / '.mladis-code-only/pending.json').exists())
        ready = json.loads((self.app / '.mladis-code-only/local-ready.json').read_bytes())
        self.assertEqual(ready['status'], 'PRIVATE_READY_SERVING_NOT_VERIFIED')
        self.assertEqual(ready['target_sha'], TARGET)
        self.assertTrue((self.root / 'retained-fence.json').is_file())
        self.assertFalse(json.loads((self.root / 'retained-fence.json').read_bytes())['verified'])

    def crash(self, checkpoint):
        result = subprocess.run([sys.executable, '-B', __file__, '--crash', str(self.root), str(self.plan_path), self.plan_digest, checkpoint],
                                capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 85, result.stderr.decode())
        self.assertTrue((self.app / '.mladis-code-only/pending.json').exists())

    def test_forward_actual_django_preserves_owner_work_modes_and_records(self):
        self.binding().run('forward')
        self.assert_private_ready()
        after = records(self.app / 'db.sqlite3')
        for table, rows in self.before.items():
            self.assertEqual([row[:-1] for row in after[table]] if table == 'bookinginquiry' else after[table], rows)
        self.assertEqual(file_state(self.app / 'bookings/services.py')[1], 0o600)

    def calendar_artifacts(self):
        files = {name.removeprefix('airbnb_agent/'): value for name, value in read_app(ROOT, CALENDAR_TARGET).items()}
        seed_sources('target', self.app, type('Artifacts', (), {'files': {'target': files}}))
        # Stage only the new reviewed test source; existing owner work remains unchanged.
        git(self.root, 'add', 'airbnb_agent/bookings/test_calendar_workspace.py')
        self.artifacts = LocalBookingArtifacts(ROOT, self.app, DESTINATION, WRITERS, source_sha=CALENDAR_TARGET)
        self.artifacts.save(self.plan_path)
        self.plan_digest = digest(json_bytes(self.artifacts.plan))
        return files

    def test_exact_calendar_target_migrates_and_retains_original_review_identity(self):
        files = self.calendar_artifacts()
        self.binding().run('forward')
        self.artifacts.verify()
        state = SQLiteMigrationState(self.app / 'db.sqlite3')
        self.assertEqual(state.schema(state.database_id()), '0034')
        ready = json.loads((self.app / '.mladis-code-only/local-ready.json').read_bytes())
        self.assertEqual(ready['target_sha'], CALENDAR_TARGET)
        self.assertEqual(ready['status'], 'PRIVATE_READY_SERVING_NOT_VERIFIED')
        restored = LocalBookingArtifacts.load(ROOT, self.app, self.plan_path, self.plan_digest)
        self.assertEqual(restored.plan['source_sha'], CALENDAR_TARGET)
        self.assertEqual(json.loads(self.identity.read_bytes())['commit_sha'], SERVING)
        self.assertTrue((self.app / '.mladis-code-only/pending.json').is_file())
        self.assertEqual(file_state(self.app / 'bookings/static/frontend/modern-dashboard/assets/app.js')[0],
                         digest(files['bookings/static/frontend/modern-dashboard/assets/app.js'][0]))

    def test_calendar_recovers_actual_controller_exit_without_restoring_newer_data(self):
        self.calendar_artifacts()
        self.crash('after-migration')
        writer = RehearsalRuntime(self.root, self.app, '')
        writer.spawn('post-migration-records', code=SYNTHETIC_RECORDS)
        newer = records(self.app / 'db.sqlite3')
        restored = LocalBookingArtifacts.load(ROOT, self.app, self.plan_path, self.plan_digest)
        self.binding(artifacts=restored).run('recover')
        self.assertEqual(records(self.app / 'db.sqlite3'), newer)
        ready = json.loads((self.app / '.mladis-code-only/local-ready.json').read_bytes())
        self.assertEqual(ready['target_sha'], CALENDAR_TARGET)
        self.assertEqual(json.loads(self.identity.read_bytes())['commit_sha'], SERVING)
        restored.verify()

    def test_unpinned_staged_target_is_rejected(self):
        with self.assertRaisesRegex(ReleaseError, 'exact supported staged-source revision'):
            LocalBookingArtifacts(ROOT, self.app, DESTINATION, WRITERS, source_sha='f' * 40)

    def test_capture_directory_rejects_malformed_nested_insecure_and_alias_paths(self):
        parent = self.root / PRIVATE_BACKUP_DIRECTORY
        parent.mkdir(mode=0o700)
        capture = parent / ('capture-' + 'a' * 32)
        capture.mkdir(mode=0o700)
        with backup_directory(self.app, capture / 'receipt.json') as (_, strict):
            self.assertTrue(strict)
        for invalid in (parent / 'capture-short', capture / ('capture-' + 'b' * 32)):
            invalid.mkdir(mode=0o700)
            with self.assertRaises(ReleaseError):
                with backup_directory(self.app, invalid / 'receipt.json'):
                    self.fail('unapproved backup capture was admitted')
        capture.chmod(0o755)
        with self.assertRaisesRegex(ReleaseError, 'mode 0700'):
            with backup_directory(self.app, capture / 'receipt.json'):
                self.fail('permissive capture was admitted')
        capture.chmod(0o700)
        alias = parent / ('capture-' + 'c' * 32)
        alias.symlink_to(capture, target_is_directory=True)
        with self.assertRaisesRegex(ReleaseError, 'nonsymlink'):
            with backup_directory(self.app, alias / 'receipt.json'):
                self.fail('aliased capture was admitted')

    def test_private_health_failure_retains_journal_and_recovers_without_database_restore(self):
        with self.assertRaisesRegex(ReleaseError, 'retain journal'):
            self.binding(fail='private-health').run('forward')
        # Simulate newer legitimate records; recovery must never restore the archive.
        writer = RehearsalRuntime(self.root, self.app, '')
        writer.spawn('post-migration-records', code=SYNTHETIC_RECORDS)
        newer = records(self.app / 'db.sqlite3')
        self.binding().run('recover')
        self.assert_private_ready()
        self.assertEqual(records(self.app / 'db.sqlite3'), newer)
        writer.spawn('post-migration-records', code=SYNTHETIC_RECORDS)
        self.assertGreater(len(records(self.app / 'db.sqlite3')['bookinginquiry']), len(newer['bookinginquiry']))

    def recover_crash(self, checkpoint):
        self.crash(checkpoint)
        restored = LocalBookingArtifacts.load(ROOT, self.app, self.plan_path, self.plan_digest)
        self.binding(artifacts=restored).run('recover')
        self.assert_private_ready()

    def test_fresh_process_recovery_before_migration(self):
        self.recover_crash('before-migration')

    def test_fresh_process_recovery_after_migration(self):
        self.recover_crash('after-migration')

    def test_fresh_process_recovery_after_private_readiness_commit(self):
        self.recover_crash('readiness-written')

    def test_unsafe_rollback_is_rejected_without_mutation(self):
        self.binding().run('forward')
        before = records(self.app / 'db.sqlite3')
        identity = self.identity.read_bytes()
        with self.assertRaisesRegex(ReleaseError, 'no schema-compatible rollback'):
            self.binding().run('rollback')
        self.assertEqual(self.identity.read_bytes(), identity)
        self.assertEqual(records(self.app / 'db.sqlite3'), before)

    def test_missing_native_qualification_is_rejected_before_state_changes(self):
        with self.assertRaisesRegex(ReleaseError, 'qualified native local writer control'):
            LocalBookingBinding(self.artifacts, FaultRuntime(self.artifacts), object())
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)
        self.assertFalse((self.app / '.mladis-code-only/pending.json').exists())

    def test_other_interpreter_is_rejected_before_execution(self):
        with self.assertRaisesRegex(ReleaseError, 'pinned interpreter'):
            LocalBookingRuntime(self.artifacts, '/bin/true')
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)

    def test_runtime_from_another_binding_is_rejected(self):
        runtime = FaultRuntime(self.artifacts)
        runtime.app = self.root / 'other-app'
        with self.assertRaisesRegex(ReleaseError, 'share the exact local binding'):
            LocalBookingBinding(self.artifacts, runtime, FixtureFence(self.root, self.app))
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)

    def test_source_mode_owner_index_and_identity_drift_fail_closed(self):
        mutations = [
            (self.app / 'bookings/services.py', b'not approved'),
            (self.root / 'owner-notes.txt', b'concurrent owner work'),
            (self.identity, json_bytes({'release': SERVING_TAG, 'commit_sha': SERVING, 'tampered': True})),
        ]
        for path, replacement in mutations:
            original = path.read_bytes()
            path.write_bytes(replacement)
            with self.subTest(path=path.name), self.assertRaises(ReleaseError):
                self.binding().run('forward')
            path.write_bytes(original)
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)

    def test_changed_plan_or_lease_cannot_recover(self):
        self.crash('after-migration')
        plan = json.loads(self.plan_path.read_bytes())
        plan['target_sha'] = '0' * 40
        replace(self.plan_path, json_bytes(plan), 0o600)
        with self.assertRaisesRegex(ReleaseError, 'binding digest changed'):
            LocalBookingArtifacts.load(ROOT, self.app, self.plan_path, self.plan_digest)
        retained = self.root / 'retained-fence.json'
        value = json.loads(retained.read_bytes())
        value['manifest'] = '0' * 64
        replace(retained, json_bytes(value), 0o600)
        with self.assertRaises(ReleaseError):
            self.binding().run('recover')
        self.assertTrue((self.app / '.mladis-code-only/pending.json').exists())

    def test_new_media_is_preserved_and_ambiguous_recovery_stays_closed(self):
        self.crash('after-migration')
        path = self.app / 'media/later.txt'
        path.write_text('new legitimate media\n')
        with self.assertRaisesRegex(ReleaseError, 'protected configuration or media changed'):
            self.binding().run('recover')
        self.assertEqual(path.read_text(), 'new legitimate media\n')
        self.assertTrue((self.app / '.mladis-code-only/pending.json').is_file())
        self.assertTrue((self.root / 'retained-fence.json').is_file())

    def test_actual_sqlite_writer_blocks_even_when_fixture_inventory_says_drained(self):
        with closing(sqlite3.connect(self.app / 'db.sqlite3')) as connection:
            connection.execute('BEGIN IMMEDIATE')
            with self.assertRaisesRegex(ReleaseError, 'SQLite is busy'):
                self.binding().run('forward')
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)
        self.assertFalse((self.app / '.mladis-code-only/pending.json').exists())

    def test_replaced_database_rejects_original_recovery(self):
        self.crash('after-migration')
        replacement = self.root / 'replacement.sqlite3'
        shutil.copyfile(self.app / 'db.sqlite3', replacement)
        replacement.replace(self.app / 'db.sqlite3')
        with self.assertRaisesRegex(ReleaseError, 'database inode changed'):
            self.binding().run('recover')
        self.assertTrue((self.app / '.mladis-code-only/pending.json').is_file())

    def test_tampered_backup_cannot_recover(self):
        self.crash('before-migration')
        journal = self.app / '.mladis-code-only/pending.json'
        record = json.loads(journal.read_bytes())
        receipt = record['backup']['receipt']
        archive = Path(record['backup']['path']).parent / receipt['archive']
        with archive.open('ab') as stream:
            stream.write(b'corruption')
        with self.assertRaisesRegex(ReleaseError, 'backup digest'):
            self.binding().run('recover')
        self.assertTrue(journal.is_file())
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)

    def test_owner_mode_and_staging_changes_are_not_normalized(self):
        path = self.app / 'bookings/services.py'
        path.chmod(0o644)
        with self.assertRaisesRegex(ReleaseError, 'owner mode changed'):
            self.binding().run('forward')
        self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        path.chmod(0o600)
        git(self.root, 'add', 'owner-notes.txt')
        with self.assertRaisesRegex(ReleaseError, 'checkout/index/HEAD changed'):
            self.binding().run('forward')
        self.assertFalse((self.app / '.mladis-code-only/pending.json').exists())

    def test_backup_symlink_or_permissive_directory_rejected_before_archive_write(self):
        directory = self.root / PRIVATE_BACKUP_DIRECTORY
        redirected = self.root / 'outside-backup'
        redirected.mkdir(mode=0o700)
        directory.symlink_to(redirected, target_is_directory=True)
        with self.assertRaisesRegex(ReleaseError, 'nonsymlink'):
            self.binding().run('forward')
        self.assertEqual(list(redirected.iterdir()), [])
        directory.unlink()
        directory.mkdir(mode=0o755)
        with self.assertRaisesRegex(ReleaseError, '0700'):
            self.binding().run('forward')
        self.assertEqual(list(directory.iterdir()), [])
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)

    def test_delayed_recovery_accepts_original_integrity_but_initial_freshness_stays_strict(self):
        self.crash('after-migration')
        record = json.loads((self.app / '.mladis-code-only/pending.json').read_bytes())
        capture = record['backup']
        receipt = capture['receipt']
        with patch('code_only_runtime.datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime.now(timezone.utc) + timedelta(hours=2)
            with self.assertRaisesRegex(ReleaseError, 'preceding hour'):
                verify_backup_receipt(self.app, capture['path'], receipt['starting_sha'], receipt['starting_tag'], self.app / '.mladis-code-only')
            self.binding().run('recover')
        self.assert_private_ready()

    def test_identity_drift_during_private_completion_is_not_overwritten(self):
        with self.assertRaisesRegex(ReleaseError, 'retain journal'):
            self.binding(fail='identity-drift').run('forward')
        self.assertTrue(json.loads(self.identity.read_bytes())['external_drift'])
        self.assertFalse((self.app / '.mladis-code-only/local-ready.json').exists())
        self.assertTrue((self.app / '.mladis-code-only/pending.json').exists())

    def test_each_capture_is_unique_and_cannot_overwrite_an_earlier_archive(self):
        binding = self.binding()
        with binding.adapter.quiesced():
            first = binding.adapter.verify_backup(binding.transaction, 'base')
            first_archive = Path(first['path']).parent / first['receipt']['archive']
            original = first_archive.read_bytes()
            second = binding.adapter.verify_backup(binding.transaction, 'base')
            self.assertNotEqual(Path(first['path']).parent, Path(second['path']).parent)
            self.assertEqual(first_archive.read_bytes(), original)
            self.assertEqual(first_archive.stat().st_mode & 0o777, 0o600)
        self.assertEqual(records(self.app / 'db.sqlite3'), self.before)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--crash':
        _, _, root, plan_path, expected, checkpoint = sys.argv
        app = Path(root) / 'airbnb_agent'
        artifacts = LocalBookingArtifacts.load(ROOT, app, plan_path, expected)
        LocalBookingBinding(artifacts, FaultRuntime(artifacts, crash=checkpoint), FixtureFence(Path(root), app)).run('forward')
    else:
        if len(sys.argv) == 3:
            ROOT = Path(sys.argv[1]).resolve()
            HOST_SCRATCH = Path(sys.argv[2]).resolve()
            verify_sandbox(HOST_SCRATCH, ROOT)
            unittest.main(argv=[sys.argv[0]], verbosity=2)
        else:
            unittest.main()
