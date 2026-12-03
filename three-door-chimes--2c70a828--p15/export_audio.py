"""Prepare the edition in full before replacing any existing WAVs."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import tempfile
import unicodedata
import wave

import numpy as np

MASTER = "three-doors"
CONTROLS = ("A-dry", "B-passage", "C-vacancy")


def validate_names(parts):
    seen = set()
    for name in [MASTER, *CONTROLS, *(part["name"] for part in parts)]:
        if (not isinstance(name, str) or not name.strip() or name in (".", "..")
                or any(c in name for c in '/\\<>:"|?*\0')):
            raise ValueError(f"invalid output name: {name!r}")
        key = unicodedata.normalize("NFC", name).casefold()
        if key in seen:
            raise ValueError(f"duplicate WAV output: {name}.wav")
        seen.add(key)


def write_wave(path, samples, rate):
    with wave.open(str(path), "wb") as target:
        target.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        target.writeframes(np.rint(samples * 32767).astype("<i2").tobytes())


@contextmanager
def writer_lock(out):
    if os.name == "nt":
        # Windows has no flock on a directory descriptor.
        lock = out / ".three-doors-writing"
        lock.mkdir()
        try:
            yield
        finally:
            lock.rmdir()
    else:
        import fcntl
        fd = os.open(out, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


def publish(out, files, rate):
    out = out.absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".three-doors-", dir=out.parent) as tmp:
        stage = Path(tmp)
        backup = stage / "previous"
        backup.mkdir()
        for name, samples in files.items():
            write_wave(stage / name, samples, rate)
        out.mkdir(exist_ok=True)
        with writer_lock(out):
            for name in files:
                path = out / name
                if path.is_symlink() or (path.exists() and not path.is_file()):
                    raise ValueError(f"expected an ordinary output file: {name}")
                if path.exists():
                    shutil.copy2(path, backup / name)
            changed = []
            try:
                for name in files:
                    os.replace(stage / name, out / name)
                    changed.append(name)
            except BaseException:
                for name in reversed(changed):
                    if (backup / name).exists():
                        os.replace(backup / name, out / name)
                    else:
                        (out / name).unlink()
                raise
