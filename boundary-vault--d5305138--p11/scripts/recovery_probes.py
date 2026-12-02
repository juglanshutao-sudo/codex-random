"""Fresh CLI processes, actual interruption residues and independently hashed restores."""
import argparse
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

from common import ROOT, fixture, sha, work_parent, write_json

CAPTURE_POINTS = ('chunk_temp_fsync', 'chunk_published', 'tree_temp_fsync',
                  'tree_published', 'snapshot_temp_fsync', 'snapshot_published')
CLEANUP_POINTS = ('recover_before_delete', 'recover_after_unlink', 'recover_after_fsync')


def namespace(path):
    """Independent names/types/content view; do not follow links or count read atime."""
    entries = {}
    for folder, dirs, files in os.walk(path, followlinks=False):
        for name in dirs + files:
            item = Path(folder) / name
            info = item.lstat()
            relative = str(item.relative_to(path))
            if stat.S_ISREG(info.st_mode):
                value = {'type': 'file', 'size': info.st_size, 'sha256': sha(item.read_bytes())}
            elif stat.S_ISDIR(info.st_mode):
                value = {'type': 'directory'}
            elif stat.S_ISLNK(info.st_mode):
                value = {'type': 'symlink', 'target': os.readlink(item)}
            else:
                value = {'type': 'special', 'mode': info.st_mode}
            entries[relative] = value
    encoded = json.dumps(entries, sort_keys=True, separators=(',', ':')).encode()
    return {'sha256': sha(encoded), 'entries': len(entries)}


