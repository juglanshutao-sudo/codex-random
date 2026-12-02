"""Build two original example packages with dpkg-deb. Runs no package scripts."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

EPOCH = 1700000000


def put(root, name, data, mode=0o644):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    path.chmod(mode)


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    for variant in ("left", "right"):
        right = variant == "right"
        with tempfile.TemporaryDirectory(prefix="p14-deb-build-") as tmp:
            root = Path(tmp) / "root"
            put(root, "DEBIAN/control",
                "Package: lantern-example\nVersion: 1.0\nArchitecture: all\n"
                "Maintainer: Deb Delta <example@invalid.example>\n"
                "Description: locally built archive comparison sample\n")
            put(root, "DEBIAN/postinst", "#!/bin/sh\n# " + ("revised" if right else "original") + " configure note\nexit 0\n", 0o755)
            put(root, "etc/lantern.conf", "brightness=" + ("4" if right else "3") + "\n")
            conf = "/etc/lantern.conf\n" + ("remove-on-upgrade /etc/old-lantern.conf\n" if right else "")
            put(root, "DEBIAN/conffiles", conf)
            # A stale manifest on the right demonstrates the integrity diagnostic.
            path = "usr/share/lantern/message"
            put(root, path, "Dawn\n" if right else "Dusk\n", 0o640 if right else 0o644)
            put(root, "DEBIAN/md5sums", hashlib.md5(b"Dusk\n").hexdigest() + "  " + path + "\n")
            (root / "usr/share/lantern/current").symlink_to("message" if right else "../../..")
            for item in [root, *root.rglob("*")]:
                if item.is_dir():
                    item.chmod(0o755)
                os.utime(item, (EPOCH, EPOCH), follow_symlinks=False)
            subprocess.run(["dpkg-deb", "--root-owner-group", "-Zgzip", "-z9" if right else "-z1",
                            "--build", str(root), str(out / (variant + ".deb"))], check=True,
                           env={**os.environ, "SOURCE_DATE_EPOCH": str(EPOCH), "TZ": "UTC", "LC_ALL": "C"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
