"""Publish report outputs only after validating destinations and staging every file."""
from contextlib import ExitStack
import os
from pathlib import Path
import stat
import shutil
from tempfile import mkdtemp


def identity(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return ("path", path.resolve())
    return ("inode", info.st_dev, info.st_ino)


def publish(outputs, inputs):
    if not outputs:
        return
    occupied = {identity(path): (label, path) for label, path in inputs}
    targets = []
    for label, path, content in outputs:
        key = identity(path)
        if key in occupied:
            previous, other = occupied[key]
            raise ValueError(f"path conflict: {label} ({path}) and {previous} ({other})")
        occupied[key] = (label, path)
        target = path.resolve()
        if not target.parent.is_dir():
            raise ValueError(f"{label}: destination directory does not exist: {path.parent}")
        if target.exists() and not stat.S_ISREG(target.stat().st_mode):
            raise ValueError(f"{label}: destination must be a regular file: {path}")
        targets.append((target, content))

    with ExitStack() as cleanup:
        staged = []
        for target, content in targets:
            folder = Path(mkdtemp(prefix='.symbol-floor-', dir=target.parent))
            cleanup.callback(shutil.rmtree, folder)
            new = folder / "new"
            new.touch(mode=0o600, exist_ok=False)
            new.write_text(content)
            previous = None
            if target.exists():
                previous = folder / "previous"
                os.link(target, previous)
            staged.append((target, new, previous))
        published = []
        try:
            for target, new, previous in staged:
                new.replace(target)
                published.append((target, previous))
        except BaseException:
            failures = []
            for target, previous in reversed(published):
                try:
                    if previous is None:
                        target.unlink()
                    else:
                        previous.replace(target)
                except OSError as exc:
                    failures.append(f"{target}: {exc}; previous file: {previous}")
            if failures:
                # Keep backups on disk if the OS also refuses restoration.
                cleanup.pop_all()
                raise OSError("restore failed: " + ", ".join(failures))
            raise
