"""Source capture, immutable-tree traversal, diff and corruption localization."""
import hashlib
import os
from pathlib import Path
import resource
import stat
import time

from .chunker import iter_chunks, validate_read_buffer
from .errors import ChangedError, IntegrityError, VaultError
from .format import validate_path_length
from .fs import DIR_FLAGS, FILE_FLAGS, open_dir, paths_overlap, safe_name, signature

MAX_DEPTH = 128


def _source_kind(info, path):
    if stat.S_ISDIR(info.st_mode):
        return 'dir'
    if stat.S_ISREG(info.st_mode):
        return 'file'
    if stat.S_ISLNK(info.st_mode):
        raise VaultError(f'symbolic links are not supported: {path}')
    raise VaultError(f'unsupported source type (only regular files/directories): {path}')


def _depth(depth):
    if depth > MAX_DEPTH:
        raise IntegrityError(f'directory depth exceeds {MAX_DEPTH}')


def _inventory(fd, path='', depth=0):
    _depth(depth)
    before = os.fstat(fd)
    result = {path: signature(before)}
    for name in sorted(os.listdir(fd)):
        safe_name(name)
        child_path = path + '/' + name if path else name
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        kind = _source_kind(info, child_path)
        if kind == 'dir':
            child = os.open(name, DIR_FLAGS, dir_fd=fd)
            try:
                if signature(os.fstat(child)) != signature(info):
                    raise ChangedError('source directory changed: ' + child_path)
                result.update(_inventory(child, child_path, depth + 1))
            finally:
                os.close(child)
        else:
            result[child_path] = signature(info)
    if signature(os.fstat(fd)) != signature(before):
        raise ChangedError('source directory changed during inventory: ' + (path or '/'))
    return result


def capture(repo, source, label='', read_buffer=65536):
    validate_read_buffer(read_buffer)
    if not isinstance(label, str) or len(label) > 1024:
        raise VaultError('label must be at most 1024 characters')
    try:
        label.encode('utf-8')
    except UnicodeError as exc:
        raise VaultError('label must be valid UTF-8') from exc
    root = open_dir(source)
    started = time.perf_counter()
    child_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu_start = time.process_time() + child_usage.ru_utime + child_usage.ru_stime
    counts = {'files': 0, 'directories': 0, 'bytes': 0, 'chunk_references': 0}
    observed = {}

    def visit(fd, path='', depth=0):
        _depth(depth)
        before = os.fstat(fd)
        observed[path] = signature(before)
        counts['directories'] += 1
        entries = []
        for name in sorted(os.listdir(fd)):
            safe_name(name)
            full = path + '/' + name if path else name
            if len(full.encode('utf-8')) > 4096:
                raise VaultError('source relative path exceeds 4096 bytes: ' + full)
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            kind = _source_kind(info, full)
            if kind == 'dir':
                child = os.open(name, DIR_FLAGS, dir_fd=fd)
                try:
                    if signature(os.fstat(child)) != signature(info):
                        raise ChangedError('source directory replaced: ' + full)
                    tree = visit(child, full, depth + 1)
                finally:
                    os.close(child)
                entries.append({'name': name, 'type': 'dir', 'tree': tree})
            else:
                file_fd = os.open(name, FILE_FLAGS, dir_fd=fd)
                chunks, total, sha = [], 0, hashlib.sha256()
                with os.fdopen(file_fd, 'rb', buffering=0) as file:
                    if signature(os.fstat(file.fileno())) != signature(info):
                        raise ChangedError('source file replaced before reading: ' + full)
                    for data in iter_chunks(file, repo.config['chunker'], read_buffer):
                        chunks.append(repo.put_object(data))
                        total += len(data)
                        sha.update(data)
                    if signature(os.fstat(file.fileno())) != signature(info) or total != info.st_size:
                        raise ChangedError('source file changed while reading: ' + full)
                if signature(os.stat(name, dir_fd=fd, follow_symlinks=False)) != signature(info):
                    raise ChangedError('source file replaced after reading: ' + full)
                observed[full] = signature(info)
                counts['files'] += 1
                counts['bytes'] += total
                counts['chunk_references'] += len(chunks)
                entries.append({'name': name, 'type': 'file', 'mode': info.st_mode & 0o777,
                                'mtime_ns': info.st_mtime_ns, 'size': total,
                                'sha256': sha.hexdigest(), 'chunks': chunks})
        if signature(os.fstat(fd)) != signature(before):
            raise ChangedError('source directory changed while scanning: ' + (path or '/'))
        return repo.put_tree({'format': 1, 'mode': before.st_mode & 0o777,
                              'mtime_ns': before.st_mtime_ns, 'entries': entries})

    try:
        if paths_overlap(source, repo.path):
            raise VaultError('source and repository must not contain one another')
        root_identity = signature(os.fstat(root))
        tree = visit(root)
        if _inventory(root) != observed:
            raise ChangedError('source changed before publication; no snapshot published')
        if signature(os.stat(source, follow_symlinks=False)) != root_identity:
            raise ChangedError('source root was replaced before publication')
        snapshot = {'format': 1, 'repo_id': repo.config['id'], 'created_ns': time.time_ns(),
                    'label': label, 'source_name': Path(source).name or 'root', 'tree': tree,
                    'counts': counts, 'chunker': repo.config['chunker'],
                    'compression': repo.config['compression']}
        identifier = repo.put_snapshot(snapshot)
    finally:
        os.close(root)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = time.process_time() + usage.ru_utime + usage.ru_stime - cpu_start
    return {'snapshot': identifier, 'tree': tree, **counts, **repo.stats,
            'average_chunk_bytes': counts['bytes'] / counts['chunk_references'] if counts['chunk_references'] else 0,
            'elapsed_seconds': time.perf_counter() - started, 'cpu_seconds': cpu}


