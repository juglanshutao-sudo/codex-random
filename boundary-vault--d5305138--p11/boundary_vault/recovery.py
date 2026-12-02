"""Read-only residue plans and explicit, exclusively locked cleanup.

No published snapshot is removed. Cleanup is a sequence of independently safe
unlinks, not an all-or-nothing transaction. A fresh plan resumes after interruption.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import PurePosixPath
import re
import stat

from .errors import IntegrityError, VaultError
from .format import (HASH, MAX_TREE, canonical, decode, digest,
                     validate_snapshot, validate_tree)
from .fs import DIR_FLAGS, fault, open_dir, read_regular, signature
from .snapshots import load_tree, verify

TEMP = re.compile(r'\.tmp-[0-9a-f]{32}\Z')
SHARD = re.compile(r'[0-9a-f]{2}\Z')
JSON_NAME = re.compile(r'([0-9a-f]{64})\.json\Z')


def _directory_identity(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode}


def _same_inode(a, b):
    return (a.st_dev, a.st_ino, stat.S_IFMT(a.st_mode)) == (b.st_dev, b.st_ino, stat.S_IFMT(b.st_mode))


def _assert_anchors(repo):
    current = open_dir(repo.path)
    try:
        if not _same_inode(os.fstat(current), os.fstat(repo.root)):
            raise IntegrityError('repository root path was replaced')
    finally:
        os.close(current)
    for name, fd in (('.lock', repo.lock_fd), ('objects', repo.objects),
                     ('trees', repo.trees), ('snapshots', repo.snapshots)):
        info = os.stat(name, dir_fd=repo.root, follow_symlinks=False)
        if not _same_inode(info, os.fstat(fd)):
            raise IntegrityError('repository anchor was replaced: ' + name)
        if name == '.lock' and not stat.S_ISREG(info.st_mode):
            raise IntegrityError('repository lock is not regular')
        if name != '.lock' and not stat.S_ISDIR(info.st_mode):
            raise IntegrityError('repository directory is not a real directory: ' + name)


def _file_entry(repo, parent, name, path, kind, limit, identifier=None):
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise IntegrityError('recovery refuses symbolic links and non-regular entries')
    raw = read_regular(parent, name, limit)
    after = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if signature(before) != signature(after):
        raise IntegrityError('entry changed during recovery inspection')
    raw_hash = digest(raw)
    if kind == 'object':
        repo.decode_object(raw, identifier)
    elif kind == 'tree':
        if raw_hash != identifier:
            raise IntegrityError('tree SHA-256 mismatch')
        validate_tree(decode(raw, 'tree'), repo.config['chunker']['max'])
    elif kind == 'snapshot':
        if raw_hash != identifier:
            raise IntegrityError('snapshot SHA-256 mismatch')
        validate_snapshot(decode(raw, 'snapshot'), repo.config)
    elif kind == 'config':
        if raw != canonical(repo.config):
            raise IntegrityError('repository configuration changed after opening')
    elif kind == 'lock' and raw:
        raise IntegrityError('unexpected contents in the repository lock anchor')
    # A recognized temporary file can be an incomplete write. Its exact bytes
    # and regular-file identity are still recorded and rechecked before unlink.
    return {'path': path, 'kind': kind, 'id': identifier, 'limit': limit,
            'device': after.st_dev, 'inode': after.st_ino, 'mode': after.st_mode,
            'size': after.st_size, 'mtime_ns': after.st_mtime_ns,
            'ctime_ns': after.st_ctime_ns, 'links': after.st_nlink,
            'allocated_bytes': after.st_blocks * 512, 'raw_sha256': raw_hash}


@dataclass
class Namespace:
    entries: dict
    directories: dict
    blockers: list
    repository_id: str

    def token(self):
        if self.blockers:
            return None
        return digest(canonical({'format': 'bv-recovery-plan-1',
                                 'repository_id': self.repository_id,
                                 'directories': self.directories, 'entries': self.entries}))


def _scan_namespace(repo):
    result = Namespace({}, {}, [], repo.config['id'])

    def block(path, error):
        result.blockers.append({'kind': 'namespace', 'path': path or '/', 'error': str(error)})

    def file(parent, name, path, kind, limit, identifier=None):
        try:
            result.entries[path] = _file_entry(repo, parent, name, path, kind, limit, identifier)
        except (VaultError, OSError) as exc:
            block(path, exc)

    def metadata_directory(fd, prefix, kind, limit):
        names = sorted(os.listdir(fd))
        result.directories[prefix] = _directory_identity(os.fstat(fd))
        for name in names:
            path = prefix + '/' + name
            match = JSON_NAME.fullmatch(name)
            if TEMP.fullmatch(name):
                file(fd, name, path, 'temporary', limit)
            elif match:
                file(fd, name, path, kind, limit, match.group(1))
            else:
                block(path, 'unrecognized metadata entry; nothing will be removed')
        if names != sorted(os.listdir(fd)):
            block(prefix, 'directory changed during recovery inspection')

    try:
        _assert_anchors(repo)
        result.directories[''] = _directory_identity(os.fstat(repo.root))
        result.directories['objects'] = _directory_identity(os.fstat(repo.objects))
        root_names = sorted(os.listdir(repo.root))
        known = {'objects', 'trees', 'snapshots', 'config.json', '.lock'}
        for name in root_names:
            if name in known:
                continue
            if TEMP.fullmatch(name):
                file(repo.root, name, name, 'temporary', 65536)
            else:
                block(name, 'unrecognized repository entry; nothing will be removed')
        file(repo.root, 'config.json', 'config.json', 'config', 65536)
        file(repo.root, '.lock', '.lock', 'lock', 4096)
        metadata_directory(repo.trees, 'trees', 'tree', MAX_TREE)
        metadata_directory(repo.snapshots, 'snapshots', 'snapshot', 1024 * 1024)
        shards = sorted(os.listdir(repo.objects))
        for shard in shards:
            prefix = 'objects/' + shard
            if not SHARD.fullmatch(shard):
                block(prefix, 'unrecognized object shard')
                continue
            try:
                info = os.stat(shard, dir_fd=repo.objects, follow_symlinks=False)
                if not stat.S_ISDIR(info.st_mode):
                    raise IntegrityError('object shard is not a real directory; links are refused')
                fd = os.open(shard, DIR_FLAGS, dir_fd=repo.objects)
                try:
                    if not _same_inode(info, os.fstat(fd)):
                        raise IntegrityError('object shard changed while opening')
                    result.directories[prefix] = _directory_identity(os.fstat(fd))
                    names = sorted(os.listdir(fd))
                    for name in names:
                        path = prefix + '/' + name
                        if TEMP.fullmatch(name):
                            file(fd, name, path, 'temporary', repo.config['chunker']['max'] + 13)
                        elif HASH.fullmatch(name) and name[:2] == shard:
                            file(fd, name, path, 'object', repo.config['chunker']['max'] + 13, name)
                        else:
                            block(path, 'unrecognized object name or wrong shard prefix')
                    if names != sorted(os.listdir(fd)):
                        block(prefix, 'object shard changed during inspection')
                finally:
                    os.close(fd)
            except (VaultError, OSError) as exc:
                block(prefix, exc)
        if root_names != sorted(os.listdir(repo.root)) or shards != sorted(os.listdir(repo.objects)):
            block('/', 'repository namespace changed during inspection')
        _assert_anchors(repo)
    except (VaultError, OSError) as exc:
        block('/', exc)
    return result


def _reclaimable(candidates, namespace):
    groups = {}
    for candidate in candidates:
        item = namespace.entries[candidate['path']]
        key = (item['device'], item['inode'])
        group = groups.setdefault(key, {'count': 0, 'links': item['links'],
                                        'size': item['size'], 'allocated': item['allocated_bytes']})
        group['count'] += 1
    eligible = [g for g in groups.values() if g['count'] == g['links']]
    return sum(g['size'] for g in eligible), sum(g['allocated'] for g in eligible)


@dataclass
class RecoveryPlan:
    namespace: Namespace
    report: dict


def plan_recovery(repo):
    namespace = _scan_namespace(repo)
    report = {'mode': 'dry-run', 'ok': False, 'can_apply': False,
              'graph_verified': False, 'completed': False, 'plan_token': None,
              'reachable': None, 'candidates': [], 'candidate_count': 0,
              'candidate_file_bytes': 0, 'estimated_reclaimable_file_bytes': 0,
              'estimated_reclaimable_allocated_bytes': 0,
              'removed_entries': 0, 'removed': [], 'unlinked_file_bytes': 0,
              'blockers': list(namespace.blockers), 'live_verification': None}
    plan = RecoveryPlan(namespace, report)
    if report['blockers']:
        return plan
    try:
        check = verify(repo, all_snapshots=True)
        report['live_verification'] = check
        if not check['ok']:
            report['blockers'].extend({'scope': 'live_graph', **issue} for issue in check['issues'])
            return plan
        snapshot_ids = repo.snapshot_ids()
        trees, objects = set(), set()
        for sid in snapshot_ids:
            _, entries = load_tree(repo, sid)
            for entry in entries.values():
                if entry['type'] == 'dir':
                    trees.add(entry['tree'])
                else:
                    objects.update(chunk['id'] for chunk in entry['chunks'])
        after = _scan_namespace(repo)
        if after.blockers or after.token() != namespace.token():
            report['blockers'].extend(after.blockers or [{'kind': 'changed', 'path': '/',
                'error': 'repository changed while validating recovery reachability'}])
            return plan
    except (VaultError, OSError) as exc:
        report['blockers'].append({'kind': 'live_graph', 'path': '/', 'error': str(exc)})
        return plan
    candidates = []
    for path, item in namespace.entries.items():
        kind = None
        if item['kind'] == 'temporary':
            kind = 'temporary'
        elif item['kind'] == 'tree' and item['id'] not in trees:
            kind = 'orphan_tree'
        elif item['kind'] == 'object' and item['id'] not in objects:
            kind = 'orphan_object'
        if kind:
            candidates.append({'path': path, 'kind': kind, 'file_bytes': item['size'],
                               'raw_sha256': item['raw_sha256']})
    order = {'temporary': 0, 'orphan_tree': 1, 'orphan_object': 2}
    candidates.sort(key=lambda item: (order[item['kind']], item['path']))
    reclaim_bytes, reclaim_blocks = _reclaimable(candidates, namespace)
    report.update({'ok': True, 'can_apply': True, 'graph_verified': True,
                   'plan_token': namespace.token(), 'candidates': candidates,
                   'candidate_count': len(candidates),
                   'candidate_file_bytes': sum(c['file_bytes'] for c in candidates),
                   'estimated_reclaimable_file_bytes': reclaim_bytes,
                   'estimated_reclaimable_allocated_bytes': reclaim_blocks,
                   'reachable': {'snapshots': len(snapshot_ids), 'snapshot_ids': snapshot_ids,
                                 'trees': len(trees), 'tree_ids': sorted(trees),
                                 'objects': len(objects), 'object_ids': sorted(objects),
                                 'verified_files': check['verified_files']}})
    return plan


@contextmanager
def _candidate_parent(repo, path, namespace):
    parent = str(PurePosixPath(path).parent)
    if parent == '.':
        parent = ''
    owned = False
    if parent == '':
        fd = repo.root
    elif parent == 'trees':
        fd = repo.trees
    elif parent == 'snapshots':
        fd = repo.snapshots
    elif parent.startswith('objects/') and SHARD.fullmatch(parent[8:]):
        fd = os.open(parent[8:], DIR_FLAGS, dir_fd=repo.objects)
        owned = True
    else:
        raise IntegrityError('invalid recovery parent path')
    try:
        if _directory_identity(os.fstat(fd)) != namespace.directories.get(parent):
            raise IntegrityError('recovery parent directory was replaced: ' + parent)
        yield fd, PurePosixPath(path).name
    finally:
        if owned:
            os.close(fd)


def _same_candidate(before, after):
    # Unlinking one alias changes ctime/nlink on every hard link to that inode.
    # Content, identity, size, mode and mtime still have to match the plan.
    keys = ('device', 'inode', 'mode', 'size', 'mtime_ns', 'raw_sha256')
    return all(before[key] == after[key] for key in keys)


def apply_recovery(repo, plan, expected_token=None):
    repo._require_write()
    report = {**plan.report, 'mode': 'apply', 'removed': [],
              'removed_entries': 0, 'unlinked_file_bytes': 0,
              'completed': False, 'blockers': list(plan.report['blockers'])}
    if not report['can_apply']:
        return report
    if expected_token is not None and expected_token != report['plan_token']:
        raise VaultError('recovery plan changed; run a new dry-run before applying that plan')
    current = _scan_namespace(repo)
    if current.blockers or current.token() != report['plan_token']:
        report.update(ok=False, can_apply=False)
        report['blockers'].extend(current.blockers or [{'kind': 'changed', 'path': '/',
            'error': 'repository changed since recovery planning; no entries removed'}])
        return report
    fault('recover_before_delete')
    try:
        for candidate in report['candidates']:
            _assert_anchors(repo)
            expected = plan.namespace.entries[candidate['path']]
            with _candidate_parent(repo, candidate['path'], plan.namespace) as (fd, name):
                actual = _file_entry(repo, fd, name, candidate['path'], expected['kind'],
                                     expected['limit'], expected['id'])
                if not _same_candidate(expected, actual):
                    raise IntegrityError('recovery candidate changed: ' + candidate['path'])
                os.unlink(name, dir_fd=fd)
                report['removed'].append(candidate)
                fault('recover_after_unlink')
                os.fsync(fd)
                fault('recover_after_fsync')
        _assert_anchors(repo)
        post = verify(repo, all_snapshots=True)
        report['live_verification_after'] = post
        if not post['ok']:
            report['blockers'].extend({'scope': 'live_graph', **issue} for issue in post['issues'])
        report['ok'] = post['ok']
        report['can_apply'] = post['ok']
        report['completed'] = post['ok']
    except (VaultError, OSError) as exc:
        report['ok'] = False
        report['can_apply'] = False
        report['blockers'].append({'kind': 'cleanup_stopped', 'path': '/', 'error': str(exc)})
    report['removed_entries'] = len(report['removed'])
    report['unlinked_file_bytes'] = sum(c['file_bytes'] for c in report['removed'])
    report['remaining_planned_entries'] = report['candidate_count'] - report['removed_entries']
    return report


def recover(repo, apply=False, expected_token=None):
    if expected_token is not None and not apply:
        raise VaultError('--expect-plan is only valid with --apply')
    plan = plan_recovery(repo)
    return apply_recovery(repo, plan, expected_token) if apply else plan.report
