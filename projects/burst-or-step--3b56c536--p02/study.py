"""Paired synthetic records, attribution and per-cell summaries."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from burst import compare
from segment import integer, match, number, vector


def validate(p):
    for field in ("record_length", "seed_count", "min_length"):
        integer(p[field], field, 1)
    for field in ("pulse_index", "step_index", "match_tolerance", "seed_start"):
        integer(p[field], field)
    durations = vector(p["duration_grid"], "duration_grid")
    for d in durations:
        integer(d, "duration_grid", 1)
    before, after = vector(p["step_levels"], "step_levels")
    if before == after:
        raise ValueError("persistent step must change level")
    pulses = vector(p["pulse_levels"], "pulse_levels")
    levels = set(vector(p["levels"], "levels"))
    if not {before, after, *pulses} <= levels or before in pulses:
        raise ValueError("grid must include each planted level and the pulse must differ from baseline")
    for values in (durations, pulses):
        if len(set(values)) != len(values):
            raise ValueError("duration_grid and pulse_levels must contain distinct settings")
    if not 0 < p["pulse_index"] < p["pulse_index"] + max(durations) < p["step_index"] < p["record_length"]:
        raise ValueError("require interior pulse, intervening plateau, and later persistent step")
    if number(p["noise_sd"], "noise_sd") < 0:
        raise ValueError("noise_sd must be nonnegative")


def record(p, seed, duration, level):
    rng = random.Random(seed)
    start, step = p["pulse_index"], p["step_index"]
    before, after = p["step_levels"]
    latent = [before if i < step else after for i in range(p["record_length"])]
    observed = latent.copy()
    observed[start:start+duration] = [level] * duration
    samples = [round(v+rng.gauss(0, p["noise_sd"]), 9) for v in observed]
    return {"samples": samples, **{k: p[k] for k in ("levels", "min_length", "penalty", "cap")}}


def score(p, result, kind, duration, pulse):
    start, stop = p["pulse_index"], p["pulse_index"]+duration
    step, tol = p["step_index"], p["match_tolerance"]
    truth = [start, stop, step] if kind == "state" else [step]
    pairs = match(result["cuts"], truth, tol)
    recovered = {ref for _, ref in pairs}
    event = any(s["level"] == pulse and abs(s["start"]-start) <= tol and abs(s["stop"]-stop) <= tol
                for s in result["segments"])
    misses = 0
    for s in result["segments"]:
        for i in range(s["start"], s["stop"]):
            target = pulse if kind == "state" and start <= i < stop else p["step_levels"][int(i >= step)]
            misses += int(s["level"] != target)
    return {"extra_cuts": len(result["cuts"])-len(pairs), "step_hit": int(step in recovered),
            "event_hit": int(event) if duration else "", "truth_recall": len(pairs)/len(truth),
            "matched_abs_error": sum(abs(c-r) for c,r in pairs),
            "matched_count": len(pairs), "wrong_level_samples": misses,
            "matches": json.dumps(pairs, separators=(",", ":"))}


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run(p, output):
    validate(p)
    tol = p["match_tolerance"]
    p = {**p,
         "event_rule": f"One fitted segment matches the planted event level and both endpoints "
                       f"are within {tol} sample{'s' if tol != 1 else ''} of truth.",
         "threshold_rule": "First tested duration with event detection in at least half the replicates.",
         "decision_rule": "Pool all available artifact cells of duration 1. Report unavailable "
                          "if none exist. Pass if average extra cuts fall strictly and mean "
                          "persistent-step recall loses no more than 0.10."}
    groups = defaultdict(list)
    rows = []
    clean = p["step_levels"][0]
    cells = [(clean, 0)] + [(a,d) for a in p["pulse_levels"] for d in sorted(p["duration_grid"])]
    for seed in range(p["seed_start"], p["seed_start"] + p["seed_count"]):
        for level, d in cells:
            estimates = compare(record(p, seed, d, level))
            for kind in (["artifact", "state"] if d else ["clean"]):
                for loss, result in estimates.items():
                    row = {"seed": seed, "kind": kind, "pulse_level": level, "duration": d,
                           "loss": loss, "objective": result["objective"],
                           "cuts": json.dumps(result["cuts"], separators=(",", ":")),
                           "levels": json.dumps([s["level"] for s in result["segments"]], separators=(",", ":")),
                           **score(p, result, kind, d, level)}
                    groups[kind, level, d, loss].append(row)
                    rows.append(row)
    cells_out = []
    for (kind, level, d, loss), group in groups.items():
        matched = sum(r["matched_count"] for r in group)
        cells_out.append({"kind": kind, "pulse_level": level, "duration": d, "loss": loss,
                          "replicates": len(group),
                          "mean_extra_cuts": mean(r["extra_cuts"] for r in group),
                          "step_recall": mean(r["step_hit"] for r in group),
                          "event_detection": mean(r["event_hit"] for r in group) if d else "",
                          "boundary_recall": mean(r["truth_recall"] for r in group),
                          "mean_location_error_if_matched": sum(r["matched_abs_error"] for r in group)/matched if matched else "",
                          "level_recovery": 1-mean(r["wrong_level_samples"] for r in group)/p["record_length"]})
    thresholds = []
    for level in p["pulse_levels"]:
        for loss in ("squared", "capped"):
            grid = [c for c in cells_out if c["kind"] == "artifact" and c["pulse_level"] == level and c["loss"] == loss]
            hit = [c["duration"] for c in grid if c["event_detection"] >= .5]
            thresholds.append({"pulse_level": level, "loss": loss, "first_tested_majority": min(hit) if hit else None})
    isolation = {}
    for loss in ("squared", "capped"):
        isolated = [r for r in rows if r["kind"] == "artifact" and r["duration"] == 1 and r["loss"] == loss]
        if isolated:
            isolation[loss] = {"mean_extra": mean(r["extra_cuts"] for r in isolated),
                               "step_recall": mean(r["step_hit"] for r in isolated)}
    verdict = None
    if isolation:
        sq, cap = isolation["squared"], isolation["capped"]
        verdict = cap["mean_extra"] < sq["mean_extra"] and sq["step_recall"] - cap["step_recall"] <= .10

    report = {"thresholds": thresholds, "one_sample": isolation, "hypothesis_supported_on_grid": verdict,
              "raw_rows": len(rows), "independent_noise_traces": p["seed_count"]}
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "trials.csv", rows)
    write_csv(output / "cells.csv", cells_out)
    for name, data in [("summary", report), ("protocol", p),
                       ("sample", record(p, p["seed_start"], min(p["duration_grid"]), max(p["pulse_levels"])))]:
        (output / (name+".json")).write_text(json.dumps(data, indent=2)+"\n")
    return report
