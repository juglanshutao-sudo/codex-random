"""Stage output beside each destination, preserving previous files on ordinary I/O failures."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory

try:
    import fcntl
except ImportError:  # Windows does not support POSIX directory locks.
    fcntl = None


def publish(outputs):
    destinations = [Path(path).resolve() for path, _ in outputs]
    if len(set(destinations)) != len(outputs):
        raise ValueError("output paths must be distinct")
    parents = sorted({dest.parent for dest in destinations})
    with ExitStack() as cleanup:
        if fcntl is not None:
            for parent in parents:
                fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
                cleanup.callback(os.close, fd)
                fcntl.flock(fd, fcntl.LOCK_EX)
        work = {p: Path(cleanup.enter_context(TemporaryDirectory(dir=p, prefix=".coset-press-")))
                for p in parents}
        prepared = []
        for n, ((_, content), dest) in enumerate(zip(outputs, destinations)):
            stage = work[dest.parent] / f"{n}.new"
            original = None
            try:
                existing = dest.stat()
            except FileNotFoundError:
                existing = None
            if existing and not stat.S_ISREG(existing.st_mode):
                raise ValueError(f"expected a regular output file: {dest}")
            stage.write_text(content, encoding="utf-8")
            if existing:
                original = work[dest.parent] / f"{n}.old"
                shutil.copy2(dest, original)
                os.chmod(stage, stat.S_IMODE(existing.st_mode))
            prepared.append((dest, stage, original))
        installed = []
        try:
            for dest, stage, original in prepared:
                os.replace(stage, dest)
                installed.append((dest, original))
        except OSError:
            for dest, original in reversed(installed):
                if original is None:
                    dest.unlink()
                else:
                    os.replace(original, dest)
            raise
