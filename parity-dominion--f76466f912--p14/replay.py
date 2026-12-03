"""Walk a pair of positional policies, then independently check a saved play."""
import json


def overrides_for(game, pairs):
    if not isinstance(pairs, list):
        raise ValueError("overrides must be a list of vertex/successor pairs")
    overrides = {}
    for pair in pairs:
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2 or
                any(type(i) is not int for i in pair)):
            raise ValueError("each override needs integer vertex and successor")
        v, w = pair
        if v not in game or w not in game[v].edges:
            raise ValueError(f"override {v} -> {w} is not a game edge")
        if v in overrides:
            raise ValueError(f"multiple overrides for vertex {v}")
        overrides[v] = w
    return overrides


def decision(game, cert, overrides, v):
    node = game[v]
    if v in overrides:
        move, source = overrides[v], "override"
    elif cert[v][1] is not None:
        move, source = cert[v][1], "certificate"
    else:
        move, source = node.edges[0], "first-successor"
    return {"vertex": v, "owner": node.owner, "priority": node.priority,
            "label": node.label, "move": move, "source": source}


def play(game, cert, start, pairs):
    if start not in game:
        raise ValueError(f"unknown start vertex {start}")
    overrides = overrides_for(game, pairs)
    index = {}
    states = []
    decisions = []
    v = start
    while v not in index:
        index[v] = len(states)
        states.append(v)
        action = decision(game, cert, overrides, v)
        decisions.append(action)
        v = action["move"]
    loop = index[v]
    cycle = states[loop:] + [v]
    peak = max(game[w].priority for w in cycle)
    return {"start": start, "overrides": pairs, "prefix": states[:loop+1],
            "cycle": cycle, "decisions": decisions, "max_priority": peak,
            "winner": peak % 2, "certified_winner": cert[start][0]}


def audit_play(game, cert, report):
    """Check the provided lasso directly, without calling the walk generator."""
    if not isinstance(report, dict) or type(report.get("start")) is not int or report["start"] not in game:
        return {"valid": False, "reason": "invalid-start"}
    try:
        overrides = overrides_for(game, report.get("overrides"))
    except ValueError as exc:
        return {"valid": False, "reason": str(exc)}
    prefix, cycle = report.get("prefix"), report.get("cycle")
    if not isinstance(prefix, list) or not prefix or not isinstance(cycle, list) or len(cycle) < 2:
        return {"valid": False, "reason": "incomplete-lasso"}
    if any(type(v) is not int or v not in game for v in prefix + cycle):
        return {"valid": False, "reason": "invalid-vertex"}
    if prefix[0] != report["start"] or prefix[-1] != cycle[0] or cycle[-1] != cycle[0]:
        return {"valid": False, "reason": "disconnected-lasso"}
    route = prefix + cycle[1:]
    if len(set(route[:-1])) != len(route)-1:
        return {"valid": False, "reason": "early-repetition"}
    actions = report.get("decisions")
    if not isinstance(actions, list) or len(actions) != len(route)-1:
        return {"valid": False, "reason": "decision-count"}
    for v, w, recorded in zip(route, route[1:], actions):
        expected = decision(game, cert, overrides, v)
        if w != expected["move"] or json.dumps(recorded, sort_keys=True) != json.dumps(expected, sort_keys=True):
            return {"valid": False, "reason": "decision-mismatch", "vertex": v}
    peak = max(game[v].priority for v in cycle)
    outcome = {"max_priority": peak, "winner": peak % 2, "certified_winner": cert[prefix[0]][0]}
    for key, expected in outcome.items():
        if type(report.get(key)) is not int or report[key] != expected:
            return {"valid": False, "reason": "outcome-mismatch", "field": key}
    return {"valid": True, "start": prefix[0], **outcome}
