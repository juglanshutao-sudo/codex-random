"""Matched 2x2 pulse study; all uncertainty estimates resample whole seed blocks."""
import argparse
import json
from pathlib import Path
from statistics import fmean

from model import filter_series, metrics, simulate_schedule, stream
from study import percentile, write_csv

BACKGROUNDS = (.58, .64)
MEASURES = ("rmse", "founders", "resamples", "effective_founders")
CHECKPOINTS = (6, 7, 8, 24)


def collect():
    rows, checkpoints = [], []
    for seed in range(80):
        for background in BACKGROUNDS:
            for pulse in (False, True):
                seq = simulate_schedule(seed, background, pulse, 24)
                cell = dict(seed=seed, background=background, pulse=int(pulse))
                row = dict(cell, observations="".join(map(str, seq.observations)))
                for arm, trigger in (("always", None), ("adaptive", .5)):
                    trace = filter_series(seq, seed, 96, trigger, measure_families=True)
                    result = metrics(trace)
                    result["effective_founders"] = trace[-1]["effective_founders_before"]
                    row.update({arm + "_" + k: v for k, v in result.items()})
                    for step in CHECKPOINTS:
                        point = trace[step - 1]
                        checkpoints.append(dict(cell, arm=arm, step=step,
                            founders_before=point["founders_before"],
                            effective_founders_before=point["effective_founders_before"],
                            founders_after=point["founders"], resampled=point["resampled"]))
                rows.append(row)
    return rows, checkpoints


def summarize(rows):
    # Reusing these indices preserves all within-seed cross-cell relationships.
    rng = stream(612, "factorial-bootstrap")
    ids = sorted({row["seed"] for row in rows})
    draws = [rng.choices(range(len(ids)), k=len(ids)) for _ in range(2000)]
    indexed = {(r["seed"], r["background"], r["pulse"]): r for r in rows}

    def interval(values):
        sample = sorted(fmean(values[i] for i in group) for group in draws)
        return dict(mean=fmean(values), ci95=[percentile(sample, p) for p in (.025, .975)])

    cells, effects = {}, {}
    for measure in MEASURES:
        changes = []
        for bg in BACKGROUNDS:
            series = []
            for pulse in (0, 1):
                group = [indexed[seed, bg, pulse] for seed in ids]
                diff = [r["adaptive_" + measure] - r["always_" + measure] for r in group]
                cells.setdefault(f"{bg}/pulse-{pulse}", {})[measure] = fmean(diff)
                series.append(diff)
            change = [on - off for off, on in zip(*series)]
            effects.setdefault(f"pulse-at-{bg}", {})[measure] = interval(change)
            changes.append(change)
        interaction = [high - low for low, high in zip(*changes)]
        effects.setdefault("interaction-0.64-minus-0.58", {})[measure] = interval(interaction)
    return dict(seeds=len(ids), particles=96, steps=24, bootstrap=2000,
                cell_policy_differences=cells, paired_contrasts=effects)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, checkpoints = collect()
    write_csv(out / "factorial-pairs.csv", rows)
    write_csv(out / "checkpoints.csv", checkpoints)
    summary = summarize(rows)
    (out / "factorial.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().out), indent=2))
