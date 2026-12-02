"""Run three reference tools against the same handoff used by tools/specimen.py."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from specimen import make_trees


def run(args, cwd, codes):
    result = subprocess.run(args, cwd=cwd, env={**os.environ, "LC_ALL":"C.UTF-8"},
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print("$", " ".join(args))
    print(result.stdout.rstrip())
    print(f"[status {result.returncode}]")
    assert result.returncode in codes
    return result.stdout


with TemporaryDirectory() as tmp:
    work = Path(tmp)
    before, after = make_trees(work)
    for app in ("git","diff","sha256sum"):
        out = subprocess.check_output([app, "--version"], text=True)
        print(out.splitlines()[0])
    run(["git","-c","core.quotepath=false","diff","--no-index","-M100%",
         "--name-status","intake","catalogued"], work, [1])
    run(["diff","--brief","--recursive","--no-dereference","intake","catalogued"], work,[1])
    names = sorted(str(f.relative_to(before)) for f in before.rglob("*")
                   if not f.is_symlink() and f.is_file())
    stored = run(["sha256sum", "--", *names], before, [0])
    (work / "manifest.sha256").write_text(stored, encoding="utf-8")
    run(["sha256sum","--check","../manifest.sha256"], after, [1])
