"""Produce two original BagIt 1.0 examples in a new (or empty) directory."""
import argparse
import hashlib
from pathlib import Path

DECLARATION = "BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n"


def manifest(root, names, algorithm):
    lines = []
    for name in sorted(names):
        wire = name.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
        digest = hashlib.new(algorithm, (root / name).read_bytes()).hexdigest()
        lines.append(f"{digest}  {wire}\n")
    return "".join(lines)


def bag(root, payload, algorithms=("sha256",), label="test"):
    root.mkdir()
    (root / "data").mkdir()
    (root / "bagit.txt").write_text(DECLARATION, encoding="utf-8")
    (root / "bag-info.txt").write_text(f"External-Identifier: {label}\n", encoding="utf-8")
    for name, content in payload.items():
        path = root / "data" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    tags = ["bagit.txt", "bag-info.txt"]
    for algo in algorithms:
        name = f"manifest-{algo}.txt"
        (root / name).write_text(manifest(root, ["data/" + k for k in payload], algo), encoding="utf-8")
        tags.append(name)
    (root / "tagmanifest-sha256.txt").write_text(manifest(root, tags, "sha256"), encoding="utf-8")


def demo(dest):
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError("choose an empty destination for the demo")
    old = {"specimen.csv": b"tray,mass_g\nA,1.25\n", "box A/label": b"label 17\n",
           "box B/label": b"label 17\n", "old route.txt": b"east wall\n",
           "blank": b"", "draft": b"superseded\n"}
    new = {"specimen.csv": b"tray,mass_g\nA,1.26\n", "bin 1": b"label 17\n",
           "bin 2": b"label 17\n", "bin 3": b"label 17\n",
           "maps/route 100%.txt": b"east wall\n", "blank": b"", "accession": b"17A\n"}
    bag(dest / "before", old, ("sha512",), "accession-17A-before")
    bag(dest / "after", new, ("sha256",), "accession-17A-after")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    demo(parser.parse_args().directory)
