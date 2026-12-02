"""Reproduce the small, word-grouped CMUdict corpus from an upstream file."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from storage import distinct_output, atomic_text
import re

SHA = "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22"


def order(words, label):
    return sorted(words, key=lambda w: sha256(f"phoneme-post/v1/{label}/{w}".encode()).digest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    if sha256(raw).hexdigest() != SHA:
        parser.error("CMUdict snapshot checksum mismatch")
    groups = defaultdict(set)
    for line in raw.decode().splitlines():
        fields = line.partition("#")[0].split()
        if len(fields) < 2:
            continue
        word = re.sub(r"\(\d+\)$", "", fields[0])
        if re.fullmatch("[a-z]{3,12}", word):
            phones = tuple(re.sub(r"[012]$", "", p) for p in fields[1:])
            groups[word].add(phones)
    sample = order(order(groups, "sample")[:1900], "split")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    train, test = [args.output_dir / s for s in ("train.tsv", "heldout.tsv")]
    distinct_output(train, args.source, test)
    distinct_output(test, args.source)
    for label, words in [("heldout", sample[:300]), ("train", sample[300:])]:
        with atomic_text(args.output_dir / (label + ".tsv")) as f:
            for word in sorted(words):
                for phones in sorted(groups[word]):
                    f.write(f"{word}\t{' '.join(phones)}\n")
        print(label, len(words), "spellings")


if __name__ == "__main__":
    main()
