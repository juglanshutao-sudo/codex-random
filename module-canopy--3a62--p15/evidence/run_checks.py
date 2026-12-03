"""Print reproducible raw verification rows; use --stress for measured boundary fixtures."""
import argparse
import csv
import itertools
import random
import sys
from pathlib import Path
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canopy import Graph, verify
from test_canopy import exhaustive_row, stress_fixtures, structural_types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.stress:
        writer.writerow(["fixture","order","edges","root","strong","replay_pairs","elapsed_ms"])
        for name, data, kind, count in stress_fixtures():
            t0 = perf_counter()
            graph = Graph(data)
            cert = graph.decompose()
            result = verify(graph, cert)
            elapsed = round(1000 * (perf_counter()-t0),3)
            root = cert["root"]["kind"]
            groups = len(structural_types(cert["root"]))
            assert result["matches"] and kind == root and groups == count
            writer.writerow([name,len(data["vertices"]),len(data["edges"]),root,groups,
                             result["pairs_checked"],elapsed])
        return
    writer.writerow(["sample","order","edge_mask_decimal","edges","strong","weak","nonmodule"])
    for n in range(6):
        for code in range(1 << (n*(n-1)//2)):
            writer.writerow(["all", *exhaustive_row(n, code)])
    rng = random.Random(15122026)
    for n in range(6,11):
        for sample in range(16):
            density = [0.12,0.32,0.65,0.88][sample%4]
            bits = sum(1 << i for i, _ in enumerate(itertools.combinations(range(n),2))
                       if rng.random() < density)
            writer.writerow(["seeded", *exhaustive_row(n,bits)])


if __name__ == "__main__":
    main()
