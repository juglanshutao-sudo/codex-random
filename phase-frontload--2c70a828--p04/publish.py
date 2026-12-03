"""Generate into a sibling staging area, then replace a complete result directory."""
from contextlib import contextmanager
import ctypes
import errno
import os
from pathlib import Path
import shutil
import sys
import tempfile


def exchange_linux(left, right):
    """One atomic switch for readers and writers on supporting Linux filesystems."""
    if not sys.platform.startswith("linux"):
        return False
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        return False
    rc = rename(-100, os.fsencode(left), -100, os.fsencode(right), 2)
    if rc == 0:
        return True
    code = ctypes.get_errno()
    if code in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
        return False
    raise OSError(code, os.strerror(code))


@contextmanager
def output_bundle(destination):
    """Keep previous runs intact on generation failure or a failed install."""
    target = Path(destination).absolute()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".phase-staging-", dir=target.parent) as td:
        stage = Path(td)/"new"
        stage.mkdir()
        yield stage
        # Serialize publication across processes. Computation itself stays concurrent.
        lock = target.parent/("." + target.name + ".publish-lock")
        lock.mkdir()
        try:
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                raise ValueError("output must be a directory, not a file or symbolic link")
            if not target.exists():
                stage.rename(target)
                return
            old = {p.name for p in target.iterdir()}
            if old and ("summary.json" not in old or old - {p.name for p in stage.iterdir()}
                        or any(not p.is_file() or p.is_symlink() for p in target.iterdir())):
                raise ValueError("existing output contains other files; choose a fresh output directory")
            if exchange_linux(stage,target):
                return
            # Fallback for systems without directory exchange. No partially generated
            # directory is installed. The old directory has a recoverable sibling name.
            backup = Path(tempfile.mkdtemp(prefix=".phase-previous-",dir=target.parent))
            backup.rmdir()
            target.rename(backup)
            try:
                stage.rename(target)
            except BaseException:
                backup.rename(target)
                raise
            shutil.rmtree(backup)
        finally:
            lock.rmdir()
