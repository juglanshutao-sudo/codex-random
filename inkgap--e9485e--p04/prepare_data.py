"""Rebuild the distributed dataset from the checksummed UCI source ZIP."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import subprocess
import zipfile

import numpy as np

ARCHIVE_SHA = "1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64"
ROOT = Path(__file__).resolve().parent


def prepare(archive, destination):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("UCI archive SHA-256 mismatch")
    parts = {}
    with zipfile.ZipFile(archive) as zf:
        for suffix, count, people in [("tra", 7494, 30), ("tes", 3498, 14)]:
            raw = subprocess.run(["gzip", "-dc"], input=zf.read(f"pendigits-orig.{suffix}.Z"),
                                 capture_output=True, check=True).stdout
            labels = [int(v) for v in re.findall(rb'^\.SEGMENT[^\n]+?"(\d)"', raw, re.M)]
            comments = np.array([tuple(map(int, line)) for line in re.findall(
                rb'^\.COMMENT\s+(\d+)\s+(\d+)\s+(\d+)\s*$', raw, re.M)])
            table = np.loadtxt(io.BytesIO(zf.read("pendigits." + suffix)), delimiter=",", dtype=int)
            if (table.shape != (count, 17) or np.any(table < 0) or np.any(table[:, :16] > 100)
                    or not np.array_equal(table[:, -1], labels)
                    or not np.array_equal(comments[:, 0], labels)
                    or len(set(comments[:, 1])) != people):
                raise ValueError("source alignment or range mismatch")
            parts[suffix] = np.column_stack([table, comments[:, 1]]).astype("uint8")
    np.savez_compressed(destination, **parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "pendigits.npz")
    args = parser.parse_args()
    prepare(args.archive, args.out)
