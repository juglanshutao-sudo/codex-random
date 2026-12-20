"""Reopen the rehearsal deliverables in fresh CLI processes, using Python 3.10+."""
import json
from copy import deepcopy
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer


HERE = Path(__file__).resolve().parent
CLOCK = HERE.parent / "clock.py"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*arguments, error=None):
    command = [sys.executable, "-B", str(CLOCK), *map(str, arguments)]
    proc = subprocess.run(command, input="", text=True, capture_output=True, timeout=30)
    if error is None:
        require(proc.returncode == 0, f"{arguments[0]} failed: {proc.stderr}")
        return proc.stdout
    require(proc.returncode == 2 and error in proc.stderr,
            f"expected rejection containing {error!r}, got {proc.returncode}: {proc.stderr}")
    return proc.stderr.strip()


def load_report(command, *args):
    return json.loads(run(command, *args))


def saved_check(network, path, *options):
    run("check", network, *options, "--out", path)
    return json.loads(path.read_text(encoding="utf-8"))


def check_budget(network, report, scratch):
    """Run both sides of each synthesis limit with the same network."""
    results = {}
    for option, field in [("--schedule-budget", "schedule_checks_required"),
                          ("--game-budget", "game_work_units")]:
        enough = report[field]
        if not enough:  # A statically impossible world needs no game search.
            continue
        path = scratch / "partial.json"
        partial = saved_check(network, path, option, enough - 1)
        require(partial["status"] == "UNKNOWN" and "reason" in partial
                and not ({"policy", "counterstrategy"} & partial.keys()),
                f"{option} mislabeled a partial report")
        run("dispatch", network, path, error="need a CONTROLLABLE policy")
        run("verify-counter", network, path, error="expected an integer observe-first loss report")
        full = load_report("check", network, option, enough)
        require(full["status"] == report["status"], f"{option} boundary disagrees")
        results[option] = [enough - 1, "UNKNOWN", enough, full["status"]]
    return results


