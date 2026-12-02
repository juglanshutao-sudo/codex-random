"""Keep input files intact and publish complete UTF-8 outputs."""
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def distinct_output(output, *inputs):
    target = Path(output)
    for item in inputs:
        if item is None:
            continue
        source = Path(item)
        if target.resolve() == source.resolve() or (
                target.exists() and source.exists() and target.samefile(source)):
            raise ValueError(f"output aliases input: {target} and {source}")


@contextmanager
def atomic_text(output, *, create_only=False):
    target = Path(output).resolve()
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                            prefix=f".{target.name}.", delete=False) as f:
        staged = Path(f.name)
        try:
            yield f
            f.flush()
            os.fsync(f.fileno())
            f.close()
            if create_only:
                os.link(staged, target)
            else:
                os.replace(staged, target)
        finally:
            staged.unlink(missing_ok=True)
