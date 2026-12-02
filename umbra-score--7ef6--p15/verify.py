#!/usr/bin/env python3
"""Run the compiler suite, regenerate the demonstrations, and compare their bytes."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent


def python(*args, capture_output=False):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT,
                          check=True, capture_output=capture_output)


def main():
    python("-m", "unittest", "discover", "-s", "tests", "-v")
    probe = python("evidence/v0_probe.py", capture_output=True).stdout
    if probe != (ROOT / "evidence/v0.txt").read_bytes():
        raise SystemExit("V0 projection result differs from the archived probe")
    print("V0 rational calculations agree with the archive", flush=True)

    with tempfile.TemporaryDirectory(prefix="umbra-verify-") as destination:
        output = Path(destination) / "bellwether"
        python("umbra.py", "render", "examples/bellwether.json", "--out", output)
        for filename in ("loop.svg", "contact.svg"):
            asset = (output / filename).read_bytes()
            if asset != (ROOT / "demo" / filename).read_bytes():
                raise SystemExit(f"demo/{filename} differs from a fresh render")
            print(f"demo/{filename} {len(asset):,} bytes  sha256 {sha256(asset).hexdigest()}",
                  flush=True)
        for example in ("minimal", "depth-stress"):
            python("umbra.py", "render", f"examples/{example}.json", "--out",
                   Path(destination) / example)


if __name__ == "__main__":
    main()
