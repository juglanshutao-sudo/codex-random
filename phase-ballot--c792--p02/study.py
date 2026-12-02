"""Frozen paired experiment. Calls both estimators on each identical frame."""
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import platform
import tempfile

import numpy as np

from spectral import estimate

PROTOCOL = Path(__file__).with_name("protocol.json")
SPEC = json.loads(PROTOCOL.read_text())
PROTOCOL_SHA = "51bce8c0e52d4f226650c3129229a43fbe62c3730979874b342c0ec6374c635d"


def offsets_for(condition):
    return SPEC["off_bin_offsets"] if condition["offsets"] == "off_bin" else condition["offsets"]


def frame_for(condition_index, offset_index, replicate, seed, *, include_neighbor=True):
    condition = SPEC["conditions"][condition_index]
    offset = offsets_for(condition)[offset_index]
    if not 0 <= replicate < SPEC["replicates_per_offset"]:
        raise ValueError("replicate out of range")
    rng = np.random.Generator(np.random.PCG64([seed, condition_index, offset_index, replicate]))
    t = np.arange(SPEC["length"]) * (2 * np.pi / SPEC["length"])
    truth = SPEC["base_bin"] + offset
    phase = rng.uniform(0, 2 * np.pi)
    samples = np.cos(truth * t + phase)
    if "neighbor_amplitude" in condition:
        neighbor_phase = rng.uniform(0, 2 * np.pi)
        neighbor = truth + condition["neighbor_offset_bins"]
        if include_neighbor:
            samples += condition["neighbor_amplitude"] * np.cos(neighbor * t + neighbor_phase)
    if condition["snr_db"] is not None:
        sigma = 1 / math.sqrt(2 * 10 ** (condition["snr_db"] / 10))
        samples += rng.normal(0, sigma, SPEC["length"])
    return truth, samples


def trials(seed):
    for ci, condition in enumerate(SPEC["conditions"]):
        for oi, offset in enumerate(offsets_for(condition)):
            for rep in range(SPEC["replicates_per_offset"]):
                truth, samples = frame_for(ci, oi, rep, seed)
                for window in SPEC["windows"]:
                    result = estimate(samples, SPEC["sample_rate_hz"], window)
                    yield {
                        "condition": condition["name"], "offset_bins": offset,
                        "replicate": rep, "seed": seed, "window": window,
                        "target_bin": truth, **asdict(result),
                        "integer_error_bins": result.integer_bin - truth,
                        "quadratic_error_bins": result.quadratic_bin - truth,
                    }


def summarize(rows):
    result = []
    for condition in SPEC["conditions"]:
        for window in SPEC["windows"]:
            group = [r for r in rows if r["condition"] == condition["name"] and r["window"] == window]
            errors = {m: np.array([r[m + "_error_bins"] for r in group]) for m in ("integer", "quadratic")}
            summary = {"condition": condition["name"], "window": window, "n": len(group)}
            for method, signed in errors.items():
                absolute = np.abs(signed)
                summary[method + "_mae"] = float(absolute.mean())
                summary[method + "_p95"] = float(np.quantile(absolute, .95))
                summary[method + "_bias"] = float(signed.mean())
                summary[method + "_misses"] = int(np.sum(absolute > 1))
            improvement = np.abs(errors["integer"]) - np.abs(errors["quadratic"])
            summary["quadratic_win_rate"] = float(np.mean(improvement > 0))
            summary["ties"] = int(np.sum(improvement == 0))
            summary["mean_bin_amplitude"] = float(np.mean([r["bin_amplitude"] for r in group]))
            result.append(summary)
    return result


def decisions(rows, summary):
    primary = SPEC["primary"]
    counter = SPEC["counterexample"]
    cell = next(g for g in summary if g["condition"] == primary["condition"] and g["window"] == primary["window"])
    ratio = cell["quadratic_mae"] / cell["integer_mae"]
    bad = [r for r in rows if r["condition"] == counter["condition"] and r["window"] == counter["window"]
           and abs(r["quadratic_error_bins"]) - abs(r["integer_error_bins"]) >= counter["excess_min_bins"]]
    return {"mae_ratio": ratio, "ratio_limit": primary["ratio_max"], "primary_supported": ratio <= primary["ratio_max"],
            "counterexample_count": len(bad), "counterexample_supported": bool(bad),
            "first_counterexample": bad[0] if bad else None}


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def experiment(out, seed):
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise ValueError("registered protocol checksum differs")
    if out.exists():
        raise ValueError("output directory exists; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = list(trials(seed))
    groups = summarize(rows)
    report = {"protocol_sha256": PROTOCOL_SHA, "seed": seed, "registered_seed": seed == SPEC["seed"],
              "python": platform.python_version(), "numpy": np.__version__, "paired_rows": len(rows),
              **decisions(rows, groups)}
    # Publish complete files as a directory, so interrupted writes stay separate.
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        target = Path(stage) / "results"
        target.mkdir()
        write_csv(target / "trials.csv", rows)
        write_csv(target / "summary.csv", groups)
        (target / "result.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        target.rename(out)
    return report
