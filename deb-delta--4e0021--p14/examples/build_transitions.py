"""Build a path-join demo with identical payloads and reordered checksum declarations."""
from pathlib import Path
import subprocess
import tempfile
import os
import argparse
from hashlib import md5

from build import EPOCH, put


def build_pair(out):
    out.mkdir(parents=True, exist_ok=True)
    for side in ("before", "after"):
        with tempfile.TemporaryDirectory(prefix="p14-verify-") as tmp:
            root = Path(tmp)
            put(root, "DEBIAN/control", "Package: lantern-checks\nVersion: 1\nArchitecture: all\n"
                "Maintainer: Deb Delta <example@invalid.example>\nDescription: local checksum transition sample\n")
            for letter in "abcd":
                put(root, "usr/share/checks/" + letter, letter + "\n")
            entries = (("a", True), ("b", False), ("c", False)) if side == "before" else (
                ("b", True), ("d", False), ("a", False))
            manifest = ""
            for letter, correct in entries:
                checksum = md5((letter + "\n").encode()).hexdigest() if correct else "0" * 32
                manifest += f"{checksum}  usr/share/checks/{letter}\n"
            put(root, "DEBIAN/md5sums", manifest)
            for path in [root, *root.rglob("*")]:
                if path.is_dir():
                    path.chmod(0o755)
                os.utime(path, (EPOCH, EPOCH))
            subprocess.run(["dpkg-deb", "--root-owner-group", "-Zgzip", "-z6", "--build",
                            root, out / (side + ".deb")], check=True,
                           env={**os.environ, "SOURCE_DATE_EPOCH": str(EPOCH), "TZ": "UTC", "LC_ALL": "C"})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    build_pair(p.parse_args().output)
