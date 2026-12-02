"""Estimate false positives when absent-key traffic shifts on an unchanged bitmap."""
import argparse
from pathlib import Path
from statistics import fmean

from bloom_orchard import BITS, PROBES, QUERIES, SEEDS, word_stream, write_csv
from orchard import Filter, Layout, block_index, positions


def stratum_counts(layout, bitmap, queries):
    """Return accepted and attempted disjoint-key queries by destination stratum."""
    hot_blocks = layout.blocks // 4
    hits = [0, 0]
    counts = [0, 0]
    for words in queries:
        group = int(block_index(layout, words) >= hot_blocks)
        counts[group] += 1
        hits[group] += int(bitmap.contains(positions(layout, words)))
    return list(zip(hits, counts))


def mixture(counts, hot_share):
    (hot_hits, hot_n), (cold_hits, cold_n) = counts
    return hot_share * hot_hits / hot_n + (1 - hot_share) * cold_hits / cold_n


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    layout = Layout(BITS, 64, PROBES, "skew")
    trials = []
    for seed in range(SEEDS):
        bitmap = Filter(layout)
        for key in word_stream("present", 1024, seed):
            bitmap.add(positions(layout, key))
        counts = stratum_counts(layout, bitmap, word_stream("absent", QUERIES, seed))
        occupancy = bitmap.occupancy()
        boundary = layout.blocks // 4
        strata = [occupancy[:boundary], occupancy[boundary:]]
        conditional = [fmean((n / layout.block) ** PROBES for n in region) for region in strata]
        for share in (0, 0.25, 0.5, 0.75, 1):
            trials.append(dict(seed=seed, hot_query_share=share, hot_fp=counts[0][0],
                               hot_n=counts[0][1], cold_fp=counts[1][0], cold_n=counts[1][1],
                               estimated_fpr=mixture(counts, share),
                               conditional_fpr=share*conditional[0] + (1-share)*conditional[1]))
    write_csv(args.output / "traffic-trials.csv", trials)
    summary = []
    for share in sorted({r["hot_query_share"] for r in trials}):
        rows = [r for r in trials if r["hot_query_share"] == share]
        summary.append(dict(hot_query_share=share, builds=len(rows),
                            estimated_fpr=fmean(r["estimated_fpr"] for r in rows),
                            conditional_fpr=fmean(r["conditional_fpr"] for r in rows)))
    write_csv(args.output / "traffic.csv", summary)


if __name__ == "__main__":
    main()
