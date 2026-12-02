"""Publish completed outputs by replacing a directory entry in one operation."""
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile


def require_distinct(source, destination):
    source, destination = Path(source), Path(destination)
    if (source.resolve() == destination.resolve() or
            (destination.exists() and source.samefile(destination))):
        raise ValueError("input and output refer to the same file")


@contextmanager
def staged(destination):
    destination = Path(destination)
    fd, name = tempfile.mkstemp(prefix=f".{destination.name}.", dir=destination.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        yield temporary
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
