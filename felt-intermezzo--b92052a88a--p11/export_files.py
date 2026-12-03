"""Stage a set of related files and restore the previous set on publication errors."""
import os
import shutil
from contextlib import contextmanager
from pathlib import Path

LOCK_NAME = ".felt-intermezzo-writing"


def preflight(paths, inputs):
    paths = [*paths, *(Path(p).resolve() for p in inputs)]
    identities = set()
    for path in paths:
        if LOCK_NAME in path.parts:
            raise ValueError(f"{LOCK_NAME} is reserved for exports")
        if path.exists():
            if not path.is_file():
                raise ValueError(f"expected a regular file: {path}")
            st = path.stat()
            identity = (st.st_dev, st.st_ino)
            if identity in identities:
                raise ValueError("score and output files must be distinct")
            identities.add(identity)
    if len(paths) != len(set(paths)):
        raise ValueError("score and output files must be distinct")
    if any(parent in paths for path in paths for parent in path.parents):
        raise ValueError("one output would need another file as its directory")


@contextmanager
def export_set(destinations, *, inputs=()):
    """Yield temporary paths indexed by caller labels; publish only on normal exit.

    Directory locks serialize overlapping exports and also retain recovery files
    if the OS interrupts restoration. Individual renames are atomic.
    """
    paths = {label: Path(value).resolve() for label, value in destinations.items()}
    parents = sorted({path.parent for path in paths.values()})
    preflight(paths.values(), inputs)
    locks = []
    keep_recovery = False
    try:
        for parent in parents:
            parent.mkdir(parents=True, exist_ok=True)
            lock = parent / LOCK_NAME
            try:
                lock.mkdir()
            except FileExistsError:
                raise ValueError(f"export directory in use; check {lock}") from None
            locks.append(lock)
        preflight(paths.values(), inputs)
        staged = {}
        backups = {}
        for index, (label, path) in enumerate(paths.items()):
            directory = path.parent / LOCK_NAME
            staged[label] = directory / f"new-{index}{path.suffix}"
            if path.exists():
                backup = directory / f"old-{index}{path.suffix}"
                shutil.copy2(path, backup)
                backups[label] = backup
        yield staged
        for label, stage in staged.items():
            if not stage.is_file():
                raise OSError(f"missing staged product: {label}")
        published = []
        try:
            for label, path in paths.items():
                os.replace(staged[label], path)
                published.append(label)
        except BaseException:
            try:
                for label in reversed(published):
                    if label in backups:
                        os.replace(backups[label], paths[label])
                    else:
                        paths[label].unlink()
            except OSError as exc:
                keep_recovery = True
                raise OSError(f"restore failed; recover prior files from {locks}") from exc
            raise
    finally:
        if not keep_recovery:
            for directory in reversed(locks):
                shutil.rmtree(directory)
