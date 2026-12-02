"""Predeclared traces: reproducible in Python 3.11+ with the standard generator."""
import csv
from fractions import Fraction
import hashlib
import json
import random

from model import Event, Weir
from runweir import simulate


def workload(kind, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(1200):
        t = i
        if kind == "spikes":
            delay = 120 if i % 96 == 0 else rng.randrange(5)
        elif kind == "ties":
            t = (i//12)*12
            delay = rng.randrange(16)
        else:
            bound = {"shift": (4, 48, 4)[i//400], "calm": 4, "busy": 48}[kind]
            delay = rng.randint(0, bound)
        rows.append(Event(t, t+delay, i))
    return sorted(rows, key=lambda x: (x.arrival, x.value))


def study(root):
    pairs = []
    with (root/"trials.csv").open("w", newline="") as f:
        fields = ("workload seed trace_sha256 policy cohort events late published peak eof wait_p95").split()
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        for kind in ("shift", "calm", "busy", "spikes", "ties"):
            for seed in range(10):
                rows = workload(kind, seed)
                trace_hash = hashlib.sha256("".join(f"{x.time},{x.arrival},{x.value}\n" for x in rows).encode()).hexdigest()
                all_results = {}
                for name, delay in (("fixed8", 8), ("fixed32", 32), ("adaptive", None)):
                    results = simulate(rows, Weir(delay, 64, Fraction(95, 100)),
                                       edges=(400, 800) if kind == "shift" else ())
                    all_results[name] = results["all"]
                    for cohort, metrics in results.items():
                        writer.writerow(dict(workload=kind, seed=seed, trace_sha256=trace_hash,
                                        policy=name, cohort=cohort, **metrics))
                if kind == "shift":
                    a, low, high = (all_results[k] for k in ("adaptive","fixed8","fixed32"))
                    pairs.append(dict(seed=seed, h1=a["late"] < low["late"],
                                     h2=a["wait_p95"] < high["wait_p95"]
                                        and 100*(a["late"]-high["late"]) <= 2*a["events"]))
    results = dict(paired=pairs)
    for key in ("h1","h2"):
        passed = sum(pair[key] for pair in pairs)
        results[key] = dict(seeds_passing=passed, preregistered_minimum=8, supported=passed>=8)
    (root/"conclusions.json").write_text(json.dumps(results, indent=2) + "\n")
