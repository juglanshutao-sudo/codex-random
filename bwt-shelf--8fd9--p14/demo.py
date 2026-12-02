#!/usr/bin/env python3
"""End-to-end demo using real subprocesses, temporary outputs and saved source bytes."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(*args):
    completed = subprocess.run([sys.executable, str(ROOT / "shelf.py"), *args],
                               check=True, capture_output=True, text=True)
    return json.loads(completed.stdout)


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "cc0.bws"
        source = ROOT / "examples" / "cc0-1.0.txt"
        built = run("build", source, path)
        counted = run("count", path, "Commons")
        located = run("locate", path, "Commons")
        traced = run("trace", path, "CC0")
        actual = source.read_bytes()
        expected = [i for i in range(len(actual)) if actual.startswith(b"Commons", i)]
        assert built == run("inspect", path)
        assert expected == located["offsets"] and len(expected) == counted["count"]
        assert traced["count"] == actual.count(b"CC0")
        print(json.dumps(dict(build=built, query="Commons", count=counted, locate=located,
                              CC0_trace=traced), indent=2))
        notes = Path(folder) / "notes.txt"
        notes.write_bytes("书架📚书架\n\n".encode() + b"\0\xff")
        run("build", notes, path)
        notes.unlink()
        assert run("locate", path, "书架")["offsets"] == [0, 10]
        assert run("locate", path, "--hex", "0a0a00ff")["offsets"] == [16]
        print('Reopened after deleting source: 书架 at bytes [0, 10], 0a0a00ff at [16].')


if __name__ == "__main__":
    main()
