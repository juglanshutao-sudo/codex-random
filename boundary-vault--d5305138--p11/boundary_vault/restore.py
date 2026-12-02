"""Restore verified bytes to a private staging tree, then publish a new target."""
import hashlib
import os
from pathlib import Path
import uuid

from .errors import IntegrityError, VaultError
from .fs import (DIR_FLAGS, directory, paths_overlap, remove_owned_tree,
                 rename_noreplace, safe_name)
from .snapshots import load_tree


def restore(repo, selection, target):
    sid = repo.resolve(selection)
    snapshot, _ = load_tree(repo, sid)  # All names/schemas/counts before any write.
    target = Path(target)
    safe_name(target.name)
    if paths_overlap(target, repo.path):
        raise VaultError('restore target and repository must not contain one another')
    files, total = 0, 0

    def finish_metadata(fd, value):
        os.fchmod(fd, value['mode'])
        os.utime(fd, ns=(value['mtime_ns'], value['mtime_ns']))
        os.fsync(fd)

    def visit(tree_id, fd):
        nonlocal files, total
        tree = repo.get_tree(tree_id)
        for entry in tree['entries']:
            name = entry['name']
            if entry['type'] == 'dir':
                os.mkdir(name, 0o700, dir_fd=fd)
                child = os.open(name, DIR_FLAGS, dir_fd=fd)
                try:
                    visit(entry['tree'], child)
                finally:
                    os.close(child)
            else:
                out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                              0o600, dir_fd=fd)
                sha, size = hashlib.sha256(), 0
                with os.fdopen(out, 'wb') as file:
                    for chunk in entry['chunks']:
                        data = repo.get_object(chunk['id'], chunk['size'])
                        file.write(data)
                        sha.update(data)
                        size += len(data)
                    if size != entry['size'] or sha.hexdigest() != entry['sha256']:
                        raise IntegrityError('reconstructed file SHA-256/size mismatch: ' + name)
                    file.flush()
                    finish_metadata(file.fileno(), entry)
                files += 1
                total += size
        finish_metadata(fd, tree)

    with directory(target.parent) as parent:
        try:
            os.stat(target.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise VaultError('restore destination already exists; choose a new directory')
        staging = '.bv-restore-' + uuid.uuid4().hex
        os.mkdir(staging, 0o700, dir_fd=parent)
        fd = os.open(staging, DIR_FLAGS, dir_fd=parent)
        published = False
        try:
            visit(snapshot['tree'], fd)
            rename_noreplace(parent, staging, target.name)
            published = True
        finally:
            os.close(fd)
            if not published:
                remove_owned_tree(parent, staging)
                os.fsync(parent)
    return {'snapshot': sid, 'target': str(target), 'files': files, 'bytes': total,
            'verified': True, 'published': True}
