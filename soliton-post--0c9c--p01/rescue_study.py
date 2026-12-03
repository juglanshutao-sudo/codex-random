"""Compare V1 peeled trials to byte-verified hybrid decoding, one seed at a time."""
import argparse
import csv
import gzip
import io
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path

from study import trials

V1 = Path(__file__).resolve().parent / "evidence" / "trials.csv.gz"
KEY = ("k", "loss", "extra_pct", "mode")


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    counts = defaultdict(Counter)
    with gzip.open(V1, "rt") as previous, (directory/"recovery.csv.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
                log = csv.writer(stream)
                log.writerow([*KEY,"seed","peeled_status","hybrid_status","recovered_sha256"])
                for row, new in zip_longest(csv.DictReader(previous), trials(96, "hybrid")):
                    if row is None or new is None:
                        raise RuntimeError("experiment row count differs")
                    if any(str(new[key]) != value for key,value in row.items() if key != "status"):
                        raise RuntimeError(f"inputs or diagnostics differ on {row}")
                    solved = new["status"] == "verified"
                    if solved != (new["rank"] == new["k"]) or solved != bool(new["recovered_sha256"]):
                        raise RuntimeError(f"rank or recovery mismatch on {row}")
                    group = tuple(new[key] for key in KEY)
                    stats = counts[group]
                    stats["trials"] += 1
                    stats["peeled"] += row["status"] == "verified"
                    stats["hybrid"] += solved
                    stats["rescued"] += solved and row["status"] != "verified"
                    log.writerow([*group,new["seed"],row["status"],new["status"],new["recovered_sha256"]])
    with (directory/"recovery-summary.csv").open("w", newline="") as out:
        table = csv.writer(out)
        metrics = ("trials","peeled","hybrid","rescued")
        table.writerow([*KEY,*metrics])
        for key,stats in sorted(counts.items()):
            table.writerow([*key,*(stats[n] for n in metrics)])
    print(f"compared={sum(c['trials'] for c in counts.values())} cells={len(counts)}"
          f" extra_verified_files={sum(c['rescued'] for c in counts.values())}")
    for mode in ("robust","ideal"):
        print(mode,dict(counts[64,.1,100,mode]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    run(p.parse_args().out)
