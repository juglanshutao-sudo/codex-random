#!/usr/bin/env python3
"""Run the seven-commit example without leaving a repository on disk."""
from pathlib import Path
import subprocess
import sys
import tempfile

from examples.make_repo import make_repo

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="byline-demo-") as temp:
    repo = Path(temp) / "release"
    make_repo(repo)
    cmd = [sys.executable, "-B", root / "run.py", "--repo", repo,
           "--before", root / "examples/before.mailmap",
           "--after", root / "examples/after.mailmap"]
    sys.exit(subprocess.call(cmd))
