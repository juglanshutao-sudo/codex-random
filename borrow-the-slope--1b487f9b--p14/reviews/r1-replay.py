"""Independent dynamics and policy replay, using only the Python standard library."""
import argparse
import csv
import hashlib
import random
import statistics
import subprocess
import sys
import tempfile
from fractions import Fraction
import json
import math
from pathlib import Path

CONDITIONS = {
    "standard": (.0025, 0.),
    "steep": (.003, 0.),
    "drag": (.0025, .009),
    "headwind": (.003, .009),
}
GRID = tuple(-.6 + (i + .5) * .2 / 24 for i in range(24))
ZERO = (0., 0., 0.)


def read_table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def get_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def equal(actual, expected, where):
    if actual != expected:
        raise AssertionError(f"{where}: {actual!r} != {expected!r}")


def clip(number, low, high):
    if number < low:
        return low
    return high if high < number else number


class Policy:
    def __init__(self, data):
        self.layers = data["layers"]
        self.weights = {int(k): v for k, v in data["weights"].items()}

    def addresses(self, x, v):
        columns = (x + 1.2) * 8 / 1.8
        rows = (v + .07) * 8 / .14
        for layer in range(self.layers):
            col = int(columns + layer / self.layers)
            row = int(rows + ((3 * layer) % self.layers) / self.layers)
            yield (9 * layer + col) * 9 + row

    def score_tiles(self, tiles):
        scores = [0., 0., 0.]
        for tile in tiles:
            values = self.weights.get(tile, ZERO)
            for action in range(3):
                scores[action] += values[action]
        return tuple(scores)

    def score(self, x, v):
        return self.score_tiles(self.addresses(x, v))


def best(values):
    chosen = 1
    for alternative in (0, 2):
        if values[alternative] > values[chosen]:
            chosen = alternative
    return chosen


def dynamics(x, v, a, gravity, drag):
    velocity = clip(v + (-.001, 0., .001)[a]
                    - gravity * math.cos(3 * x) - drag * v, -.07, .07)
    position = clip(x + velocity, -1.2, .6)
    return position, 0. if position == -1.2 and velocity < 0 else velocity


def simulate(policy, start, gravity, drag, momentum=False):
    x, v = start, 0.
    for t in range(1, 201):
        q = policy.score(x, v)
        chosen = (0 if v < 0. else 2) if momentum else best(q)
        position, velocity = dynamics(x, v, chosen, gravity, drag)
        reason = ("goal" if position >= .5 and velocity >= 0.
                  else "limit" if t == 200 else "")
        yield (t, x, v, *q, chosen, position, velocity, -1, reason)
        if reason:
            return
        x, v = position, velocity


def match_trace(rows, truth, name):
    equal(len(rows), len(truth), name)
    fields = ("step", "x", "v", "left", "coast", "right", "action", "next_x",
              "next_v", "reward", "stop")
    for i, (observed, reference) in enumerate(zip(rows, truth), 1):
        actual = tuple(observed[k] if k == "stop" else float(observed[k]) for k in fields)
        equal(actual, reference, (name, i))


def archive_checks(project):
    examples = project / "examples"
    policy = Policy(get_json(examples / "SARSA.11.json"))
    coast = Policy(get_json(examples / "zero-feedback.11.json"))
    result = {}
    for filename in sorted(examples.glob("trace-*.csv")):
        _, condition, rule = filename.stem.split("-")
        zero = condition == "zero"
        model = coast if zero else policy
        physics = CONDITIONS["standard" if zero else condition]
        truth = list(simulate(model, -.5, *physics, momentum=(rule == "momentum")))
        match_trace(read_table(filename), truth, filename.name)
        result[filename.stem] = [len(truth), truth[-1][-1]]
    models = {}
    trials = read_table(examples / "trials.csv")
    keys = set()
    for row in trials:
        seed, i = int(row["seed"]), int(row["trial"])
        name, cond = row["policy"], row["condition"]
        start = GRID[i]
        equal(float(row["start"]), start, (seed, cond, name, i))
        modelname = "SARSA" if name == "momentum" else name
        key = (modelname, seed)
        if key not in models:
            models[key] = Policy(get_json(examples / f"{modelname}.{seed}.json"))
        trace = list(simulate(models[key], start, *CONDITIONS[cond], momentum=(name == "momentum")))
        obs = int(row["steps"]), row["goal"], float(row["max_x"])
        expected = len(trace), str(trace[-1][-1] == "goal"), max(step[7] for step in trace)
        equal(obs, expected, (seed, cond, name, i))
        keys.add((seed, cond, name, i))
    required = {(s, c, a, i) for s in (11, 29, 47) for c in CONDITIONS
                for a in ("SARSA", "zero-feedback", "momentum") for i in range(24)}
    equal(keys, required, "archive evaluation keys")
    equal(len(trials), len(keys), "archive duplicate keys")
    print(json.dumps({"archive_traces": result, "archive_trials": len(keys)}, sort_keys=True))


