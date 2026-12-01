"""Publish a complete run directory without modifying any previous results."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def new_run(destination):
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"output already exists: {destination}; choose a new directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".compass-") as temporary:
        prepared = Path(temporary) / "results"
        prepared.mkdir()
        yield prepared
        prepared.rename(destination)
