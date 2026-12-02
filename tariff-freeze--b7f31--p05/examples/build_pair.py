#!/usr/bin/env python3
"""Build two original release archives of the actual CLI using GNU tar."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="output directory for two release tarballs")
    destination = parser.parse_args().directory.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        source = Path(temp)
        (source / "tariff_freeze.py").write_bytes((ROOT / "tariff_freeze.py").read_bytes())
        (source / "VERSION").write_text("preview-1\n")
        for name, uid, mtime, paths in (("build-a", 0, 1700000000, ["VERSION", "tariff_freeze.py"]),
                                       ("build-b", 1001, 1700000500, ["tariff_freeze.py", "VERSION"])):
            subprocess.run(["tar", "--format=ustar", "--numeric-owner", f"--owner={uid}", "--group=0",
                            "--mode=0644", f"--mtime=@{mtime}", "-cf", str(destination / f"{name}.tar"),
                            "-C", str(source), *paths], check=True)
            (source / "VERSION").write_text("preview-2\n")


if __name__ == "__main__":
    main()
