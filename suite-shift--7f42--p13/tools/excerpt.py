"""Rebuild the pinned factual projections from the two original compressed indexes."""
import argparse
import hashlib
import lzma
from pathlib import Path

DIGESTS = {
    "bookworm": "9e0b5aabb2465b3d2e7a7fe27f9913846277833f7a2826e7767acccff5b588c5",
    "trixie": "be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412",
}
SEEDS = {"bzip2", "libbz2-1.0", "liblzma-dev", "liblzma5", "xz-utils", "libc6", "libgcc-s1"}
FIELDS = {"Package", "Version", "Architecture", "Source", "Essential", "Depends", "Pre-Depends",
          "Breaks", "Conflicts", "Provides", "Filename", "SHA256", "Multi-Arch"}


def project(index, suite):
    if hashlib.sha256(index.read_bytes()).hexdigest() != DIGESTS[suite]:
        raise ValueError(f"{suite}: full index SHA256 mismatch")
    names = SEEDS | ({"gcc-12-base"} if suite == "bookworm" else {"gcc-14-base"})
    selected = {}
    with lzma.open(index, "rt") as stream:
        for block in stream.read().split("\n\n"):
            name = block.split("\n", 1)[0].removeprefix("Package: ")
            if name in names:
                kept = []
                include = False
                for line in block.splitlines():
                    if not line.startswith((" ", "\t")):
                        include = line.partition(":")[0] in FIELDS
                    if include:
                        kept.append(line)
                selected[name] = "\n".join(kept)
    if selected.keys() != names:
        raise ValueError(f"missing {names - selected.keys()}")
    return "\n\n".join(selected[n] for n in sorted(selected)) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("suite", choices=DIGESTS)
    p.add_argument("index", type=Path)
    args = p.parse_args()
    print(project(args.index, args.suite), end="")
