import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts.manifest_cases import canonical_fixture, forge_path
from scripts.common import fixture
from test_v0 import ROOT, invoke


def namespace_bytes(path):
    """Observable names, types and bytes; does not follow symlinks or use atime."""
    output = {}
    for folder, dirs, files in os.walk(path, followlinks=False):
        for name in dirs + files:
            item = Path(folder) / name
            relative = str(item.relative_to(path))
            if item.is_symlink():
                output[relative] = ('link', os.readlink(item))
            elif item.is_dir():
                output[relative] = ('directory',)
            elif item.is_file():
                output[relative] = ('file', hashlib.sha256(item.read_bytes()).hexdigest(), item.stat().st_size)
            else:
                output[relative] = ('special', item.lstat().st_mode)
    return output


class RecoveryContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.area = Path(self.temp.name)
        self.repo, self.source = self.area / 'repo', self.area / 'source'
        self.source.mkdir()
        self.cli('init', self.repo)
        self.live = {}
        for version in range(2):
            data = fixture('recovery-live-' + str(version), 70001)
            (self.source / 'payload.bin').write_bytes(data)
            sid = self.cli('snapshot', self.repo, self.source)['snapshot']
            self.live[sid] = data

    def tearDown(self):
        self.temp.cleanup()

    def cli(self, *args, code=0, env=None):
        p = invoke(*args, env=env)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        if p.stdout:
            return json.loads(p.stdout)
        if p.stderr.startswith('{'):
            return json.loads(p.stderr)
        return None

    def residue(self, point='tree_published', label='default'):
        data = fixture('recovery-residue-' + point + '-' + label, 90013)
        (self.source / 'payload.bin').write_bytes(data)
        self.cli('snapshot', self.repo, self.source,
                 env=dict(os.environ, BOUNDARY_VAULT_FAULT=point), code=86)
        if point == 'snapshot_published':
            for item in self.cli('list', self.repo)['snapshots']:
                if item['snapshot'] not in self.live:
                    self.live[item['snapshot']] = data

    def assert_live(self, suffix):
        check = self.cli('verify', self.repo, '--all')
        self.assertTrue(check['ok'])
        self.assertEqual(check['snapshots'], len(self.live))
        for index, (sid, expected) in enumerate(self.live.items()):
            target = self.area / f'restore-{suffix}-{index}'
            self.cli('restore', self.repo, sid, '--into', target)
            self.assertEqual((target / 'payload.bin').read_bytes(), expected)

    def module(self):
        self.assertTrue((ROOT / 'boundary_vault/recovery.py').is_file(), 'recovery engine is not implemented')
        return importlib.import_module('boundary_vault.recovery')

    def test_all_six_capture_residues_dry_run_apply_and_idempotence(self):
        points = ('chunk_temp_fsync', 'chunk_published', 'tree_temp_fsync',
                  'tree_published', 'snapshot_temp_fsync', 'snapshot_published')
        for index, point in enumerate(points):
            with self.subTest(point=point):
                self.residue(point)
                before = namespace_bytes(self.repo)
                plan = self.cli('recover', self.repo)
                self.assertEqual(namespace_bytes(self.repo), before)
                self.assertTrue(plan['can_apply'])
                self.assertTrue(plan['graph_verified'])
                self.assertGreater(plan['candidate_count'], 0)
                self.assertTrue(all(not c['path'].startswith('snapshots/') or c['kind'] == 'temporary'
                                    for c in plan['candidates']))
                again = self.cli('recover', self.repo)
                self.assertEqual(again['plan_token'], plan['plan_token'])
                applied = self.cli('recover', self.repo, '--apply', '--expect-plan', plan['plan_token'])
                self.assertTrue(applied['completed'])
                self.assertEqual(applied['removed_entries'], plan['candidate_count'])
                self.assert_live('point-' + str(index))
                self.assertEqual(self.cli('recover', self.repo, '--apply')['removed_entries'], 0)

    def test_live_temporary_hardlink_does_not_claim_freed_inode_bytes(self):
        self.residue('snapshot_published')
        plan = self.cli('recover', self.repo)
        self.assertEqual(plan['candidate_count'], 1)
        self.assertEqual(plan['candidates'][0]['kind'], 'temporary')
        self.assertGreater(plan['candidate_file_bytes'], 0)
        self.assertEqual(plan['estimated_reclaimable_file_bytes'], 0)
        self.cli('recover', self.repo, '--apply')
        self.assert_live('hardlink')

    def test_corrupt_live_chunk_refuses_all_deletions(self):
        self.residue()
        sid = next(iter(self.live))
        item = self.cli('inspect', self.repo, sid)['entries']['payload.bin']
        cid = item['chunks'][0]['id']
        path = self.repo / 'objects' / cid[:2] / cid
        path.chmod(0o600)
        damaged = bytearray(path.read_bytes())
        damaged[-1] ^= 1
        path.write_bytes(damaged)
        before = namespace_bytes(self.repo)
        for flags in ((), ('--apply',)):
            report = self.cli('recover', self.repo, *flags, code=3)
            self.assertFalse(report['can_apply'])
            self.assertEqual(report['removed_entries'], 0)
            self.assertEqual(namespace_bytes(self.repo), before)

    def test_invalid_live_graph_and_tree_hash_refuse_all_deletions(self):
        for variant in ('path', 'file_digest', 'tree_hash', 'snapshot_hash'):
            with self.subTest(variant=variant):
                self.residue(label=variant)
                if variant == 'path':
                    bad, _ = forge_path(self.repo, 4097, 'file', True)
                    repair = self.repo / 'snapshots' / (bad + '.json')
                    original = None
                else:
                    sid = next(iter(self.live))
                    snap_path = self.repo / 'snapshots' / (sid + '.json')
                    snap = json.loads(snap_path.read_text())
                    tree_path = self.repo / 'trees' / (snap['tree'] + '.json')
                    if variant == 'file_digest':
                        tree = json.loads(tree_path.read_text())
                        tree['entries'][0]['sha256'] = '0' * 64
                        raw = canonical_fixture(tree)
                        tid = hashlib.sha256(raw).hexdigest()
                        (self.repo / 'trees' / (tid + '.json')).write_bytes(raw)
                        snap['tree'] = tid
                        raw = canonical_fixture(snap)
                        bad = hashlib.sha256(raw).hexdigest()
                        repair = self.repo / 'snapshots' / (bad + '.json')
                        repair.write_bytes(raw)
                        original = None
                    else:
                        repair = tree_path if variant == 'tree_hash' else snap_path
                        original = repair.read_bytes()
                        repair.chmod(0o600)
                        repair.write_bytes(original + b' ')
                before = namespace_bytes(self.repo)
                result = self.cli('recover', self.repo, '--apply', code=3)
                self.assertEqual(result['removed_entries'], 0)
                self.assertEqual(namespace_bytes(self.repo), before)
                if original is None:
                    repair.unlink()
                else:
                    repair.write_bytes(original)

    def test_symlink_fifo_and_unknown_names_are_not_cleaned(self):
        self.residue()
        plan = self.cli('recover', self.repo)
        orphan = next(c for c in plan['candidates'] if c['kind'] == 'orphan_object')
        path = self.repo / orphan['path']
        original = path.read_bytes()
        outside = self.area / 'outside'
        outside.write_bytes(b'outside bytes must survive')
        for kind in ('symlink', 'fifo', 'corrupt'):
            with self.subTest(kind=kind):
                path.unlink()
                if kind == 'symlink':
                    path.symlink_to(outside)
                elif kind == 'fifo':
                    os.mkfifo(path)
                else:
                    path.write_bytes(b'corrupt orphan')
                before = namespace_bytes(self.repo)
                self.cli('recover', self.repo, '--apply', code=3)
                self.assertEqual(namespace_bytes(self.repo), before)
                self.assertEqual(outside.read_bytes(), b'outside bytes must survive')
                path.unlink()
                path.write_bytes(original)
        (self.repo / 'trees' / 'unrecognized.txt').write_bytes(b'preserve unknown')
        before = namespace_bytes(self.repo)
        self.cli('recover', self.repo, '--apply', code=3)
        self.assertEqual(namespace_bytes(self.repo), before)

    def test_shard_symlink_is_never_followed(self):
        self.residue()
        plan = self.cli('recover', self.repo)
        orphan = next(c for c in plan['candidates'] if c['kind'] == 'orphan_object')
        shard = self.repo / Path(orphan['path']).parent
        moved = self.area / 'saved-shard'
        shard.rename(moved)
        outside = self.area / 'outside-dir'
        outside.mkdir()
        (outside / 'keep').write_bytes(b'outside')
        shard.symlink_to(outside, target_is_directory=True)
        before = namespace_bytes(outside)
        self.cli('recover', self.repo, '--apply', code=3)
        self.assertEqual(namespace_bytes(outside), before)
        self.assertTrue(shard.is_symlink())

    def test_replaced_candidate_shard_and_lock_invalidate_plan(self):
        recovery = self.module()
        from boundary_vault.repository import Repository
        self.residue()
        for kind in ('candidate', 'shard', 'lock'):
            with self.subTest(kind=kind):
                with Repository(self.repo, write=True) as repo:
                    plan = recovery.plan_recovery(repo)
                    orphan = next(c for c in plan.report['candidates'] if c['kind'] == 'orphan_object')
                    path = self.repo / orphan['path']
                    if kind == 'candidate':
                        fresh = self.area / 'replacement'
                        fresh.write_bytes(path.read_bytes())
                        fresh.chmod(path.stat().st_mode & 0o777)
                        os.replace(fresh, path)
                    elif kind == 'shard':
                        parent = path.parent
                        saved = self.area / 'old-shard'
                        parent.rename(saved)
                        shutil.copytree(saved, parent)
                    else:
                        saved = self.area / 'old-lock'
                        (self.repo / '.lock').rename(saved)
                        (self.repo / '.lock').write_bytes(b'')
                    before = namespace_bytes(self.repo)
                    result = recovery.apply_recovery(repo, plan)
                    self.assertFalse(result['ok'])
                    self.assertEqual(result['removed_entries'], 0)
                    self.assertEqual(namespace_bytes(self.repo), before)
                if kind == 'shard':
                    shutil.rmtree(saved)
                elif kind == 'lock':
                    os.replace(saved, self.repo / '.lock')

    def test_new_snapshot_invalidates_expected_plan_and_preserves_promoted_objects(self):
        self.residue()
        plan = self.cli('recover', self.repo)
        payload = (self.source / 'payload.bin').read_bytes()
        sid = self.cli('snapshot', self.repo, self.source)['snapshot']
        self.live[sid] = payload
        before = namespace_bytes(self.repo)
        self.cli('recover', self.repo, '--apply', '--expect-plan', plan['plan_token'], code=2)
        self.assertEqual(namespace_bytes(self.repo), before)
        self.cli('recover', self.repo, '--apply')
        self.assert_live('promoted')

    def test_replacement_during_cleanup_stops_before_touching_replacement(self):
        recovery = self.module()
        from boundary_vault.repository import Repository
        for kind in ('candidate', 'shard'):
            with self.subTest(kind=kind):
                self.residue(label='during-' + kind)
                outside = self.area / ('outside-' + kind)
                outside.mkdir()
                (outside / 'keep').write_bytes(b'outside must survive')
                changed = []
                with Repository(self.repo, write=True) as repo:
                    plan = recovery.plan_recovery(repo)
                    orphan = next(c for c in plan.report['candidates'] if c['kind'] == 'orphan_object')
                    path = self.repo / orphan['path']
                    saved = self.area / ('saved-' + kind)

                    def replace_after_first_fsync(point):
                        if point != 'recover_after_fsync' or changed:
                            return
                        if kind == 'candidate':
                            path.rename(saved)
                            path.symlink_to(outside / 'keep')
                        else:
                            path.parent.rename(saved)
                            path.parent.symlink_to(outside, target_is_directory=True)
                        changed.append(True)

                    with patch.object(recovery, 'fault', replace_after_first_fsync):
                        result = recovery.apply_recovery(repo, plan)
                    self.assertFalse(result['ok'])
                    self.assertGreater(result['removed_entries'], 0)
                    self.assertTrue(changed)
                    self.assertEqual((outside / 'keep').read_bytes(), b'outside must survive')
                    link = path if kind == 'candidate' else path.parent
                    self.assertTrue(link.is_symlink())
                    link.unlink()
                    saved.rename(link)
                self.assert_live('during-' + kind)
                self.cli('recover', self.repo, '--apply')
                self.assertEqual(self.cli('recover', self.repo)['candidate_count'], 0)

    def test_cleanup_crashes_leave_reachable_snapshots_and_resume(self):
        for point in ('recover_before_delete', 'recover_after_unlink', 'recover_after_fsync'):
            with self.subTest(point=point):
                self.residue(label=point)
                plan = self.cli('recover', self.repo)
                before = namespace_bytes(self.repo)
                self.cli('recover', self.repo, '--apply',
                         env=dict(os.environ, BOUNDARY_VAULT_FAULT=point), code=86)
                if point == 'recover_before_delete':
                    self.assertEqual(namespace_bytes(self.repo), before)
                remaining = self.cli('recover', self.repo)
                expected_count = plan['candidate_count'] - int(point != 'recover_before_delete')
                self.assertEqual(remaining['candidate_count'], expected_count)
                self.assert_live('interrupted-' + point)
                self.cli('recover', self.repo, '--apply')
                self.assertEqual(self.cli('recover', self.repo, '--apply')['removed_entries'], 0)

    def test_lock_modes_enforced_and_apply_requires_exclusive_handle(self):
        self.residue()
        with (self.repo / '.lock').open('r+b') as file:
            fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
            self.cli('recover', self.repo)
            self.cli('recover', self.repo, '--apply', code=5)
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.cli('recover', self.repo, code=5)
        recovery = self.module()
        from boundary_vault.errors import VaultError
        from boundary_vault.repository import Repository
        with Repository(self.repo) as repo:
            plan = recovery.plan_recovery(repo)
            with self.assertRaises(VaultError):
                recovery.apply_recovery(repo, plan)

    def test_partial_repository_before_first_snapshot_can_be_cleaned(self):
        repo = self.area / 'no-snapshot'
        self.cli('init', repo)
        self.cli('snapshot', repo, self.source,
                 env=dict(os.environ, BOUNDARY_VAULT_FAULT='tree_published'), code=86)
        plan = self.cli('recover', repo)
        self.assertEqual(plan['reachable']['snapshots'], 0)
        self.assertGreater(plan['candidate_count'], 0)
        self.cli('recover', repo, '--apply')
        self.assertEqual(self.cli('recover', repo)['candidate_count'], 0)
        self.assertEqual(self.cli('list', repo)['snapshots'], [])


if __name__ == '__main__':
    unittest.main()
