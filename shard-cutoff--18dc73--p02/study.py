"""Run the frozen study. Writes raw rows, grouped summaries, and hypothesis checks."""
import argparse
import csv
import hashlib
import json
import random
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

from shardcut import Archive, METHODS, query, rank, write_archive


def generate(seed, regime):
    rng = random.Random(seed)
    levels = list(range(32))
    ids = list(range(4096))
    rng.shuffle(levels)
    rng.shuffle(ids)
    groups = {}
    for sid, level in enumerate(levels):
        rows = []
        for _ in range(128):
            if regime == "separated":
                score = level * 120 + rng.randrange(1, 120)
            elif regime == "interleaved":
                score = rng.randrange(1, 4096)
            elif regime == "tied":
                score = 42
            else:
                raise ValueError(regime)
            rows.append((score, ids.pop()))
        groups[f"s{sid:02}"] = sorted(rows, key=rank)
    return groups


def csv_out(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    records = []
    grouped = defaultdict(list)
    with tempfile.TemporaryDirectory() as tmpdir:
        for regime in ("separated", "interleaved", "tied"):
            for seed in range(71, 83):
                shards = generate(seed, regime)
                expected = sorted((row for rows in shards.values() for row in rows), key=rank)
                path = Path(tmpdir, f"{regime}-{seed}.bin")
                write_archive(path, shards, 8)
                for k in (16, 64):
                    for q in (1, 4096):
                        for method in METHODS:
                            with path.open("rb", buffering=0) as source:
                                r = query(Archive(source), k, q, method)
                            if r["top"] != expected[:k]:
                                raise AssertionError((regime, seed, k, q, method))
                            cert = r["certificate"]
                            if (cert["reason"] == "strict_cutoff"
                                    and not cert["kth_score"] > cert["max_unread_upper"]):
                                raise AssertionError(cert)
                            digest = hashlib.sha256(repr(r["top"]).encode()).hexdigest()
                            row = {"regime": regime, "seed": seed, "k": k, "q": q,
                                   "method": method, "pages": r["pages"], "rows": r["rows"],
                                   "payload_bytes": r["payload_bytes"],
                                   "metadata_bytes": r["metadata_bytes"],
                                   "opened_shards": r["opened_shards"], "stop": cert["reason"],
                                   "kth_score": r["top"][-1][0],
                                   "max_unread_upper": cert.get("max_unread_upper"),
                                   "rank_sha256": digest, "oracle_equal": True}
                            records.append(row)
                            grouped[regime, k, q, method].append(row)
    csv_out(out/"raw.csv", records)
    summary = []
    for (regime, k, q, method), batch in grouped.items():
        pages = [r["pages"] for r in batch]
        summary.append({"regime": regime, "k": k, "q": q, "method": method,
                        "mean_pages": round(mean(pages), 4), "min_pages": min(pages),
                        "max_pages": max(pages), "mean_opened": round(mean(
                            r["opened_shards"] for r in batch), 4),
                        "oracle_matches": sum(r["oracle_equal"] for r in batch)})
    csv_out(out/"summary.csv", summary)

    def pages(regime, q, method):
        return [r["pages"] for r in grouped[regime, 16, q, method]]

    precise = pages("separated", 1, "bound")
    merged = pages("separated", 1, "merge")
    tied = pages("tied", 1, "bound")
    tied_merge = pages("tied", 1, "merge")
    coarse = pages("separated", 4096, "bound")
    saving = mean(1 - a/b for a, b in zip(precise, merged))
    tied_ratio = mean(a/b for a, b in zip(tied, tied_merge))
    coarse_ratio = mean(a/b for a, b in zip(coarse, precise))
    hypotheses = {
        "H1": {"mean_paired_saving": saving, "supported": saving >= .5},
        "H2": {"all_exhaustive": all(n == 512 for n in tied),
               "mean_paired_ratio": tied_ratio,
               "supported": all(n == 512 for n in tied) and tied_ratio >= 2},
        "H3": {"mean_paired_ratio": coarse_ratio, "supported": coarse_ratio >= 2},
        "validated_runs": len(records)}
    (out/"hypotheses.json").write_text(json.dumps(hypotheses, indent=2) + "\n")
    print(json.dumps(hypotheses, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    experiment(parser.parse_args().output)
