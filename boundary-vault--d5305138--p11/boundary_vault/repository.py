"""Immutable SHA-256 objects and atomic tree/snapshot publication."""
import os
from pathlib import Path
import stat
import struct
import time
import uuid
import zlib

from .chunker import DEFAULT, validate_params
from .errors import IntegrityError, VaultError
from .format import (MAX_TREE, canonical, decode, digest, valid_hash,
                     validate_config, validate_snapshot, validate_tree)
from .fs import (DIR_FLAGS, atomic_write, directory, lock, open_dir,
                 read_regular, remove_owned_tree, rename_noreplace)


def initialize(path, params=None):
    params = validate_params(dict(params or DEFAULT))
    path = Path(path)
    if path.name in ('', '.', '..'):
        raise VaultError('repository must have a new directory name')
    with directory(path.parent) as parent:
        try:
            os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise VaultError('repository path already exists; choose a new directory')
        stage = '.bv-init-' + uuid.uuid4().hex
        os.mkdir(stage, 0o700, dir_fd=parent)
        fd = os.open(stage, DIR_FLAGS, dir_fd=parent)
        try:
            for name in ('objects', 'trees', 'snapshots'):
                os.mkdir(name, 0o700, dir_fd=fd)
                child = os.open(name, DIR_FLAGS, dir_fd=fd)
                os.fsync(child)
                os.close(child)
            config = {'format': 1, 'id': os.urandom(32).hex(), 'chunker': params,
                      'compression': 'zlib6-if-smaller', 'encrypted': False}
            atomic_write(fd, 'config.json', canonical(config), 'config')
            lockfd = os.open('.lock', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd)
            os.fsync(lockfd)
            os.close(lockfd)
            os.fsync(fd)
            rename_noreplace(parent, stage, path.name)
        except BaseException:
            if stage in os.listdir(parent):
                remove_owned_tree(parent, stage)
            raise
        finally:
            os.close(fd)
    return {'repository': str(path), 'format': 1, 'encrypted': False,
            'chunker': params, 'message': 'Local unencrypted snapshot repository initialized.'}


