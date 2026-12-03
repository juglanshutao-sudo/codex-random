"""Rebuild the bundled CMUdict sample from the pinned, unmodified upstream file."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


DATA = Path(__file__).resolve().parent / "data"


def sample(raw):
    manifest = json.loads((DATA / "SOURCE.json").read_text())
    if hashlib.sha256(raw).hexdigest() != manifest["sha256"]:
        raise ValueError("upstream file SHA-256 does not match SOURCE.json")
    eligible = set()
    for line in raw.splitlines():
        fields = line.split(maxsplit=1)
        if fields and re.fullmatch(rb"[a-z]{2,24}", fields[0]):
            eligible.add(fields[0])
    if len(eligible) != manifest["retained"]:
        raise ValueError("eligible spelling count differs from manifest")
    chosen = sorted(eligible, key=lambda word: (hashlib.sha256(word).digest(), word))[:manifest["sample"]]
    result = b"\n".join(sorted(chosen)) + b"\n"
    if hashlib.sha256(result).hexdigest() != manifest["sample_sha256"]:
        raise ValueError("sample SHA-256 does not match SOURCE.json")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(sample(args.upstream.read_bytes()))
    except (OSError, ValueError) as exc:
        sys.exit(f"sample_cmudict: {exc}")
