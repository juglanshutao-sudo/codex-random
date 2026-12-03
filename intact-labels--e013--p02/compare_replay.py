"""Compare the full regenerated V2 experiment with the frozen V1 evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def compare(original, replay):
    with (original/"trials.csv").open() as first, (replay/"trials.csv").open() as second:
        before, after = list(csv.DictReader(first)), list(csv.DictReader(second))
    assert len(before) == len(after) and before
    differing_raw = 0
    max_gap = 0.
    for left, right in zip(before, after):
        for key in ("rho","rep","assignment_index","cluster_tail","person_tail"):
            assert left[key] == right[key], (key,left,right)
        a, b = (float(row["observed_difference"]) for row in (left,right))
        differing_raw += a != b
        max_gap = max(max_gap, abs(a-b))
    hashes = {}
    for filename in ("outcomes.npz","summary.json"):
        orig = (original/filename).read_bytes()
        assert orig == (replay/filename).read_bytes(),filename
        hashes[filename] = hashlib.sha256(orig).hexdigest()
    return {"trials":len(before),"tail_mismatches":0,"raw_differences_with_roundoff":differing_raw,
            "largest_absolute_difference":max_gap,"identical_file_digests":hashes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay",type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(Path("evidence/v1"),args.replay),indent=2))