def load_tree(repo, identifier):
    """Validate the complete tree graph before diff/restore, including counts."""
    snapshot = repo.get_snapshot(identifier)
    entries = {}
    counts = {'files': 0, 'directories': 0, 'bytes': 0, 'chunk_references': 0}

    def visit(tree_id, path='', ancestors=()):
        _depth(len(ancestors))
        if tree_id in ancestors:
            raise IntegrityError('cyclic tree reference')
        validate_path_length(path)
        tree = repo.get_tree(tree_id)
        entries[path] = {'type': 'dir', 'mode': tree['mode'], 'mtime_ns': tree['mtime_ns'], 'tree': tree_id}
        counts['directories'] += 1
        for entry in tree['entries']:
            full = path + '/' + entry['name'] if path else entry['name']
            validate_path_length(full)
            if entry['type'] == 'dir':
                visit(entry['tree'], full, ancestors + (tree_id,))
            else:
                entries[full] = entry
                counts['files'] += 1
                counts['bytes'] += entry['size']
                counts['chunk_references'] += len(entry['chunks'])
    visit(snapshot['tree'])
    if counts != snapshot['counts']:
        raise IntegrityError('snapshot counts do not match tree contents')
    return snapshot, entries


def list_snapshots(repo):
    result = []
    for sid in repo.snapshot_ids():
        snapshot = repo.get_snapshot(sid)
        result.append({'snapshot': sid, 'created_ns': snapshot['created_ns'],
                       'label': snapshot['label'], 'source_name': snapshot['source_name'],
                       **snapshot['counts']})
    return sorted(result, key=lambda row: (row['created_ns'], row['snapshot']))


