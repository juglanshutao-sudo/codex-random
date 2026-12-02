"""Regenerate the patch and instrumented trace in a temporary checkout."""
import difflib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def patch(old, new):
    before = (HERE / "before" / old).read_text().splitlines(True) if old else []
    after = (HERE / "after" / new).read_text().splitlines(True)
    return "".join(difflib.unified_diff(before, after, "a/" + old if old else "/dev/null",
                                        "b/" + new, n=1))


def main():
    diff = ("diff --git a/priority.py b/severity.py\nrename from priority.py\n"
            "rename to severity.py\n" + patch("priority.py", "severity.py") +
            "diff --git a/retry_window.py b/retry_window.py\nnew file mode 100644\n" +
            patch(None, "retry_window.py"))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(HERE / "after", work, dirs_exist_ok=True)
        shutil.copy(HERE / "check_run.py", work)
        settings = {"cwd": work, "check": True, "env": dict(os.environ, PYTHONDONTWRITEBYTECODE="1")}
        subprocess.run([sys.executable, "-m", "coverage", "run", "--include=severity.py", "check_run.py"], **settings)
        subprocess.run([sys.executable, "-m", "coverage", "lcov", "-o", "sample.info"], **settings)
        (HERE / "run.info").write_bytes((work / "sample.info").read_bytes())
    (HERE / "change.patch").write_text(diff)


if __name__ == "__main__":
    main()
