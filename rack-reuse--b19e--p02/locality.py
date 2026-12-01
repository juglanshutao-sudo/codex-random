"""Paired temporal-locality stress test of the fixed catalog, without changing demand counts."""
from collections import Counter
import sys

from rack import LAYOUTS, SEEDS, WARMUP, generated, simulate, table_text


def cluster_part(records, window):
    # Within a short block, collect identical requests in order of first appearance.
    out = []
    for start in range(0, len(records), window):
        block = records[start:start+window]
        for item, n in Counter(block).items():
            out.extend([item]*n)
    return out


def run():
    rows = []
    for seed in SEEDS:
        for layout in LAYOUTS:
            original = generated(seed, layout)
            warm, scored = original[:WARMUP], original[WARMUP:]
            for window in (1, 16, 128):
                order = cluster_part(warm, window) + cluster_part(scored, window)
                assert Counter(order[WARMUP:]) == Counter(scored)
                results = simulate(order,65536,WARMUP)
                lru, gd = results["lru"], results["gd-unit"]
                rows.append(dict(seed=seed,layout=layout,window=window,capacity=65536,
                                 bytes=lru["requested_bytes"],lru_hits=lru["hit_bytes"],
                                 gd_hits=gd["hit_bytes"],delta_byte_pp=100*(gd["byte_hit_ratio"]-lru["byte_hit_ratio"])))
    return rows


if __name__ == "__main__":
    sys.stdout.write(table_text(run()))
