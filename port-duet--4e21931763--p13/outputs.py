"""Stage all CLI outputs before atomically replacing individual destination files."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

try:
    import fcntl
except ImportError:  # Non-POSIX platforms still stage and roll back each invocation.
    fcntl = None

from netcore import NetError, insist


@dataclass
class Staged:
    target: Path
    folder: Path
    existed: bool


def identity(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return info.st_dev, info.st_ino


def destinations(inputs, outputs):
    """Compare both location and existing inode, including aliases across directories."""
    locations = {Path(p).resolve(strict=True) for p in inputs}
    inodes = {identity(p) for p in locations}
    planned = []
    for path, value in outputs:
        if path is None:
            continue
        raw = Path(path)
        insist(raw.parent.is_dir(), f"output parent is not a directory: {raw.parent}")
        try:
            target = raw.resolve(strict=raw.is_symlink())
        except RuntimeError as exc:
            raise NetError(f"invalid output link: {raw}") from exc
        inode = identity(target)
        insist(target not in locations and (inode is None or inode not in inodes),
               f"output aliases an input or another output: {raw}")
        if inode is not None:
            insist(target.is_file(), f"output is not a regular file: {raw}")
            insist(os.access(target, os.W_OK), f"output is not writable: {raw}")
            inodes.add(inode)
        locations.add(target)
        planned.append((target, value))
    return planned


@contextmanager
def lock_parents(planned):
    # Only processes using this writer participate. No lock files in user directories.
    with ExitStack() as cleanup:
        if fcntl is not None:
            parents = {identity(target.parent): target.parent for target, _ in planned}
            for _, folder in sorted(parents.items()):
                fd = os.open(folder, os.O_RDONLY)
                cleanup.callback(os.close, fd)
                fcntl.flock(fd, fcntl.LOCK_EX)
        yield


def save(inputs, outputs):
    planned = destinations(inputs, outputs)
    with lock_parents(planned):
        # A preceding writer may have created a formerly absent output.
        publish(destinations(inputs, outputs))


def publish(planned):
    staged, published = [], []
    keep = set()
    try:
        for target, value in planned:
            folder = Path(tempfile.mkdtemp(prefix=".port-duet-", dir=target.parent))
            item = Staged(target, folder, target.exists())
            staged.append(item)
            with (folder / "new").open("x", encoding="utf-8") as out:
                json.dump(value, out, ensure_ascii=False, indent=2)
                out.write("\n")
            if item.existed:
                mode = target.stat().st_mode
                os.chmod(folder / "new", stat.S_IMODE(mode))
                try:
                    os.link(target, folder / "original")
                except OSError:
                    shutil.copy2(target, folder / "original")
        for item in staged:
            os.replace(item.folder / "new", item.target)
            published.append(item)
    except BaseException:
        for item in reversed(published):
            try:
                if item.existed:
                    os.replace(item.folder / "original", item.target)
                else:
                    item.target.unlink()
            except OSError:
                keep.add(item.folder)
        if keep:
            raise NetError("could not restore every output; retained recovery copies at "
                           + ", ".join(str(p) for p in sorted(keep)))
        raise
    finally:
        for item in staged:
            if item.folder not in keep:
                shutil.rmtree(item.folder)
