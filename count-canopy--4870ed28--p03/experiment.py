"""Execute the frozen finite-table experiment, including every paired draw."""
import csv
import hashlib
import json
import math
import random
import statistics
import tempfile
from contextlib import ExitStack
from pathlib import Path

from canopy import classify, expectation, intervals, richness

ROOT = Path(__file__).resolve().parent
SCENARIOS = ("r01", "r02", "r04", "r08", "r12", "r16", "uniform", "equal")
DEPTHS = (8, 36, 144, 240)
REPEATS = 400
MASTER = 20261202


def decimal(value):
    return f"{float(value):.9f}"


def generator(scenario, depth, group):
    key = f"{MASTER}/{scenario}/{depth}/{group}".encode("ascii")
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))


def run_case(scenario, depth, a, b, draws):
    ea, eb = expectation(a, depth), expectation(b, depth)
    delta = ea - eb
    rng_a, rng_b = (generator(scenario, depth, g) for g in ("A", "B"))
    differences = []
    for replicate in range(1, REPEATS + 1):
        ra = len(set(rng_a.sample(range(len(a)), depth, counts=a)))
        rb = len(set(rng_b.sample(range(len(b)), depth, counts=b)))
        differences.append(ra - rb)
        draws.writerow((scenario, depth, replicate, ra, rb))
    mean = statistics.mean(differences)
    se = statistics.stdev(differences) / math.sqrt(REPEATS)
    less = sum(d < 0 for d in differences)
    equal = differences.count(0)
    raw = richness(a) - richness(b)
    return delta, (scenario, depth, raw, decimal(ea), decimal(eb), decimal(delta),
                   classify(raw, delta), less, equal, REPEATS-less-equal,
                   decimal(mean), decimal(se), decimal(mean-float(delta)))


def hypotheses(deltas):
    return {
        "H1_shallow_tail": all(deltas[s, 36] <= -1 for s in ("r01", "r02"))
                           and all(deltas[s, 36] >= 1 for s in ("r12", "r16")),
        "H2_depth_change": deltas["r02", 36] <= -1 and deltas["r02", 240] >= 1,
        "uniform_control": all(deltas["uniform", m] > 0 for m in DEPTHS),
        "equal_effort_counterexample": deltas["equal", 36] < 0,
    }


def write_experiment(out):
    from run import read_counts
    deltas = {}
    fingerprints = {}
    with ExitStack() as stack:
        def table(name, header):
            stream = stack.enter_context((out/name).open("w", encoding="utf-8", newline=""))
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            return writer
        draws = table("draws.csv", ("scenario","depth","replicate","richness_a","richness_b"))
        summary = table("summary.csv", ("scenario","depth","raw_delta","expected_a","expected_b",
                        "exact_delta","relation","draw_a_lt_b","draw_equal","draw_a_gt_b",
                        "mc_delta","mc_se","mc_minus_exact"))
        spans = table("intervals.csv", ("scenario","first_depth","last_depth","sign_a_b","relation"))
        curves = table("curves.csv", ("scenario","depth","expected_a","expected_b","exact_delta"))
        for scenario in SCENARIOS:
            path = ROOT / "data" / f"{scenario}.csv"
            fingerprints[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            groups = read_counts(path)
            a, b = groups["A"], groups["B"]
            for first, last, sign, relation in intervals(a, b):
                spans.writerow((scenario, first, last, sign, relation))
            for m in range(min(sum(a), sum(b)) + 1):
                ea, eb = expectation(a, m), expectation(b, m)
                curves.writerow((scenario, m, decimal(ea), decimal(eb), decimal(ea-eb)))
            for m in DEPTHS:
                delta, row = run_case(scenario, m, a, b, draws)
                deltas[scenario, m] = delta
                summary.writerow(row)
    results = {"seed": MASTER, "replicates_per_cell": REPEATS, "input_sha256": fingerprints,
               "preregistration_sha256": hashlib.sha256((ROOT/"PREREG.md").read_bytes()).hexdigest(),
               "hypotheses_met": hypotheses(deltas)}
    (out/"checks.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def reproduce(output):
    output = output.resolve()
    if output.exists():
        raise ValueError("输出目录已存在，请选用新目录")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        ready = Path(work, "result")
        ready.mkdir()
        write_experiment(ready)
        ready.rename(output)