class Repository:
    def __init__(self, path, *, write=False):
        self.path = Path(path)
        self._fds = []
        try:
            self.root = self._keep(open_dir(path))
            lockfd = self._keep(os.open('.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK,
                                       dir_fd=self.root))
            self.lock_fd = lockfd
            if not stat.S_ISREG(os.fstat(lockfd).st_mode):
                raise IntegrityError('repository lock is not a regular file')
            lock(lockfd, write)
            self.config = validate_config(decode(read_regular(self.root, 'config.json', 65536), 'config'))
            self.objects = self._keep(os.open('objects', DIR_FLAGS, dir_fd=self.root))
            self.trees = self._keep(os.open('trees', DIR_FLAGS, dir_fd=self.root))
            self.snapshots = self._keep(os.open('snapshots', DIR_FLAGS, dir_fd=self.root))
            self.write = write
            self.stats = {'new_objects': 0, 'new_object_bytes': 0, 'new_raw_bytes': 0,
                          'reused_bytes': 0, 'new_tree_bytes': 0, 'new_snapshot_bytes': 0,
                          'compression_cpu_seconds': 0.0}
        except BaseException:
            self.close()
            raise

    def _keep(self, fd):
        self._fds.append(fd)
        return fd

    def close(self):
        for fd in reversed(self._fds):
            os.close(fd)
        self._fds.clear()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _require_write(self):
        if not self.write:
            raise VaultError('repository was not opened for writing')

    def _shard(self, identifier, create=False):
        valid_hash(identifier)
        shard = identifier[:2]
        if create:
            try:
                os.mkdir(shard, 0o700, dir_fd=self.objects)
                os.fsync(self.objects)
            except FileExistsError:
                pass
        return os.open(shard, DIR_FLAGS, dir_fd=self.objects)

    def get_object(self, identifier, expected_size=None):
        fd = self._shard(identifier)
        try:
            raw = read_regular(fd, identifier, self.config['chunker']['max'] + 13)
        finally:
            os.close(fd)
        return self.decode_object(raw, identifier, expected_size)

    def decode_object(self, raw, identifier, expected_size=None):
        """Validate an already bounded object buffer, also used by recovery inventory."""
        valid_hash(identifier)
        if len(raw) < 13 or raw[:4] != b'BV01':
            raise IntegrityError('invalid chunk header: ' + identifier)
        codec, size = raw[4], struct.unpack('>Q', raw[5:13])[0]
        if not 1 <= size <= self.config['chunker']['max']:
            raise IntegrityError('invalid chunk length: ' + identifier)
        payload = raw[13:]
        if codec == 0:
            data = payload
        elif codec == 1:
            try:
                decoder = zlib.decompressobj()
                data = decoder.decompress(payload, size + 1)
                if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                    raise IntegrityError('invalid/trailing compressed bytes: ' + identifier)
            except zlib.error as exc:
                raise IntegrityError('cannot decompress chunk: ' + identifier) from exc
        else:
            raise IntegrityError('unknown chunk codec: ' + identifier)
        if len(data) != size or (expected_size is not None and size != expected_size):
            raise IntegrityError('chunk length mismatch: ' + identifier)
        if digest(data) != identifier:
            raise IntegrityError('chunk SHA-256 mismatch: ' + identifier)
        return data

    def put_object(self, data):
        self._require_write()
        if not 1 <= len(data) <= self.config['chunker']['max']:
            raise VaultError('invalid chunk size')
        identifier = digest(data)
        fd = self._shard(identifier, create=True)
        try:
            try:
                os.stat(identifier, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                compression_start = time.process_time()
                compressed = zlib.compress(data, 6)
                self.stats['compression_cpu_seconds'] += time.process_time() - compression_start
                codec = int(len(compressed) < len(data))
                raw = b'BV01' + bytes([codec]) + struct.pack('>Q', len(data)) + (compressed if codec else data)
                inserted = atomic_write(fd, identifier, raw, 'chunk')
            else:
                inserted = False
            if inserted:
                self.stats['new_objects'] += 1
                self.stats['new_object_bytes'] += len(raw)
                self.stats['new_raw_bytes'] += len(data)
            else:
                if self.get_object(identifier, len(data)) != data:
                    raise IntegrityError('digest collision or corrupt existing object: ' + identifier)
                self.stats['reused_bytes'] += len(data)
        finally:
            os.close(fd)
        return {'id': identifier, 'size': len(data)}

    def _put_json(self, parent, value, kind, limit):
        self._require_write()
        raw = canonical(value)
        if len(raw) > limit:
            raise VaultError(f'{kind} metadata exceeds {limit} byte limit')
        identifier = digest(raw)
        name = identifier + '.json'
        try:
            existing = read_regular(parent, name, limit)
        except FileNotFoundError:
            inserted = atomic_write(parent, name, raw, kind)
            if not inserted:
                existing = read_regular(parent, name, limit)
        else:
            inserted = False
        if not inserted and existing != raw:
            raise IntegrityError('corrupt existing ' + kind + ': ' + identifier)
        if inserted:
            self.stats['new_' + kind + '_bytes'] += len(raw)
        return identifier

    def put_tree(self, tree):
        validate_tree(tree, self.config['chunker']['max'])
        return self._put_json(self.trees, tree, 'tree', MAX_TREE)

    def put_snapshot(self, snapshot):
        validate_snapshot(snapshot, self.config)
        return self._put_json(self.snapshots, snapshot, 'snapshot', 1024 * 1024)

    def _get_json(self, parent, identifier, kind, limit):
        valid_hash(identifier)
        raw = read_regular(parent, identifier + '.json', limit)
        if digest(raw) != identifier:
            raise IntegrityError(kind + ' SHA-256 mismatch: ' + identifier)
        return decode(raw, kind)

    def get_tree(self, identifier):
        return validate_tree(self._get_json(self.trees, identifier, 'tree', MAX_TREE),
                             self.config['chunker']['max'])

    def get_snapshot(self, identifier):
        return validate_snapshot(self._get_json(self.snapshots, identifier, 'snapshot', 1024 * 1024),
                                 self.config)

    def snapshot_ids(self):
        ids = []
        for name in sorted(os.listdir(self.snapshots)):
            if name.startswith('.tmp-'):
                continue
            if not name.endswith('.json'):
                raise IntegrityError('unexpected snapshot entry: ' + name)
            ids.append(valid_hash(name[:-5]))
        return ids

    def resolve(self, query):
        ids = self.snapshot_ids()
        if query == 'latest':
            if not ids:
                raise VaultError('repository has no snapshots')
            return max(ids, key=lambda sid: (self.get_snapshot(sid)['created_ns'], sid))
        if not isinstance(query, str) or not 8 <= len(query) <= 64 or any(c not in '0123456789abcdef' for c in query):
            raise VaultError('snapshot must be latest or a unique hexadecimal ID prefix of at least 8 characters')
        matching = [sid for sid in ids if sid.startswith(query)]
        if len(matching) != 1:
            raise VaultError('snapshot ID not found or prefix is ambiguous')
        return matching[0]
