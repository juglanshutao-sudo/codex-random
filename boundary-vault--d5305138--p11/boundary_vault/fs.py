"""Linux directory-fd anchored IO and durable, no-replacement publication."""
from contextlib import contextmanager
import ctypes
import errno
import fcntl
import os
from pathlib import Path
import stat
import sys
import uuid

from .errors import BusyError, IntegrityError, VaultError

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def require_platform():
    if not sys.platform.startswith('linux'):
        raise VaultError('this release requires Linux local-filesystem semantics')


def open_dir(path):
    require_platform()
    path = Path(path)
    fd = os.open('/' if path.is_absolute() else '.', DIR_FLAGS)
    try:
        for part in path.parts:
            if part in ('/', '.'):
                continue
            nxt = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def directory(path):
    fd = open_dir(path)
    try:
        yield fd
    finally:
        os.close(fd)


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def safe_name(name):
    if (not isinstance(name, str) or not name or name in ('.', '..') or
            any(c in name for c in ('/', '\\', ':', '\0')) or
            any(0xD800 <= ord(c) <= 0xDFFF for c in name) or len(name.encode('utf-8')) > 255):
        raise IntegrityError(f'unsupported or unsafe path component: {name!r}')
    return name


def read_regular(parent_fd, name, limit):
    fd = os.open(name, FILE_FLAGS, dir_fd=parent_fd)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise IntegrityError(f'expected a regular repository file: {name}')
        if info.st_size > limit:
            raise IntegrityError(f'repository file is too large: {name}')
        chunks = bytearray()
        while True:
            data = os.read(fd, min(65536, limit + 1 - len(chunks)))
            if not data:
                break
            chunks.extend(data)
            if len(chunks) > limit:
                raise IntegrityError(f'repository file exceeds limit: {name}')
        if signature(info) != signature(os.fstat(fd)):
            raise IntegrityError(f'repository file changed during reading: {name}')
        return bytes(chunks)
    finally:
        os.close(fd)


def fault(point):
    """Documented crash-probe switch. A real abrupt process exit, not an exception."""
    if os.environ.get('BOUNDARY_VAULT_FAULT') == point:
        os.write(2, ('fault injection: ' + point + '\n').encode())
        os._exit(86)


def atomic_write(parent_fd, name, data, kind):
    temporary = '.tmp-' + uuid.uuid4().hex
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=parent_fd)
    try:
        with os.fdopen(fd, 'wb', closefd=True) as file:
            file.write(data)
            file.flush()
            os.fchmod(file.fileno(), 0o400)
            os.fsync(file.fileno())
        fault(kind + '_temp_fsync')
        try:
            os.link(temporary, name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd,
                    follow_symlinks=False)
        except FileExistsError:
            return False
        os.fsync(parent_fd)
        fault(kind + '_published')
        return True
    finally:
        try:
            os.unlink(temporary, dir_fd=parent_fd)
            os.fsync(parent_fd)
        except FileNotFoundError:
            pass


def rename_noreplace(parent_fd, source, target):
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        function = libc.renameat2
    except AttributeError as exc:
        raise VaultError('renameat2(RENAME_NOREPLACE) is required') from exc
    function.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                         ctypes.c_char_p, ctypes.c_uint)
    function.restype = ctypes.c_int
    if function(parent_fd, os.fsencode(source), parent_fd, os.fsencode(target), 1):
        code = ctypes.get_errno()
        if code == errno.EEXIST:
            raise VaultError('destination already exists; choose a new directory')
        raise OSError(code, os.strerror(code), target)
    os.fsync(parent_fd)


def remove_owned_tree(parent_fd, name):
    """Remove only our private staging tree, never following links."""
    os.chmod(name, 0o700, dir_fd=parent_fd, follow_symlinks=False)
    fd = os.open(name, DIR_FLAGS, dir_fd=parent_fd)
    try:
        for child in os.listdir(fd):
            info = os.stat(child, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                remove_owned_tree(fd, child)
            else:
                os.unlink(child, dir_fd=fd)
    finally:
        os.close(fd)
    os.rmdir(name, dir_fd=parent_fd)


def lock(fd, exclusive):
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        raise BusyError('repository is in use; retry after the current command finishes') from exc


def paths_overlap(a, b):
    a, b = os.path.realpath(a), os.path.realpath(b)
    common = os.path.commonpath((a, b))
    return common == a or common == b
