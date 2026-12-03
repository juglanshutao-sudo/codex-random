"""AND over observation classes, OR over simultaneous action sets."""
from collections import Counter, defaultdict
from itertools import combinations, product
from model import Limit

SEMANTICS = "integer-closed/observe-then-act/v1"


def actions(remaining):
    for count in range(len(remaining) + 1):
        yield from combinations(sorted(remaining), count)


def complete_catalog(net, budget):
    if net.search_slots() > budget:
        raise Limit(f"need {net.search_slots()} schedule checks, budget {budget}")
    by_world, rows = {}, []
    for world in net.scenarios():
        durations = dict(zip(net.events, world))
        options, failed_rules = [], Counter()
        for ticks in product(range(net.h + 1), repeat=len(net.controls)):
            times = net.schedule(durations, ticks)
            errors = net.violations(times)
            if errors:
                failed_rules.update(errors)
            else:
                options.append(times)
        by_world[world] = options
        rows.append({"durations": durations, "feasible_schedules": len(options),
                     "witness": next(iter(options), None),
                     "violation_counts_over_all_schedules": dict(sorted(failed_rules.items()))})
    return by_world, rows


def check(net, slots=100000, nodes=60000):
    report = {"schema": 1, "semantics": SEMANTICS, "network_sha256": net.digest,
              "schedule_checks_required": net.search_slots(), "schedule_budget": slots, "game_budget": nodes}
    steps = 0

    def charge():
        nonlocal steps
        steps += 1
        if steps > nodes:
            raise Limit(f"game work budget {nodes} exceeded")

    def visit(catalog, tick, remaining):
        charge()
        if tick > net.h:
            return True, {"done": True}
        # Positive link durations make this observation fixed within each world:
        # every predecessor control before tick is fixed by the shared history.
        groups = defaultdict(dict)
        for world, schedules in catalog.items():
            obs = net.tick_events(schedules[0], net.events, tick)
            groups[obs][world] = schedules
        branches = []
        for obs, worlds in sorted(groups.items()):
            options = {}
            for world, schedules in worlds.items():
                groups_by_action = defaultdict(list)
                for schedule in schedules:
                    key = net.tick_events(schedule, remaining, tick)
                    groups_by_action[key].append(schedule)
                options[world] = groups_by_action
            rejections = []
            for action in actions(remaining):
                charge()
                excluded = next((w for w in worlds if action not in options[w]), None)
                if excluded is not None:
                    rejections.append({"action": list(action), "no_completion_in": dict(zip(net.events, excluded)),
                                       "feasible_actions_in_that_world": [list(k) for k in sorted(options[excluded])]})
                    continue
                narrowed = {w: options[w][action] for w in worlds}
                ok, child = visit(narrowed, tick + 1, remaining.difference(action))
                if ok:
                    branches.append({"observe": list(obs), "act": list(action), "next": child})
                    break
                rejections.append({"action": list(action), "then": child})
            else:
                return False, {"tick": tick, "observe": list(obs), "possible_worlds": len(worlds),
                               "every_action_loses": rejections}
        return True, {"tick": tick, "branches": branches}

    try:
        catalog, rows = complete_catalog(net, slots)
        weak = all(catalog.values())
        report.update(scenarios=rows, scenario_count=len(rows), every_scenario_feasible=weak)
        if weak:
            ok, cert = visit(catalog, 0, set(net.controls))
            report["status"] = "CONTROLLABLE" if ok else "UNCONTROLLABLE"
            report["policy" if ok else "counterstrategy"] = cert
        else:
            impossible = next(r for r in rows if r["witness"] is None)
            report.update(status="UNCONTROLLABLE", counterstrategy={"infeasible_scenario": impossible})
    except Limit as exc:
        report.update(status="UNKNOWN", reason=str(exc))
    report["game_work_units"] = steps
    return report
