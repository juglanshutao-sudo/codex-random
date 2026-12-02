"""Post-review, same-information baseline and CSV-to-archive I/O accounting."""
import argparse
import csv
import hashlib
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

from shardcut import ALL_METHODS, Archive, pack_csv, query, rank
from study import csv_out, generate


def write_source(path, groups):
    with path.open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["shard", "score", "id"])
        for name, rows in groups.items():
            out.writerows((name, score, record_id) for score, record_id in rows)


def plain_scan(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [(int(r["score"]), int(r["id"])) for r in csv.DictReader(stream)]
        read_bytes = stream.buffer.tell()
    return sorted(rows, key=rank), read_bytes


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    builds, queries, reps = [], [], []
    groups = defaultdict(list)
    with tempfile.TemporaryDirectory() as temp:
        for regime in ("separated", "interleaved", "tied"):
            for seed in range(71, 83):
                src = Path(temp, f"{regime}-{seed}.csv")
                arc = src.with_suffix(".bin")
                write_source(src, generate(seed, regime))
                expected, scan_bytes = plain_scan(src)
                build = pack_csv(src, arc, 8)
                if not (build["input_bytes_read"] == scan_bytes == src.stat().st_size
                        and build["archive_bytes_written"] == arc.stat().st_size
                        and build["directory_bytes_written"] + build["payload_bytes_written"]
                        == build["archive_bytes_written"]):
                    raise AssertionError(build)
                builds.append({"regime": regime, "seed": seed, **build})
                construction = build["input_bytes_read"] + build["archive_bytes_written"]
                for k in (16, 64):
                    for q in (1, 4096):
                        for method in ALL_METHODS:
                            with arc.open("rb", buffering=0) as stream:
                                result = query(Archive(stream), k, q, method)
                            if result["top"] != expected[:k]:
                                raise AssertionError((method, regime, seed, k, q))
                            per_query = result["metadata_bytes"] + result["payload_bytes"]
                            delta = scan_bytes - per_query
                            first_win = construction // delta + 1 if delta > 0 else None
                            dims = {"regime": regime, "seed": seed, "k": k,
                                    "q": q, "method": method}
                            row = {**dims, "pages": result["pages"], "opened": result["opened_shards"],
                                   "directory_bytes_read": result["metadata_bytes"],
                                   "payload_bytes_read": result["payload_bytes"],
                                   "query_total_bytes": per_query, "plain_scan_bytes": scan_bytes,
                                   "build_total_bytes": construction,
                                   "first_strict_win_query_count": first_win,
                                   "rank_sha256": hashlib.sha256(repr(result["top"]).encode()).hexdigest(),
                                   "oracle_equal": True}
                            queries.append(row)
                            groups[regime, k, q, method].append(row)
                            for n in (1, 2, 8, 32):
                                reps.append({**dims, "query_count": n,
                                             "scan_read_bytes": n*scan_bytes,
                                             "build_and_query_bytes": construction + n*per_query,
                                             "amortized_build_bytes_per_query": construction/n})
    aggregate = []
    for (regime, k, q, method), rows in groups.items():
        wins = [x["first_strict_win_query_count"] for x in rows
                if x["first_strict_win_query_count"] is not None]
        aggregate.append({"regime": regime, "k": k, "q": q, "method": method,
                          "mean_pages": mean(x["pages"] for x in rows),
                          "mean_query_total_bytes": mean(x["query_total_bytes"] for x in rows),
                          "seeds_with_finite_crossover": len(wins),
                          "min_crossover": min(wins, default=None),
                          "max_crossover": max(wins, default=None)})
    csv_out(out/"build.csv", builds)
    csv_out(out/"queries.csv", queries)
    csv_out(out/"reuse.csv", reps)
    csv_out(out/"summary.csv", aggregate)
    print(f"{len(builds)} source archives, {len(queries)} exact query comparisons, "
          f"{len(reps)} deterministic reuse projections.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
