"""Publish finished exports, restoring their previous names on a failed rename."""
from contextlib import ExitStack
import os
from pathlib import Path
import stat
import tempfile


def publish(files):
    if not files:
        return
    backups, published = {}, []
    with ExitStack() as locks:
        if os.name == "posix":
            import fcntl
            for parent in sorted({p.parent.resolve() for _, p in files}):
                fd = os.open(parent, os.O_RDONLY)
                locks.callback(os.close, fd)
                fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            for _, dest in files:
                try:
                    mode = dest.lstat().st_mode
                except FileNotFoundError:
                    backups[dest] = None
                    continue
                if not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)):
                    raise ValueError(f"output target must be a regular file or symlink: {dest}")
                folder = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".loom-backup-"))
                backup = folder / "previous"
                try:
                    os.link(dest, backup, follow_symlinks=False)
                except OSError:
                    folder.rmdir()
                    raise
                backups[dest] = backup
            for staged, dest in files:
                os.replace(staged, dest)
                published.append(dest)
        except OSError as failure:
            problems = []
            for dest in reversed(published):
                backup = backups[dest]
                try:
                    if backup is None:
                        dest.unlink()
                    else:
                        os.replace(backup, dest)
                except OSError as recovery:
                    backups.pop(dest)
                    problems.append(f"{dest}: {recovery}; prior version: {backup}")
            if problems:
                raise OSError(f"publish failed: {failure}; rollback requires attention: " + ", ".join(problems)) from failure
            raise
        finally:
            for backup in backups.values():
                if backup:
                    backup.unlink(missing_ok=True)
                    backup.parent.rmdir()
