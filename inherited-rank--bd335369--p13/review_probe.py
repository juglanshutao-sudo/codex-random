"""Run V1 review reproductions on disposable copies and report exit codes and hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def probe(directory):
    expectations = []
    def execute(label, expected, program, *args):
        cmd = [sys.executable, "-B", str(ROOT / program), *map(str, args)]
        proc = subprocess.run(cmd, cwd=directory, capture_output=True, text=True)
        print(f"{label}: exit={proc.returncode}, expected={expected}; "
              f"{(proc.stderr or proc.stdout).splitlines()[0]}")
        expectations.append((proc.returncode == 0) == (expected == 0))

    scene = directory / "scene.json"
    out = directory / "case.r"
    scene.write_text('{"title":"unowned","jobs":[{"id":"A","arrival":0,"priority":1,'
                     '"script":[["unlock","R"]]}]}', encoding="utf-8")
    execute("valid unowned save", 0, "rank.py", "compare", scene.name, "--save", out.name)
    execute("valid unowned oracle", 0, "oracle.py", out.name)
    execute("valid unowned replay", 0, "rank.py", "replay", out.name)
    saved = json.loads(out.read_text())
    saved["script"]["jobs"][0]["script"][0][0] = "dance"
    bad = directory / "bad.r"
    bad.write_text(json.dumps(saved))
    execute("dance oracle", 1, "oracle.py", bad.name)
    execute("dance replay", 1, "rank.py", "replay", bad.name)
    for alias in ("direct", "symlink", "hardlink"):
        src = directory / (alias + ".json")
        src.write_bytes((ROOT / "examples/classic.json").read_bytes())
        dst = src
        if alias != "direct":
            dst = directory / (alias + ".r")
            if alias == "symlink":
                dst.symlink_to(src.name)
            else:
                os.link(src, dst)
        before = digest(src)
        execute(alias, 1, "rank.py", "compare", src.name, "--save", dst.name)
        after = digest(src)
        print(f"  scenario sha256(prefix) {before} -> {after}")
        expectations.append(before == after and os.path.samefile(src, dst))
    scene.write_text(json.dumps(saved["script"]))
    before = digest(out)
    execute("invalid script existing target", 1, "rank.py", "compare", scene.name, "--save", out.name)
    expectations.append(before == digest(out))
    execute("invalid script fresh target", 1, "rank.py", "compare", scene.name, "--save", "fresh.r")
    expectations.append(not (directory / "fresh.r").exists())
    print("  existing target intact:", before == digest(out), "fresh target absent:",
          not (directory / "fresh.r").exists())
    blocked = directory / "occupied"
    blocked.mkdir()
    good = directory / "ordinary.json"
    good.write_bytes((ROOT / "examples/classic.json").read_bytes())
    contents = set(directory.iterdir())
    execute("directory target", 1, "rank.py", "compare", good.name, "--save", blocked.name)
    expectations.append(set(directory.iterdir()) == contents)
    return all(expectations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe", action="store_true", help="record historical failures")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        passed = probe(Path(tmp).resolve())
    print("all review expectations:", passed)
    sys.exit(0 if passed or args.observe else 1)
