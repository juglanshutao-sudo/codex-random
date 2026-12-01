"""Replay the independent reviewers' V1 receipt mutations through the CLI."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def invoke(*args):
    return subprocess.run([sys.executable, "-B", "atlas.py", *args], capture_output=True, text=True)


def main():
    cases = [
        ("methods", ["--fanin","3","--disk","3","1","7","2"], {"written": 1, "sha256": "Z"}, None),
        ("repro", ["--fanin","2","--disk","1","1","2","5"], {"written": 999999}, None),
        ("sources", ["--fanin","2","--disk","1","1","2","5"], {"written": -1}, "bogus"),
    ]
    with TemporaryDirectory() as directory:
        path = Path(directory) / "receipt.json"
        for name, args, changes, digest in cases:
            original = invoke("plan", *args)
            original.check_returncode()
            document = json.loads(original.stdout)
            document["disk"]["shortest"].update(changes)
            if digest is not None:
                document["disk"]["expected_sha256"] = digest
            path.write_text(json.dumps(document))
            checked = invoke("verify", str(path))
            message = checked.stdout.strip() or checked.stderr.strip().splitlines()[-1]
            print(f"{name}: exit={checked.returncode} {message}")


if __name__ == "__main__":
    main()
