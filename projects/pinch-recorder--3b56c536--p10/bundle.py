"""Serialize POSIX writers, stage a complete generation, and undo failed replacements."""
import fcntl
import os
import shutil
import tempfile
from pathlib import Path


def publish(out, files):
    out.mkdir(parents=True, exist_ok=True)
    directory = os.open(out, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        for name in files:
            target = out / name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise ValueError(f"output {name} must be a regular file")
        with tempfile.TemporaryDirectory(prefix=".pinch-", dir=out) as tmp:
            stage = Path(tmp)
            backups = stage / "previous"
            backups.mkdir()
            for name, content in files.items():
                (stage/name).write_text(content, encoding="utf8", newline="")
                if (out/name).exists():
                    shutil.copy2(out/name, backups/name)
            changed = []
            try:
                for name in files:
                    os.replace(stage/name, out/name)
                    changed.append(name)
            except BaseException:
                for name in reversed(changed):
                    if (backups/name).exists():
                        os.replace(backups/name, out/name)
                    else:
                        (out/name).unlink()
                raise
    finally:
        os.close(directory)
