"""Rebuild the registered finite-population experiments and their raw results."""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

from pps import Unit, all_orders, design, named_orders, read_frame, shuffled_design


def tickets(frame, n):
    # Scaled start s corresponds to u=s/n. Each tiny grid cell has equal mass.
    total = sum(u.size for u in frame)
    strip = [u.id for u in frame for _ in range(n * u.size)]
    samples = [tuple(sorted(strip[s::total])) for s in range(total)]
    return {sample: F(count, total) for sample, count in Counter(samples).items()}


def check(frame, n, r):
    observed = {tuple(row["sample"]): row["probability"] for row in r["mass"]}
    assert observed == tickets(frame, n)
    assert all(len(set(s)) == n for s in observed) and sum(observed.values()) == 1
    assert sum(r["pi"].values()) == n
    for u in frame:
        i = u.id
        pi = r["joint"][i][i]
        assert pi == F(u.size * n, sum(v.size for v in frame)) == r["pi"][i]
        assert sum(r["joint"][i].values()) - pi == (n-1) * pi
    assert r["expectation"] == sum(u.value for u in frame)
    weighted = {u.id: u.value / r["pi"][u.id] for u in frame}
    covariance = sum((p - r["pi"][i] * r["pi"][j]) * weighted[i] * weighted[j]
                     for i, row in r["joint"].items() for j, p in row.items())
    assert covariance == r["variance"]


def run(folder):
    main = read_frame("samples/main.csv")
    frames = {"main": main, "equal": [Unit(u.id, 1, u.value) for u in main],
              "proportional": [Unit(u.id, u.size, F(2 * u.size)) for u in main]}
    folder.mkdir(exist_ok=True, parents=True)
    summaries = {}
    for name, frame in frames.items():
        rows = []
        for order in all_orders(frame):
            r = design(order, 3)
            check(order, 3, r)
            rows.append({k: r[k] for k in ("order", "variance", "zero_pairs")})
        with (folder / f"{name}.jsonl").open("w", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps(row, default=str) + "\n")
        lo = min(rows, key=lambda row: row["variance"])
        hi = max(rows, key=lambda row: row["variance"])
        by_id = {u.id: u for u in frame}
        witness = {tag: design([by_id[i] for i in row["order"]], 3)
                   for tag, row in [("min", lo), ("max", hi)]}
        ordered = sorted(rows, key=lambda row: row["variance"])
        h1_witness = next(([a, b] for a in ordered for b in reversed(ordered)
                           if b["variance"] > a["variance"] and b["variance"] >= 4 * a["variance"]
                           and a["zero_pairs"] != b["zero_pairs"]), None)
        h1 = h1_witness is not None
        mixture = shuffled_design(frame, 3)
        assert mixture["expectation"] == sum(u.value for u in frame)
        assert mixture["variance"] == mixture["mean_conditional_variance"]
        pair = next(([a, b] for j, a in enumerate(rows) for b in rows[j + 1:]
                     if len(a["zero_pairs"]) == len(b["zero_pairs"]) and a["variance"] != b["variance"]), None)
        summaries[name] = {"orders": len(rows), "all_checks": True, "H1": h1, "H2": bool(pair),
                           "same_zero_count_witness": pair, "extremes": witness, "H1_witness": h1_witness, "shuffle": mixture,
                           "named": {k: design(v, 3) for k, v in named_orders(frame).items()}}
        if name == "proportional":
            assert hi["variance"] == 0
        print(f"{name:13} {len(rows)} orders   variance [{lo['variance']},{hi['variance']}]   H1={h1} H2={bool(pair)}")
    (folder / "results.json").write_text(json.dumps(summaries, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("output"))
    run(parser.parse_args().out)
