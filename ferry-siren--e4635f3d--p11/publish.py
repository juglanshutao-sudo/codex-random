"""Publish an edition only after every artifact was written, without touching the old files."""
import ctypes
import errno
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from contextlib import contextmanager


def exchange(a, b):
    """Atomically exchange nonempty directories on Linux and macOS when supported."""
    libc = ctypes.CDLL(None, use_errno=True)
    names = (os.fsencode(a), os.fsencode(b))
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, names[0], -100, names[1], 2)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(*names, 2)
    else:
        return False
    if result != 0:
        code = ctypes.get_errno()
        if code in {errno.ENOSYS, errno.EINVAL, errno.ENOTSUP}:
            return False
        raise OSError(code, os.strerror(code))
    return True


def previous_outputs(dest):
    """A valid previous edition records its owned paths. Preserve all other entries."""
    manifest = dest/"edition.json"
    if not manifest.is_file() or manifest.is_symlink():
        return set()
    info = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(info, dict) or info.get("format") != "ferry-siren-1":
        raise ValueError("目标中的 edition.json 不属于孔盘版本，请选用另一个输出路径")
    return set(info["files"])


def preserve(source, target):
    if source.is_symlink():
        target.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
    elif source.is_dir():
        shutil.copytree(source, target, symlinks=True)
    else:
        shutil.copy2(source, target)


@contextmanager
def exclusive_writer(parent):
    # Directory locking leaves no lock file in the release or its parent.
    if os.name == "posix":
        import fcntl
        descriptor = os.open(parent, os.O_RDONLY)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            os.close(descriptor)
    else:
        yield


def publish(stage, dest, work):
    with exclusive_writer(dest.parent):
        if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            raise ValueError("目标应为普通目录")
        if not dest.exists():
            os.replace(stage, dest)
            return
        old = previous_outputs(dest)
        for entry in dest.iterdir():
            new_file = stage/entry.name
            if new_file.exists():
                if entry.is_dir() and not entry.is_symlink():
                    raise ValueError(f"输出文件名与已有目录冲突：{entry.name}")
            elif entry.name not in old:
                preserve(entry, new_file)
        shutil.copystat(dest, stage)
        if exchange(stage, dest):
            return
        # Portable fallback for ordinary filesystem exceptions on non-exchange volumes.
        backup = work/"previous"
        os.replace(dest, backup)
        try:
            os.replace(stage, dest)
        except BaseException:
            os.replace(backup, dest)
            raise


@contextmanager
def edition_target(dest):
    dest = Path(os.path.abspath(dest))
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.parent == dest:
        raise ValueError("输出路径需要包含版本目录名")
    with tempfile.TemporaryDirectory(prefix=".ferry-edition-", dir=dest.parent) as directory:
        work = Path(directory)
        stage = work/"complete"
        stage.mkdir()
        yield stage
        publish(stage, dest, work)