R1_GRID = tuple(float(Fraction(-3, 5) + Fraction(8*j + 3, 1280)) for j in range(32))
SEEDS = (11, 29, 47)
BUDGETS = (0, 2000, 8000, 24000)
PREF = "FDEEP-1B487F9B-P14-R1"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rng(seed, episode, purpose):
    return random.Random("|".join(map(str, (PREF, seed, episode, purpose))))


def exploration(scores, stream):
    if stream.random() < .05:
        return stream.randrange(3)
    return best(scores)


def checkpoints(seed, policy):
    """Yield the reference at exact transition counts. Counters count finished episodes."""
    done = truncated = 0
    count = 0
    used_starts = []
    yield 0, policy, (done, truncated), used_starts, None
    while count < max(BUDGETS):
        episode = done + truncated
        x = rng(seed, episode, "start").uniform(-.6, -.4)
        v = 0.
        used_starts.append(x)
        stream = rng(seed, episode, "explore")
        features = tuple(policy.addresses(x, v))
        action = exploration(policy.score_tiles(features), stream)
        for step in range(1, 201):
            prev_q = policy.score_tiles(features)[action]
            x, v = dynamics(x, v, action, *CONDITIONS["headwind"])
            new_features = tuple(policy.addresses(x, v))
            hit = x >= .5 and v >= 0.
            new_q = policy.score_tiles(new_features)
            next_action = None if hit else exploration(new_q, stream)
            td = -1. + (0. if hit else new_q[next_action]) - prev_q
            for f in features:
                if f not in policy.weights:
                    policy.weights[f] = [0., 0., 0.]
                policy.weights[f][action] += .05 * td
            count += 1
            done += int(hit)
            truncated += int(step == 200 and not hit)
            if count in BUDGETS or count == 73:
                state = None if hit or step == 200 else (x, v, next_action, step)
                yield count, policy, (done, truncated), used_starts, state
            if hit or step == 200 or count == BUDGETS[-1]:
                break
            features, action = new_features, next_action


def run_cli(project, *args):
    subprocess.run([sys.executable, "-B", *map(str, args)], cwd=project, check=True,
                   stdout=subprocess.PIPE, text=True)