class Probe:
    def __init__(self, area):
        self.area = area
        area.mkdir()
        self.source, self.repo = area / 'source', area / 'repo'
        self.source.mkdir()
        (self.source / 'z-nested').mkdir()
        (self.source / 'zz-empty').mkdir()
        self.commands, self.live = [], {}
        self.call('init', self.repo)
        for version in range(2):
            data = self.write_source('live-' + str(version))
            snapshot = self.call('snapshot', self.repo, self.source)['snapshot']
            self.live[snapshot] = data

    def call(self, *args, expected=0, fault=None):
        env = dict(os.environ)
        env.pop('BOUNDARY_VAULT_FAULT', None)
        if fault:
            env['BOUNDARY_VAULT_FAULT'] = fault
        argv = [sys.executable, '-m', 'boundary_vault', *map(str, args)]
        process = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True)
        record = {'argv': [a.replace(str(self.area), '<case>') for a in argv],
                  'exit': process.returncode, 'fault': fault,
                  'stderr': process.stderr.replace(str(self.area), '<case>')}
        self.commands.append(record)
        assert process.returncode == expected, record
        if process.stdout:
            return json.loads(process.stdout)
        if process.stderr.startswith('{'):
            return json.loads(process.stderr)
        return None

    def write_source(self, label):
        data = {'a-payload.bin': fixture(label, 170013),
                'z-nested/notes.txt': ('record ' + label + '\n').encode() * 41}
        for name, content in data.items():
            (self.source / name).write_bytes(content)
        return data

    def interrupt_capture(self, point):
        data = self.write_source('interrupted-' + point)
        self.call('snapshot', self.repo, self.source, '--label', point, expected=86, fault=point)
        for item in self.call('list', self.repo)['snapshots']:
            if item['snapshot'] not in self.live:
                assert point == 'snapshot_published'
                self.live[item['snapshot']] = data

    def verify_restore_all(self, label):
        check = self.call('verify', self.repo, '--all')
        assert check['ok'] and check['snapshots'] == len(self.live)
        restored = []
        for index, (sid, expected) in enumerate(self.live.items()):
            target = self.area / f'restored-{label}-{index}'
            self.call('restore', self.repo, sid, '--into', target)
            actual = {str(path.relative_to(target)): path.read_bytes()
                      for path in target.rglob('*') if path.is_file()}
            assert actual == expected and (target / 'zz-empty').is_dir()
            restored.append({'snapshot': sid, 'byte_identical': True,
                             'file_hashes': {name: sha(data) for name, data in actual.items()},
                             'empty_directory_preserved': True})
        return {'verify': check, 'restores': restored}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='evidence/v3/recovery-probes.json')
    args = parser.parse_args()
    report = {'method': 'real subprocess os._exit(86), fresh CLI reopen, independent content hashes',
              'power_loss_simulated': False, 'capture_residues': [], 'cleanup_interruptions': [],
              'guards': {}}
    with tempfile.TemporaryDirectory(dir=work_parent()) as temp:
        work = Path(temp)
        for point in CAPTURE_POINTS:
            probe = Probe(work / point)
            probe.interrupt_capture(point)
            before = namespace(probe.repo)
            plan = probe.call('recover', probe.repo)
            after_dry_run = namespace(probe.repo)
            assert before == after_dry_run and plan['graph_verified'] and plan['candidate_count'] > 0
            repeated = probe.call('recover', probe.repo)
            assert repeated['plan_token'] == plan['plan_token']
            applied = probe.call('recover', probe.repo, '--apply', '--expect-plan', plan['plan_token'])
            assert applied['completed'] and applied['removed_entries'] == plan['candidate_count']
            retained = probe.verify_restore_all('applied')
            again = probe.call('recover', probe.repo, '--apply')
            assert again['removed_entries'] == 0
            if point == 'snapshot_published':
                assert plan['estimated_reclaimable_file_bytes'] == 0
            report['capture_residues'].append({'point': point, 'namespace_before': before,
                'namespace_after_dry_run': after_dry_run, 'dry_run_unchanged': True,
                'candidate_classes': dict(Counter(c['kind'] for c in plan['candidates'])),
                'plan': plan, 'apply': applied, 'retained': retained,
                'repeat_removed_entries': again['removed_entries'], 'commands': probe.commands})
        for point in CLEANUP_POINTS:
            probe = Probe(work / point)
            probe.interrupt_capture('tree_published')
            before = namespace(probe.repo)
            plan = probe.call('recover', probe.repo)
            probe.call('recover', probe.repo, '--apply', expected=86, fault=point)
            interrupted_state = namespace(probe.repo)
            if point == 'recover_before_delete':
                assert interrupted_state == before
            remaining = probe.call('recover', probe.repo)
            assert remaining['candidate_count'] == plan['candidate_count'] - int(point != 'recover_before_delete')
            during = probe.verify_restore_all('interrupted')
            resumed = probe.call('recover', probe.repo, '--apply')
            assert resumed['completed']
            final = probe.verify_restore_all('resumed')
            again = probe.call('recover', probe.repo, '--apply')
            assert again['removed_entries'] == 0
            report['cleanup_interruptions'].append({'point': point, 'exit': 86,
                'namespace_before': before, 'namespace_after_exit': interrupted_state,
                'planned_entries': plan['candidate_count'], 'remaining_entries': remaining['candidate_count'],
                'retained_after_exit': during, 'resume': resumed, 'retained_after_resume': final,
                'repeat_removed_entries': again['removed_entries'], 'commands': probe.commands})
        probe = Probe(work / 'guards')
        probe.interrupt_capture('tree_published')
        plan = probe.call('recover', probe.repo)
        with (probe.repo / '.lock').open('r+b') as anchor:
            fcntl.flock(anchor, fcntl.LOCK_SH | fcntl.LOCK_NB)
            shared_read = probe.call('recover', probe.repo)
            shared_write = probe.call('recover', probe.repo, '--apply', expected=5)
            fcntl.flock(anchor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            exclusive_read = probe.call('recover', probe.repo, expected=5)
        report['guards']['locks'] = {'shared_lock_allows_dry_run': shared_read['ok'],
                                    'shared_lock_rejects_apply': shared_write,
                                    'exclusive_lock_rejects_dry_run': exclusive_read}
        expected = {str(path.relative_to(probe.source)): path.read_bytes()
                    for path in probe.source.rglob('*') if path.is_file()}
        sid = probe.call('snapshot', probe.repo, probe.source)['snapshot']
        probe.live[sid] = expected
        before = namespace(probe.repo)
        rejection = probe.call('recover', probe.repo, '--apply', '--expect-plan', plan['plan_token'], expected=2)
        assert namespace(probe.repo) == before
        report['guards']['promoted_objects'] = {'old_plan_rejected': rejection,
            'unchanged': True, 'fresh_apply': probe.call('recover', probe.repo, '--apply'),
            'retained': probe.verify_restore_all('promoted')}
        probe.interrupt_capture('chunk_published')
        info = probe.call('inspect', probe.repo, next(iter(probe.live)), '--path', 'a-payload.bin')
        cid = info['entries']['a-payload.bin']['chunks'][0]['id']
        path = probe.repo / 'objects' / cid[:2] / cid
        original = path.read_bytes()
        changed = bytearray(original)
        changed[-1] ^= 1
        path.chmod(0o600)
        path.write_bytes(changed)
        before = namespace(probe.repo)
        rejected = probe.call('recover', probe.repo, '--apply', expected=3)
        assert not rejected['can_apply'] and rejected['removed_entries'] == 0
        assert namespace(probe.repo) == before
        report['guards']['live_corruption'] = {'chunk': cid, 'raw_sha256_before': sha(original),
            'raw_sha256_corrupted': sha(changed), 'unchanged_after_rejection': True, 'report': rejected}
        path.write_bytes(original)
        plan = probe.call('recover', probe.repo)
        orphan = next(c for c in plan['candidates'] if c['kind'] == 'orphan_object')
        path = probe.repo / orphan['path']
        saved = path.read_bytes()
        outside = probe.area / 'outside'
        outside.write_bytes(b'outside file must not be followed or changed')
        path.unlink()
        path.symlink_to(outside)
        before = namespace(probe.repo)
        refused = probe.call('recover', probe.repo, '--apply', expected=3)
        assert namespace(probe.repo) == before
        assert outside.read_bytes() == b'outside file must not be followed or changed'
        report['guards']['symlink_candidate'] = {'unchanged': True, 'outside_unchanged': True, 'report': refused}
        path.unlink()
        path.write_bytes(saved)
        probe.call('recover', probe.repo, '--apply')
        report['guards']['final_retained'] = probe.verify_restore_all('guard-final')
        report['guards']['commands'] = probe.commands
    report['ok'] = True
    write_json(args.out, report)
    print(f'Saved {args.out}: six capture residues, three cleanup crashes, locks, stale-plan, corruption and symlink guards passed.')


if __name__ == '__main__':
    main()
