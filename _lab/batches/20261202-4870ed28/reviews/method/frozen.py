"""Read a recorded project tree from Git into a disposable review directory."""
import contextlib
import csv
import os
from pathlib import Path
import platform
import subprocess
import sys

import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
TREES = {
    "P01": ("1365eab24d3d32966e9dfce4c48ca516eeae61ca", "stop-count--4870ed28--p01"),
    "P02": ("1ae77ec11fdd5bccfa2f42ee9997c055d67d6d40", "pairflip-ledger--4870ed28--p02"),
    "P03": ("e76e7897c0bc32ccfa8e318399656c3a7278f71f", "count-canopy--4870ed28--p03"),
    "P04": ("e76e7897c0bc32ccfa8e318399656c3a7278f71f", "period-braid--4870ed28--p04"),
}


@contextlib.contextmanager
def frozen(project):
    commit, name = TREES[project]
    print("reviewer=/root/review_method", "batch=20261202-4870ed28", "project=" + project)
    print("version=" + commit, "python=" + platform.python_version(), flush=True)
    env = {**os.environ, "GIT_NO_LAZY_FETCH":"1", "GIT_OPTIONAL_LOCKS":"0"}
    tree = subprocess.check_output(["git", "ls-tree", "-r", commit + ":" + name], cwd=REPO, env=env)
    with tempfile.TemporaryDirectory(dir=HERE/project) as temp:
        for raw in tree.decode().splitlines():
            attrs, rel = raw.split("\t")
            mode, kind, oid = attrs.split()
            assert mode in ("100644","100755") and kind == "blob"
            dest = Path(temp)/name/rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.check_output(["git","cat-file","blob",oid], cwd=REPO, env=env))
        yield Path(temp)/name


def cli(project, *args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=project,
                          capture_output=True, text=True, check=False)


def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))