def dispatch_one_tick_at_a_time(network, policy, feed):
    """Withhold every future observation until the current action has been read."""
    command = [sys.executable, "-B", str(CLOCK), "dispatch", str(network), str(policy)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as proc:
        timeout = Timer(30, proc.kill)
        timeout.start()
        try:
            live = []
            for observation in feed:
                proc.stdin.write(json.dumps(observation) + "\n")
                proc.stdin.flush()
                response = proc.stdout.readline()
                require(response, "dispatch stopped before acknowledging the tick")
                live.append(json.loads(response))
            proc.stdin.close()
            live.extend(json.loads(line) for line in proc.stdout)
            require(proc.wait() == 0, f"live dispatch failed: {proc.stderr.read()}")
            return live
        finally:
            timeout.cancel()
            if proc.poll() is None:
                proc.kill()


def check_positive(network, tree, exported, window):
    run("compact", network, tree, "--out", exported)
    graph = HERE / "evidence" / (network.stem + ".graph.json")
    require(json.loads(exported.read_text(encoding="utf-8")) == json.loads(graph.read_text(encoding="utf-8")),
            "supplied compact graph differs from rebuilt export")
    by_tree = load_report("replay", network, tree, "--all", "--replay-budget", 20)
    by_graph = load_report("replay", network, graph, "--all", "--replay-budget", 20)
    require(by_tree == by_graph and by_graph["status"] == "VERIFIED"
            and by_graph["verified"] == 4, "tree and compact graph replays differ")
    short = load_report("replay", network, graph, "--all", "--replay-budget", 19)
    require(short["status"] == "UNKNOWN" and short["verified"] == 0, "short replay certified")
    shared = {}
    seen = set()
    outcomes = []
    for result in by_graph["runs"]:
        world = result["durations"]
        proof, go = world["Proof"], world["Go"]
        seen.add((proof, go))
        rows = [{"tick": t, "observe": sorted(key for key in world if world[key] == t)}
                for t in range(5)]
        trace = result["trace"]
        times = result["times"]
        require(len(trace) == 5 and times["Go"] == go and times["Proof"] == proof
                and times["Cut"] == go >= proof and window[0] <= times["Beat"] - go <= window[1],
                f"trace violates rehearsal rule in {world}")
        prefix = ()
        for row, step in zip(rows, trace):
            tick = row["tick"]
            actions = tuple(k for k in ("Beat", "Cut") if times[k] == tick)
            require(step == {**row, "act": list(actions)}, f"trace/time mismatch at {row}")
            prefix += (tuple(row["observe"]),)
            require(shared.setdefault(prefix, actions) == actions, "action consulted future signals")
        for policy in (tree, graph):
            # Input contains observed names through the current row only. The policy
            # never receives the hidden world; reverse the co-occurring names for graph.
            feed = [{**row, "observe": list(reversed(row["observe"]))} if policy == graph else row
                    for row in rows]
            live = dispatch_one_tick_at_a_time(network, policy, feed)
            require(live == [*trace, {"finished": times}], f"dispatch diverges in {world}")
        outcomes.append({"Proof": proof, "Go": go, "Cut": times["Cut"], "Beat": times["Beat"]})
    require(seen == set(product((1, 2), (2, 3))), "unexpected world coverage")
    return {"replay_budget": [19, "UNKNOWN", 20, "VERIFIED"], "worlds": outcomes,
            "distinct_observed_prefixes": len(shared), "live_dispatches": 8}


def check_negative(network, report, scratch):
    path = HERE / "evidence" / (network.stem + ".counter.json")
    require(report == json.loads(path.read_text(encoding="utf-8")), "supplied counter differs from rebuilt export")
    verified = load_report("verify-counter", network, path)
    work = verified["work"]
    short = load_report("verify-counter", network, path, "--verify-budget", work - 1)
    enough = load_report("verify-counter", network, path, "--verify-budget", work)
    require(verified["status"] == enough["status"] == "VERIFIED" and short["status"] == "UNKNOWN",
            "counter-verification budget mislabeled")
    output = {"verify_budget": [work - 1, "UNKNOWN", work, "VERIFIED"],
              "every_scenario_feasible": report["every_scenario_feasible"]}
    if network.stem == "late-proof":
        require(not report["every_scenario_feasible"] and
                report["counterstrategy"]["infeasible_scenario"]["durations"] == {"Proof": 3, "Go": 2},
                "late proof did not identify the impossible world")
        return output
    require(report["every_scenario_feasible"], "exact lead should have an offline schedule in every world")
    changed = deepcopy(report)
    changed["counterstrategy"]["every_action_loses"].pop()
    invalid = scratch / "tampered-counter.json"
    invalid.write_text(json.dumps(changed), encoding="utf-8")
    dropped = run("verify-counter", network, invalid, error="missing action branch")
    changed = deepcopy(report)
    prefix = next(b["then"] for b in changed["counterstrategy"]["every_action_loses"] if b["action"] == [])
    require(prefix["tick"] == 1, "expected a first-beat decision after initial wait")
    leaf = next(b for b in prefix["every_action_loses"] if "no_completion_in" in b)
    # Swap one admissible proof time for the other. At this tick observing Proof
    # and hearing silence distinguish the worlds; the Go time and digest stay valid.
    original = dict(leaf["no_completion_in"])
    leaf["no_completion_in"]["Proof"] = 3 - original["Proof"]
    invalid.write_text(json.dumps(changed), encoding="utf-8")
    false_world = run("verify-counter", network, invalid, error="leaf witness outside observable history")
    output["tamper_rejections"] = {"omitted_action": dropped, "wrong_history": false_world,
                                   "observation": prefix["observe"], "original": original,
                                   "substituted": leaf["no_completion_in"]}
    return output


def compare_oracle(report, details, oracle):
    feasible = {f"Proof={row['durations']['Proof']},Go={row['durations']['Go']}": row["feasible_schedules"]
                for row in report["scenarios"]}
    expected = {key: len(world["legal_times"]) for key, world in oracle["worlds"].items()}
    require(feasible == expected and report["every_scenario_feasible"] == all(expected.values()),
            "offline feasibility differs from independent enumeration")
    truth = oracle["models"]["observe_then_act"]
    count = truth["compatible_assignments"]
    require((report["status"] == "CONTROLLABLE") == (count > 0), "online decision differs from oracle")
    if count:
        require(count == 1, "rehearsal expected a unique observable action table")
        times = {f"Proof={row['Proof']},Go={row['Go']}": {"Cut": row["Cut"], "Beat": row["Beat"]}
                 for row in details["worlds"]}
        require(times == truth["sample"], "reopened graph differs from independent world's action table")
    return {"world_counts_match": True, "online_tables": count,
            "independently_matched_action_tables": int(count > 0)}


def main():
    oracle = subprocess.run([sys.executable, "-B", str(HERE / "oracle.py")], check=True,
                            capture_output=True, text=True, timeout=30)
    reference = json.loads(oracle.stdout)
    results = {}
    with TemporaryDirectory() as folder:
        scratch = Path(folder)
        for name in ("post", "wide-lead", "exact-lead", "late-proof"):
            network = HERE / (name + ".json")
            tree = scratch / (name + ".report.json")
            report = saved_check(network, tree)
            window = {"post": (1, 1), "wide-lead": (-2, -1)}.get(name)
            status = "CONTROLLABLE" if window else "UNCONTROLLABLE"
            require(report["status"] == status, f"{name}: expected {status}")
            if window:
                details = check_positive(network, tree, scratch / (name + ".graph.json"), window)
            else:
                details = check_negative(network, report, scratch)
            results[name] = {"status": status, "packaged_export_reopened": True, **details,
                             "oracle_check": compare_oracle(report, details, reference[name]),
                             "synthesis_limits": check_budget(network, report, scratch)}
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
