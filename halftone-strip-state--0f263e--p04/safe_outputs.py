"""Prepare a file group privately, then replace its independent destination paths."""
from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def aliases(left, right):
    if left.resolve() == right.resolve():
        return True
    try:
        return left.samefile(right)
    except FileNotFoundError:
        return False


@contextmanager
def output_group(inputs, outputs):
    """Reject path/inode aliases before opening outputs. Roll back commit errors."""
    outputs = [Path(p) for p in outputs if p is not None]
    seen = [Path(p) for p in inputs if p is not None]
    for path in outputs:
        if any(aliases(path, other) for other in seen):
            raise ValueError(f'output path aliases an input or another output: {path}')
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f'output must be a regular file: {path}')
        seen.append(path)
    with ExitStack() as stack:
        staging = {}
        backups = {}
        for dest in outputs:
            directory = Path(stack.enter_context(TemporaryDirectory(prefix='.strip-stage-', dir=dest.parent)))
            staging[dest] = directory/'new'
            if dest.exists():
                backups[dest] = directory/'old'
                os.link(dest, backups[dest])
        yield staging
        committed = []
        try:
            for dest in outputs:
                os.replace(staging[dest], dest)
                committed.append(dest)
        except OSError:
            for dest in reversed(committed):
                if dest in backups:
                    os.replace(backups[dest],dest)
                else:
                    dest.unlink()
            raise
