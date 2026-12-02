"""Post-review matched interference control and real-spectrum endpoint sweep."""
import json
from pathlib import Path
import tempfile

import numpy as np

from spectral import estimate
from study import SPEC, frame_for, write_csv

EDGE_SEED = 194597


def matched_control():
    index = next(i for i, item in enumerate(SPEC["conditions"]) if item["name"] == "unresolved")
    rows = []
    for rep in range(SPEC["replicates_per_offset"]):
        row = {"replicate": rep, "seed": SPEC["seed"]}
        for name, keep in [("mixture", True), ("isolated", False)]:
            truth, samples = frame_for(index, 0, rep, SPEC["seed"], include_neighbor=keep)
            estimate_pair = estimate(samples, SPEC["sample_rate_hz"])
            row["target_bin"] = truth
            row[name + "_integer_bin"] = estimate_pair.integer_bin
            row[name + "_quadratic_bin"] = estimate_pair.quadratic_bin
            row[name + "_abs_error"] = abs(estimate_pair.quadratic_bin - truth)
        row["excess_abs_error"] = row["mixture_abs_error"] - row["isolated_abs_error"]
        rows.append(row)
    return rows


def sweep_cells():
    for n in (129, 255, 256):
        nyquist = n / 2
        positions = {"dc-0.45": .45, "dc-1.45": 1.45, "dc-3.45": 3.45,
                     "midband": n // 4 + .45, "nyq-3.45": nyquist - 3.45,
                     "nyq-1.45": nyquist - 1.45, "nyq-0.45": nyquist - .45}
        t = np.arange(n) * (2 * np.pi / n)
        for phase_index in range(32):
            phase = phase_index * (2 * np.pi / 32)
            rng = np.random.Generator(np.random.PCG64([EDGE_SEED, n, phase_index]))
            noise = rng.normal(0, 1 / np.sqrt(20), n)
            for carrier, freq in positions.items():
                tone = np.cos(freq * t + phase)
                for level, data in [("clean", tone), ("10dB", tone + noise)]:
                    result = estimate(data, SPEC["sample_rate_hz"])
                    yield {"length": n, "carrier": carrier, "condition": level, "phase_index": phase_index,
                           "target_bin": freq, "integer_bin": result.integer_bin,
                           "quadratic_bin": result.quadratic_bin, "status": result.fit_status}


def summarize_sweep(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["length"], r["carrier"], r["condition"]), []).append(r)
    for (n, carrier, condition), group in groups.items():
        ae = {m: [abs(r[m + "_bin"] - r["target_bin"]) for r in group] for m in ("integer", "quadratic")}
        yield {"length": n, "carrier": carrier, "condition": condition, "n": len(group),
               "target_bin": group[0]["target_bin"], "integer_mae": float(np.mean(ae["integer"])),
               "quadratic_mae": float(np.mean(ae["quadratic"])),
               "quadratic_wins": sum(a < b for a, b in zip(ae["quadratic"], ae["integer"])),
               "edge_fallbacks": sum(r["status"] == "edge" for r in group)}


def run(out):
    if out.exists():
        raise ValueError("output directory exists; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    matched = matched_control()
    sweep = list(sweep_cells())
    summary = list(summarize_sweep(sweep))
    report = {"matched_pairs": len(matched), "mixture_mae": float(np.mean([r["mixture_abs_error"] for r in matched])),
              "isolated_mae": float(np.mean([r["isolated_abs_error"] for r in matched])),
              "harmful_pairs": sum(r["excess_abs_error"] > 0 for r in matched),
              "edge_sweep_rows": len(sweep), "edge_cells": len(summary), "edge_seed": EDGE_SEED}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "data"
        staged.mkdir()
        write_csv(staged / "matched.csv", matched)
        write_csv(staged / "sweep.csv", sweep)
        write_csv(staged / "sweep-summary.csv", summary)
        (staged / "result.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        staged.rename(out)
    return report
