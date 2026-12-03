"""Dispatcher takes current observations only. Simulation owns hidden durations."""
import json
from model import Invalid, fields, integer, parse
from game import SEMANTICS


def event_set(value, allowed, label):
    if (not isinstance(value, list) or any(not isinstance(k, str) or k not in allowed for k in value)
            or len(set(value)) != len(value)):
        raise Invalid(f"{label}: expected a list of distinct known events")
    return sorted(value)


def check_header(net, report):
    if (not isinstance(report, dict) or report.get("status") != "CONTROLLABLE"
            or report.get("network_sha256") != net.digest or report.get("semantics") != SEMANTICS):
        raise Invalid("need a CONTROLLABLE policy with matching network and semantics")


def execute(net, report, observe, emit):
    check_header(net, report)
    node, times = report.get("policy"), {"Z": 0}
    for tick in range(net.h + 1):
        seen = event_set(observe(tick, dict(times)), net.events, f"tick {tick} observation")
        if any(k in times for k in seen):
            raise Invalid(f"tick {tick}: repeated observation")
        for link in net.links:
            if link.event in seen:
                if link.start not in times or not link.low <= tick - times[link.start] <= link.high:
                    raise Invalid(f"tick {tick}: {link.event} outside its activated window")
            elif (link.event not in times and link.start in times
                  and tick >= times[link.start] + link.high):
                raise Invalid(f"tick {tick}: missing {link.event} at its deadline")
        if not isinstance(node, dict) or node.get("tick") != tick or not isinstance(node.get("branches"), list):
            raise Invalid(f"tick {tick}: malformed policy")
        matches = [b for b in node["branches"] if isinstance(b, dict) and b.get("observe") == seen]
        if len(matches) != 1:
            raise Invalid(f"tick {tick}: observation absent or ambiguous in policy")
        branch = matches[0]
        act = event_set(branch.get("act"), net.controls, f"tick {tick} action")
        if any(k in times for k in act):
            raise Invalid(f"tick {tick}: repeated action in policy")
        times.update(dict.fromkeys(seen + act, tick))
        emit({"tick": tick, "observe": seen, "act": act})
        node = branch.get("next")
    if node != {"done": True} or set(times) != set(net.names):
        raise Invalid("unfinished schedule or missing terminal policy node")
    errors = net.violations(times)
    if errors:
        raise Invalid("schedule violates: " + ", ".join(errors))
    return times


def driver(net, durations):
    fields(durations, net.events)
    for link in net.links:
        d = integer(durations[link.event], link.event)
        if not link.low <= d <= link.high:
            raise Invalid(f"{link.event}: duration outside inclusive interval")

    def sense(tick, previous):
        return [l.event for l in net.links if l.start in previous and previous[l.start] + durations[l.event] == tick]
    return sense


def replay(net, report, durations):
    trace = []
    times = execute(net, report, driver(net, durations), trace.append)
    return {"durations": durations, "trace": trace, "times": times}


def read_observation(stream, tick):
    line = stream.readline()
    if not line:
        raise Invalid(f"tick {tick}: observation stream ended early")
    row = parse(line)
    fields(row, ("tick", "observe"))
    if integer(row["tick"], "tick") != tick:
        raise Invalid(f"expected tick {tick}")
    return row["observe"]
