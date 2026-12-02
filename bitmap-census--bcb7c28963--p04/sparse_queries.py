"""Measure directory overhead and threshold reversals with sparse matching keys."""
import argparse
import csv
import random
from pathlib import Path

from census import ENTRY, HEADER, WIDTH, Index, encode, intersection


def run(path):
    keys = tuple(range(0, 256, 2))
    universe = 256 * WIDTH
    # Hold the 2,048 low words and the count of directory entries constant.
    source = {key * WIDTH + low for key in keys for low in range(2048)}
    indexes = {t: Index(encode(source, universe, threshold=t)) for t in (1024, 4096)}
    records = []
    for seed in (17, 43, 89):
        rng = random.Random(seed)
        candidates = rng.sample(keys, 16)
        absent = rng.sample(range(1, 256, 2), 16)
        for shared in (0, 1, 4, 16):
            query_keys = candidates[:shared] + absent[shared:]
            for name, lows in (("inside", range(16)), ("beyond", range(WIDTH-16, WIDTH))):
                query = {key * WIDTH + low for key in query_keys for low in lows}
                for threshold, left in indexes.items():
                    right = Index(encode(query, universe, threshold=threshold))
                    count, work = intersection(left, right)
                    selected_count = sum(intersection(left, right, key)[0] for key in query_keys)
                    if count != len(source & query) or selected_count != count or work.common_chunks != shared:
                        raise AssertionError("whole-index, selected-key or set oracle disagree")
                    records.append(dict(seed=seed, shared_keys=shared, low_word_location=name,
                                        threshold=threshold, cardinality=count,
                                        source_directory_bytes=HEADER.size+len(left.directory)*ENTRY.size,
                                        query_directory_bytes=HEADER.size+len(right.directory)*ENTRY.size,
                                        source_total_bytes=len(left.data), **work.metrics()))
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    rows = run(args.out)
    for r in rows:
        if r['seed'] == 17 and r['shared_keys'] in (0, 4):
            print(r['shared_keys'], r['low_word_location'], r['threshold'], r['cardinality'], r['payload_bytes'])
    print(f"Verified {len(rows)} observations.")