def diff(repo, old, new):
    old_id, new_id = repo.resolve(old), repo.resolve(new)
    _, a = load_tree(repo, old_id)
    _, b = load_tree(repo, new_id)
    changes = []
    for path in sorted(a.keys() | b.keys()):
        if path not in a:
            changes.append({'path': path, 'change': 'added', 'type': b[path]['type']})
        elif path not in b:
            changes.append({'path': path, 'change': 'removed', 'type': a[path]['type']})
        elif a[path]['type'] != b[path]['type']:
            changes.append({'path': path, 'change': 'type_changed', 'old_type': a[path]['type'], 'new_type': b[path]['type']})
        else:
            fields = []
            if a[path]['type'] == 'file' and (a[path]['sha256'], a[path]['size']) != (b[path]['sha256'], b[path]['size']):
                fields.append('content')
            fields += [key for key in ('mode', 'mtime_ns') if a[path][key] != b[path][key]]
            if fields:
                changes.append({'path': path, 'change': 'modified', 'fields': fields, 'type': b[path]['type']})
    old_chunks = {chunk['id'] for entry in a.values() if entry['type'] == 'file' for chunk in entry['chunks']}
    new_chunks = [chunk for entry in b.values() if entry['type'] == 'file' for chunk in entry['chunks']]
    unique_new = {c['id']: c['size'] for c in new_chunks if c['id'] not in old_chunks}
    return {'old': old_id, 'new': new_id, 'changes': changes,
            'reused_from_old_bytes': sum(c['size'] for c in new_chunks if c['id'] in old_chunks),
            'not_in_old_unique_raw_bytes': sum(unique_new.values()),
            'new_chunk_references': len(new_chunks)}


def verify(repo, selection=None, all_snapshots=False):
    ids = repo.snapshot_ids() if all_snapshots else [repo.resolve(selection or 'latest')]
    issues, unique_chunks = [], set()
    checked_files = verified_files = checked_bytes = 0
    for sid in ids:
        try:
            snapshot = repo.get_snapshot(sid)
        except (VaultError, OSError) as exc:
            issues.append({'snapshot': sid, 'path': '/', 'kind': 'snapshot', 'object': sid, 'error': str(exc)})
            continue
        observed = {'files': 0, 'directories': 0, 'bytes': 0, 'chunk_references': 0}
        broken_tree = False

        def visit(tree_id, path='', ancestors=()):
            nonlocal checked_files, verified_files, checked_bytes, broken_tree
            try:
                _depth(len(ancestors))
                if tree_id in ancestors:
                    raise IntegrityError('cyclic tree reference')
                validate_path_length(path)
                tree = repo.get_tree(tree_id)
            except (VaultError, OSError) as exc:
                broken_tree = True
                issues.append({'snapshot': sid, 'path': path or '/', 'kind': 'tree', 'object': tree_id, 'error': str(exc)})
                return
            observed['directories'] += 1
            for entry in tree['entries']:
                full = path + '/' + entry['name'] if path else entry['name']
                try:
                    validate_path_length(full)
                except IntegrityError as exc:
                    broken_tree = True
                    issues.append({'snapshot': sid, 'path': full, 'kind': 'path',
                                   'entry_type': entry['type'], 'object': tree_id, 'error': str(exc)})
                    continue
                if entry['type'] == 'dir':
                    visit(entry['tree'], full, ancestors + (tree_id,))
                    continue
                observed['files'] += 1
                observed['bytes'] += entry['size']
                observed['chunk_references'] += len(entry['chunks'])
                checked_files += 1
                sha, offset, good = hashlib.sha256(), 0, True
                for index, chunk in enumerate(entry['chunks']):
                    unique_chunks.add(chunk['id'])
                    try:
                        data = repo.get_object(chunk['id'], chunk['size'])
                        sha.update(data)
                        checked_bytes += len(data)
                    except (VaultError, OSError) as exc:
                        good = False
                        issues.append({'snapshot': sid, 'path': full, 'kind': 'chunk', 'chunk_index': index,
                                       'offset': offset, 'object': chunk['id'], 'error': str(exc)})
                    offset += chunk['size']
                if good:
                    if sha.hexdigest() != entry['sha256']:
                        issues.append({'snapshot': sid, 'path': full, 'kind': 'file',
                                       'expected': entry['sha256'], 'actual': sha.hexdigest(),
                                       'error': 'reconstructed file SHA-256 mismatch'})
                    else:
                        verified_files += 1
        visit(snapshot['tree'])
        if not broken_tree and observed != snapshot['counts']:
            issues.append({'snapshot': sid, 'path': '/', 'kind': 'counts', 'error': 'snapshot counts do not match tree contents'})
    return {'ok': not issues, 'snapshots': len(ids), 'checked_files': checked_files,
            'verified_files': verified_files, 'unique_chunks': len(unique_chunks),
            'checked_reference_bytes': checked_bytes, 'issues': issues}