def r1_checks(project, output, temp):
    doc = get_json(project / "r1" / "protocol.json")
    equal(tuple(doc["starts"]), R1_GRID, "rational grid")
    equal(tuple(doc["budgets"]), BUDGETS, "budgets")
    equal(tuple(doc["seeds"]), SEEDS, "seeds")
    equal(set(GRID).isdisjoint(R1_GRID), True, "no old evaluation grid overlap")
    trial_rows = read_table(output / "trials.csv")
    trials = {(r["method"], r["seed"], int(r["budget"]), int(r["trial"])): r for r in trial_rows}
    checked = set()
    results = {}
    fingerprints = {}
    costs = {}
    auditable = {}
    resume_rows = {}

    def compare_runs(model, arm, seed_text, budget):
        group = arm, seed_text, budget
        samples = []
        for i, start in enumerate(R1_GRID):
            key = (*group, i)
            row = trials[key]
            steps = list(simulate(model, start, *CONDITIONS["headwind"], momentum=arm == "rule"))
            sample = steps[-1][-1], len(steps)
            equal((float(row["start"]), row["stop"], int(row["steps"]), row["goal"],
                   float(row["max_x"]), row["condition"]),
                  (start, *sample, str(sample[0] == "goal"),
                   max([start] + [r[7] for r in steps]), "headwind"), key)
            samples.append(sample)
            checked.add(key)
            demo = i == 0 and (arm == "rule" or (arm in ("warm", "cold")
                    and seed_text == "11" and budget in (0, 24000)))
            if demo:
                name = "rule" if arm == "rule" else f"{arm}.{seed_text}.{budget}"
                trace = read_table(output / "traces" / (name + ".csv"))
                if arm == "rule":
                    # A hand-coded rule omits all three Q values.
                    for r in trace:
                        equal([r[k] for k in ("left", "coast", "right")], ["", "", ""], name)
                        for k in ("left", "coast", "right"):
                            r[k] = "0"
                match_trace(trace, steps, name)
        results[group] = samples
        costs[group] = [0, 0, budget, 0, 0, 0, sum(n for _, n in samples)]

    compare_runs(Policy({"layers": 8, "weights": {}}), "rule", "", 0)
    for seed in SEEDS:
        source = doc["source"][str(seed)]
        file = project / source["file"]
        equal(sha(file), source["sha256"], ("source sha", seed))
        base = get_json(file)
        equal(len(base["history"]), source["episodes"], ("source episodes", seed))
        equal(sum(r["steps"] for r in base["history"]), source["transitions"], seed)
        equal({r["start"] for r in base["history"]}.isdisjoint(R1_GRID), True, seed)
        compare_runs(Policy(base), "zero-shot", str(seed), 0)
        source_cost = source["transitions"]
        costs["zero-shot", str(seed), 0][:2] = [source_cost, 240]
        costs["zero-shot", str(seed), 0][5] = source_cost
        for i, record in enumerate(base["history"]):
            auditable["standard", "source", seed, i] = record["start"], record["steps"]
        arms = {}
        for arm in ("warm", "cold"):
            data = get_json(file)
            if arm == "cold":
                data["weights"] = {}
            branch = temp / f"{arm}.{seed}.73.json"
            reopened = temp / f"{arm}.{seed}.reopened.json"
            run_cli(project, "adapt.py", "train", "--seed", seed, "--init", arm, "--steps", 73,
                    "--out", branch)
            for n, model, counts, used, state in checkpoints(seed, Policy(data)):
                key = seed, arm, n
                split = n == 73
                path = output / ("resume" if split else "checkpoints") / f"{arm}.{seed}.{n}.json"
                d = get_json(path)
                expected = {str(k): v for k, v in model.weights.items()}
                equal(set(d["weights"]), set(expected), (key, "tile addresses"))
                for k, values in expected.items():
                    equal(d["weights"][k], values, (key, k))
                success, limit = counts
                equal((d["steps"], d["episode"], d["init"], d["seed"]),
                      (n, success + limit, arm, seed), key)
                hist = d["history"]
                equal(sum(r["goal"] for r in hist), success, (key, "episode outcomes"))
                equal(sum(r["steps"] for r in hist) + d["episode_steps"], n, key)
                equal(len(hist), success + limit, key)
                starts = [r["start"] for r in hist] + [d["start_x"]]
                equal(starts, [rng(seed, i, "start").uniform(-.6, -.4)
                               for i in range(len(starts))], key)
                equal(set(starts).isdisjoint(R1_GRID), True, (key, "target overlap"))
                if state is not None:
                    equal((*d["state"], d["action"], d["episode_steps"]), state, key)
                if split:
                    equal((d["episode"], d["episode_steps"]), (0, 73), key)
                    equal(sha(branch), sha(path), (key, "CLI saved checkpoint"))
                    continue
                compare_runs(model, arm, str(seed), n)
                c = costs[arm, str(seed), n]
                c[:2] = [source_cost, 240] if arm == "warm" else [0, 0]
                c[3:6] = [sum(counts), d["episode_steps"], n + c[0]]
                if n:
                    run_cli(project, "adapt.py", "resume", branch, "--steps", n-73, "--out", reopened)
                    equal(sha(reopened), sha(path), (key, "CLI from step 73"))
                    resume_rows[arm, str(seed), n] = 73, sha(branch), sha(path), sha(reopened), "True"
                if n in (0, 24000) and seed == 11:
                    dest = temp / f"trace-{arm}-{n}.csv"
                    run_cli(project, "adapt.py", "trace", path, "--start", R1_GRID[0], "--csv", dest)
                    reference = list(simulate(model, R1_GRID[0], *CONDITIONS["headwind"]))
                    match_trace(read_table(dest), reference, key)
                    batch = output / "traces" / f"{arm}.{seed}.{n}.csv"
                    equal(sha(dest), sha(batch), (key, "interactive versus batch trace"))
                if n == BUDGETS[-1]:
                    for i, row in enumerate(hist):
                        auditable["headwind", arm, seed, i] = row["start"], row["steps"]
                    auditable["headwind", arm, seed, len(hist)] = d["start_x"], d["episode_steps"]
                    continuous = temp / f"{arm}.{seed}.continuous.json"
                    run_cli(project, "adapt.py", "train", "--seed", seed, "--init", arm,
                            "--steps", n, "--out", continuous)
                    equal(sha(continuous), sha(path), (key, "uninterrupted CLI"))
                    equal(sha(reopened), sha(path), (key, "resumed CLI"))
                    fingerprints[f"{arm}.{seed}"] = sha(path)
                    arms[arm] = starts
        shared = min(map(len, arms.values()))
        equal(arms["warm"][:shared], arms["cold"][:shared], (seed, "paired episode resets"))
        print(f"{seed} shared episode starts={shared}, warm={len(arms['warm'])}, cold={len(arms['cold'])}")

    equal(len(checked), len(trial_rows), "trial rows including duplicates")
    equal(checked, set(trials), "trial keys")
    columns = ("source_steps", "source_episodes", "target_steps", "completed_target_episodes",
               "steps_in_episode", "total_training_steps", "evaluation_steps")
    for row in read_table(output / "costs.csv"):
        key = row["method"], row["seed"], int(row["budget"])
        equal([int(row[k]) for k in columns], costs.pop(key), ("costs", key))
    equal(costs, {}, "missing cost records")
    for row in read_table(output / "resume.csv"):
        key = row["method"], row["seed"], int(row["budget"])
        equal((int(row["resume_step"]), row["split_sha256"], row["continuous_sha256"],
               row["reopened_sha256"], row["byte_equal"]), resume_rows.pop(key), key)
    equal(resume_rows, {}, "missing resume records")
    for row in read_table(output / "start-audit.csv"):
        key = row["condition"], row["method"], int(row["seed"]), int(row["episode"])
        expected = auditable.pop(key)
        equal((float(row["start"]), int(row["used_steps"]), row["matches_eval"]),
              (*expected, "False"), key)
    equal(auditable, {}, "missing audited starts")
    check_reports(output, results)
    print(json.dumps({"reference_trials": len(checked), "final_sha256": fingerprints}, sort_keys=True))


