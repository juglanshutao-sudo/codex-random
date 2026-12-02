"""Stage output files and restore the previous generation after a failed replacement."""
from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import shutil
import sys
import tempfile

if os.name == "posix":
    import fcntl


def resolved(path):
    try:
        return Path(path).resolve()
    except RuntimeError as exc:
        raise ValueError(f"cannot resolve {path}: {exc}") from exc


@contextmanager
def locked_parents(paths, *, exclusive):
    """Cooperating POSIX commands lock parents by inode in a consistent order."""
    with ExitStack() as stack:
        if os.name == "posix":
            dirs = {}
            for path in paths:
                parent = resolved(path).parent
                stat = parent.stat()
                dirs[stat.st_dev, stat.st_ino] = parent
            for _, parent in sorted(dirs.items()):
                fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
                stack.callback(os.close, fd)
                fcntl.flock(fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        yield


def guard_paths(targets, inputs):
    seen_paths = {resolved(p) for p in inputs if p is not None}
    seen_files = set()
    for path in seen_paths:
        if path.exists():
            s = path.stat()
            seen_files.add((s.st_dev, s.st_ino))
    for path in targets:
        if path in seen_paths:
            raise ValueError("output aliases another output or an input")
        seen_paths.add(path)
        if path.exists():
            if not path.is_file():
                raise ValueError(f"output must be a regular file: {path}")
            s = path.stat()
            if (s.st_dev, s.st_ino) in seen_files:
                raise ValueError("output aliases another output or an input")
            seen_files.add((s.st_dev, s.st_ino))


def publish(files, inputs, stdout_data=None):
    """Preflight and stage everything before publishing any destination."""
    files = [(resolved(path), data) for path, data in files]
    targets = [path for path, _ in files]
    with locked_parents(targets, exclusive=True):
        guard_paths(targets, inputs)
        staged = []
        installed = []
        keep = set()
        try:
            for path, data in files:
                folder = Path(tempfile.mkdtemp(dir=path.parent, prefix=".typecase-"))
                staged.append((path, folder))
                with (folder / "new").open("xb") as out:
                    os.chmod(folder / "new", 0o600)
                    out.write(data)
                if len(files) > 1 and path.exists():
                    # Same-filesystem links preserve existing bytes and permissions.
                    try:
                        os.link(path, folder / "old")
                    except OSError:
                        shutil.copy2(path, folder / "old")
            if stdout_data is not None:
                sys.stdout.buffer.write(stdout_data)
                sys.stdout.buffer.flush()
            for path, folder in staged:
                os.replace(folder / "new", path)
                installed.append((path, folder))
        except OSError as exc:
            failed = []
            for path, folder in reversed(installed):
                try:
                    if (folder / "old").exists():
                        os.replace(folder / "old", path)
                    else:
                        path.unlink()
                except OSError as recovery:
                    keep.add(folder)
                    failed.append(f"{path} (recovery folder {folder}): {recovery}")
            if failed:
                raise OSError("could not restore " + ", ".join(failed)) from exc
            raise
        finally:
            for _, folder in staged:
                if folder not in keep:
                    shutil.rmtree(folder)
