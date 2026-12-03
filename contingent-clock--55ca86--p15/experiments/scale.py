"""Deterministic scale sweep, graph/tree replay equality and certificate adversaries."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certificate import verify
from dispatch import replay
from game import check
from model import Invalid, Network, load
from strategy import Program, compact
from verify import audit_run, random_cases


def serial(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def compare(net, report):
    graph = compact(net, report)
    program = Program(net, json.loads(serial(graph)))
    digest, runs = sha256(), 0
    for world in net.scenarios():
        durations = dict(zip(net.events, world))
        a = replay(net, report, durations)
        b = replay(net, program, durations)
        assert a == b
        audit_run(net.raw, b)
        digest.update(serial(b))
        runs += 1
    return dict(**graph["compression"], tree_body_bytes=len(serial(report["policy"])),
                graph_body_bytes=len(serial(graph["policy_graph"])), runs=runs, trace_sha256=digest.hexdigest())


def scale_case(n):
    links = [{"event":f"S{i}","start":"Z","min":1,"max":2} for i in range(n)]
    anchor = "S0" if n else "Z"
    return {"name":f"independent-signals-{n}", "horizon":7, "controls":["Cue"], "links":links,
            "rules":[{"id":"cue_after","from":anchor,"to":"Cue","min":1,"max":1}]}


def boundary(net):
    first = check(net)
    required = net.search_slots()
    game = first["game_work_units"]
    results = {
        "synthesis_slots": required, "game_work": game,
        "slots_one_short": check(net, required-1, game)["status"],
        "game_one_short": check(net, required, game-1)["status"],
        "both_exact": check(net, required, game)["status"],
    }
    assert results["slots_one_short"] == results["game_one_short"] == "UNKNOWN"
    assert results["both_exact"] == first["status"]
    return results


def expect_invalid(call):
    try:
        call()
    except Invalid as exc:
        return str(exc)
    raise AssertionError("damaged artifact accepted")


def adversaries():
    raw = load(ROOT/"examples/before.json")
    raw["links"].append({"event":"Badge","start":"Z","min":1,"max":2})
    raw["links"][0].update(min=3,max=4)
    net = Network(raw)
    loss = check(net)
    assert verify(net, loss, 2000000)["status"] == "VERIFIED"
    damaged = deepcopy(loss)
    # The chosen environment keeps Badge hidden at t=1. Descendant leaves cannot use Badge=1.
    cursor = damaged["counterstrategy"]
    while cursor["tick"] < 2:
        cursor = next(b["then"] for b in cursor["every_action_loses"] if "then" in b)
    leaf = next(b for b in cursor["every_action_loses"] if "no_completion_in" in b)
    before = dict(leaf["no_completion_in"])
    leaf["no_completion_in"]["Badge"] = 3 - before["Badge"]
    first = expect_invalid(lambda: verify(net, damaged, 2000000))
    assert "outside observable history" in first

    after = Network(load(ROOT/"examples/after.json"))
    report = check(after)
    forged = deepcopy(report)
    forged["status"] = "UNCONTROLLABLE"
    forged["counterstrategy"] = load(ROOT/"demo/before.counter.json")["counterstrategy"]
    forged.pop("policy")
    second = expect_invalid(lambda: verify(after, forged, 2000000))
    assert "has a completion" in second
    g = compact(after, report)
    bad = deepcopy(g)
    r = bad["policy_graph"]["root"]
    bad["policy_graph"]["nodes"][r]["branches"][0]["next"] = r
    third = expect_invalid(lambda: Program(after, bad))
    missing = deepcopy(g)
    branch_node = next(n for n in missing["policy_graph"]["nodes"] if len(n.get("branches", [])) > 1)
    branch_node["branches"].pop()
    def run_missing():
        program = Program(after, missing)
        for w in after.scenarios():
            replay(after, program, dict(zip(after.events,w)))
    fourth = expect_invalid(run_missing)
    return dict(network=raw, original_leaf=before, outside_history=first, genuine_positive_catalogue_forgery=second,
                graph_cycle=third, graph_branch_removed=fourth)


def main():
    sweep = []
    for n in range(9):
        net = Network(scale_case(n))
        result = check(net)
        sweep.append(dict(network=net.raw, replay_steps=(net.h+1)*result["scenario_count"],
                          **boundary(net), **compare(net, result)))
    cases = [load(p) for p in sorted((ROOT/"examples").glob("*.json"))]+list(random_cases())
    accepted = []
    for raw in cases:
        net = Network(raw)
        result = check(net)
        if result["status"] == "CONTROLLABLE":
            accepted.append(dict(case=raw["name"],**compare(net,result)))
    print(json.dumps(dict(sweep=sweep, positive_corpus=accepted,
                          negative_budget=boundary(Network(load(ROOT/"examples/before.json"))),
                          adversaries=adversaries()), indent=2))


if __name__ == "__main__":
    main()