def check_reports(output, results):
    observed = read_table(output / "summary.csv")
    summary_keys = [(r["method"], r["seed"], int(r["budget"])) for r in observed]
    equal(set(summary_keys), set(results), "summary keys")
    equal(len(summary_keys), len(results), "duplicate summary")
    for row, key in zip(observed, summary_keys):
        samples = results[key]
        wins = [n for stop, n in samples if stop == "goal"]
        lengths = sorted(n for _, n in samples)
        median = statistics.median(wins) if wins else None
        equal((int(row["n"]), int(row["goals"]), int(row["truncated"]),
               float(row["median_success"]) if row["median_success"] else None,
               float(row["mean_capped"]), int(row["p90_capped"])),
              (32, len(wins), 32-len(wins), median, round(sum(lengths)/32, 3), lengths[28]),
              (key, "summary"))
    pair_rows = read_table(output / "pair-trials.csv")
    counts = {}
    seen = set()
    for row in pair_rows:
        seed, budget, trial = row["seed"], int(row["budget"]), int(row["trial"])
        other = row["method_b"]
        a = results["warm", seed, budget][trial]
        other_seed = "" if other == "rule" else seed
        other_budget = budget if other == "cold" else 0
        b = results[other, other_seed, other_budget][trial]
        rank_a = (a[0] == "goal", -a[1])
        rank_b = (b[0] == "goal", -b[1])
        outcome = "win" if rank_a > rank_b else "loss" if rank_a < rank_b else "tie"
        equal((row["stop_a"], int(row["steps_a"]), row["stop_b"], int(row["steps_b"]),
               row["outcome"], row["other_seed"], int(row["other_budget"]), float(row["start"]),
               row["method_a"]),
              (*a, *b, outcome, other_seed, other_budget, R1_GRID[trial], "warm"),
              (seed, budget, trial, other))
        group = seed, budget, other
        tag = group, trial
        equal(tag not in seen, True, ("duplicate pair", tag))
        seen.add(tag)
        bucket = counts.setdefault(group, dict(win=0, loss=0, tie=0))
        bucket[outcome] += 1
    equal(len(seen), 3*4*32*3, "paired trials")
    totals = read_table(output / "paired.csv")
    equal(len(totals), 3*4*3, "paired totals")
    for row in totals:
        group = row["seed"], int(row["budget"]), row["method_b"]
        expected = counts.pop(group)
        equal(tuple(int(row[k]) for k in ("wins", "ties", "losses", "n")),
              (expected["win"], expected["tie"], expected["loss"], 32), group)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="project directory from the candidate tree")
    parser.add_argument("--archived-results", type=Path,
                        help="compare this committed result directory to a fresh batch export")
    args = parser.parse_args()
    project = args.project.resolve()
    archive_checks(project)
    with tempfile.TemporaryDirectory(prefix="r1-review-") as name:
        temp = Path(name)
        output = temp / "independent-out"
        run_cli(project, "study_r1.py", output)
        if args.archived_results:
            saved = args.archived_results.resolve()
            def hashes(folder):
                return {str(f.relative_to(folder)): sha(f) for f in folder.rglob("*") if f.is_file()}
            equal(hashes(saved), hashes(output), "committed versus fresh results")
            print(f"byte-identical batch files={len(hashes(output))}")
        graphic = temp / "summary.svg"
        run_cli(project, "r1_chart.py", output, graphic)
        equal(sha(graphic), sha(project / "r1" / "transfer.svg"), "fresh SVG")
        print(f"regenerated SVG sha256={sha(graphic)}")
        r1_checks(project, output, temp)
