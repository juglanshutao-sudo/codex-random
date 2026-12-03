"""Use the real compiler, lookup and runtime for both sides of a change."""
from pathlib import Path
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()


def run(args, env=None):
    args = list(map(str, args))
    print("$", shlex.join(args))
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    print(p.stdout, p.stderr, "exit", p.returncode)
    return p


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    run(["tic", "-V"])
    before = project / "examples/before.ti"
    after = project / "examples/after.ti"
    cli = [sys.executable, "-B", project / "run.py"]
    run([*cli, before, after, "--term", "ci-site", "--term", "ci-kiosk", "--cap", "cols", "--cap", "bel"])
    dbs = []
    for index, source in enumerate([before, after]):
        db = root / str(index)
        db.mkdir()
        dbs.append(db)
        run(["tic", "-x", "-o", db, source]).check_returncode()
        for name in ["ci-site", "ci-kiosk"]:
            for cap in ["cols", "bel"]:
                command = ["tput", "-T", name, cap]
                got = subprocess.run(command, env={**os.environ, "TERMINFO": str(db)},
                                     capture_output=True)
                print("tput", index, name, cap, "bytes=", got.stdout.hex(), "rc=", got.returncode)
    for name in ["ci-site", "ci-kiosk"]:
        run(["infocmp", "-d", "-x", "-A", dbs[0], "-B", dbs[1], name, name])
    missing = root / "missing.ti"
    missing.write_text("rr-site|site terminal,\n use=no-such-term,\n")
    assert run([*cli, before, missing]).returncode == 2
    assert run([*cli, before, after, "--term", "rr-absent"]).returncode == 2
    text = "".join(f"rr-{n}|sample terminal {n},\n cols#{80+n},\n" for n in range(64))
    a, b = root / "old.ti", root / "new.ti"
    a.write_text(text)
    b.write_text(text.replace("cols#80", "cols#200", 1))
    wrapper, logfile = root / "infocmp", root / "calls"
    actual = shutil.which("infocmp")
    wrapper.write_text('#!/bin/sh\necho "$*" >> ' + shlex.quote(str(logfile)) +
                       '\nexec ' + shlex.quote(actual) + ' "$@"\n')
    wrapper.chmod(0o755)
    out = run([*cli, a, b, "--term", "rr-0", "--cap", "cols"],
              env={**os.environ, "PATH": str(root) + os.pathsep + os.environ["PATH"]})
    out.check_returncode()
    calls = logfile.read_text().splitlines()
    print("infocmp_calls", len(calls), "native_binary", actual)
    print("\n".join(calls))
