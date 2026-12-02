"""Create a reproducible GNU ar with colliding members and genuine symbol records."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

tool = Path(__file__).with_name("ar_shelf.py").resolve()


def run(*cmd, cwd=None):
    return subprocess.check_output(cmd, cwd=cwd, text=True)


def demo(root):
    objects = []
    leg = ["hello", "farewell"]
    for i, fn in enumerate(leg):
        d = root / str(i)
        d.mkdir()
        (d / "source.c").write_text(f"int {fn}(void) {{ return {7+i}; }}\n")
        run("cc", "-c", "-o", "entry.o", "source.c", cwd=d)
        objects.append(d / "entry.o")
    long = root / "member with long descriptive name.txt"
    long.write_bytes(b"end")
    archive = root/"demo.a"
    run("ar", "qcsD", archive, *objects, long)
    print(run("ar", "--version").splitlines()[0])
    print(run("ar", "tO", archive), end="")
    print(run(sys.executable, tool, "list", archive, "--hash"), end="")
    run(sys.executable, tool, "extract", archive, root/"out")
    rows = json.loads((root/"out"/"manifest.json").read_text())
    files = [r for r in rows if r["kind"] == "file"]
    assert [r["occurrence"] for r in files] == [1,2,1]
    for r, p in zip(files, [*objects, long], strict=True):
        assert (root/"out"/r["file"]).read_bytes() == p.read_bytes()
        assert r["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    for i, p in enumerate(objects, 1):
        oracle=root/f"oracle-{i}"
        oracle.mkdir()
        run("ar","xN",str(i),archive,"entry.o",cwd=oracle)
        assert (oracle/"entry.o").read_bytes() == p.read_bytes()
    print("GNU xN independently recovered both colliding objects; all three exported payloads match originals.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", nargs="?", type=Path)
    args=parser.parse_args()
    if args.new_directory:
        args.new_directory.mkdir()
        demo(args.new_directory.resolve())
    else:
        with tempfile.TemporaryDirectory() as folder:
            demo(Path(folder))
