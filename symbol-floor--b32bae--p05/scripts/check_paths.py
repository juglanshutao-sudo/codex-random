"""Run destructive V1 examples only against disposable copies, then verify preservation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def command(directory, *args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "floor.py"), *args],
                          cwd=directory, text=True, capture_output=True)


def check(case, baseline):
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        shutil.copytree(ROOT / "fixtures/architectures", d, dirs_exist_ok=True)
        left, right = "arm64.json", "amd64.json"
        (d/"report").write_text("previous report\n")
        (d/"alias").symlink_to("revised.symbols")
        os.link(d/"x86.refs.json", d/"hard")
        (d/"nested").mkdir()
        pair = {"output-output": ("report", "report"), "output-lexical": ("report", "nested/../report"),
                "left-scenario": (left, "report"), "right-manifest-hardlink": ("report", "hard"),
                "include-symlink": ("report", "alias"), "root-snapshot": ("B.symbols", "report"),
                "invalid-second-parent": ("report", "absent/out")}
        out1, out2 = pair[case]
        names = [p for p in d.iterdir() if p.is_file()]
        previous = {p.name:digest(p) for p in names}
        run = command(d, "compare", left, right, "--json", out1, "--text", out2)
        changed = [p.name for p in names if previous[p.name] != digest(p)]
        retry = command(d, "compare", left, right).returncode
        record = dict(case=case, json=out1, text=out2, status=run.returncode, changed=sorted(changed),
                      retry=retry, stderr=run.stderr.strip().replace(str(d), "<fixture>"))
        print(json.dumps(record))
        if not baseline:
            assert run.returncode == 1 and not changed and retry == 0, record
            if case != "invalid-second-parent":
                assert "conflict" in run.stderr and "--" in run.stderr, record


if __name__ == "__main__":
    for case in ("output-output","output-lexical","left-scenario","right-manifest-hardlink",
                 "include-symlink","root-snapshot","invalid-second-parent"):
        check(case, "--baseline" in sys.argv)
