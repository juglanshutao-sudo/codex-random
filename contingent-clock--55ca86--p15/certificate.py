"""Independent auditor for the negative certificate dialect, using raw finite semantics."""
from collections import Counter
from itertools import product
from math import prod
from model import Invalid, Limit, fields, integer

OBSERVE_FIRST = "integer-closed/observe-then-act/v1"


def same(actual, expected):
    """JSON includes distinct boolean and numeric types; Python equality does not."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(same(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(same(x, y) for x, y in zip(actual, expected))
    return actual == expected


def require(ok, message):
    if not ok:
        raise Invalid("invalid counterstrategy: " + message)


def action_key(value, allowed):
    require(isinstance(value, list) and all(isinstance(x, str) and x in allowed for x in value)
            and len(value) == len(set(value)), "illegal action set")
    return tuple(sorted(value))


class Auditor:
    def __init__(self, net, budget):
        self.raw = net.raw
        self.controls = net.controls
        self.names = net.events
        self.budget = budget
        self.work = 0
        self.nodes = 0
        self.leaves = 0
        self.times = {}
        self.failures = {}
        self.horizon = net.h

    def charge(self, n=1):
        if self.work + n > self.budget:
            raise Limit("independent enumeration or proof traversal exceeds verify budget")
        self.work += n

    def propagate(self, world, controls):
        """Determine only activations whose causes are known, including any chains."""
        times = {"Z": 0, **controls}
        for _ in self.raw["links"]:
            for link, duration in zip(self.raw["links"], world):
                if link["start"] in times:
                    times[link["event"]] = times[link["start"]] + duration
        return times

    def enumerate(self):
        links = self.raw["links"]
        world_count = prod(l["max"] - l["min"] + 1 for l in links)
        self.charge(world_count * (self.horizon+1) ** len(self.controls))
        for world in product(*(range(l["min"], l["max"]+1) for l in links)):
            legal, failures = [], Counter()
            for ticks in product(range(self.horizon+1), repeat=len(self.controls)):
                times = self.propagate(world, dict(zip(self.controls, ticks)))
                errors = ["horizon/" + k for k, t in times.items() if t > self.horizon]
                errors.extend(r["id"] for r in self.raw["rules"]
                              if not r["min"] <= times[r["to"]] - times[r["from"]] <= r["max"])
                if errors:
                    failures.update(errors)
                else:
                    legal.append(times)
            self.times[world], self.failures[world] = legal, dict(failures)

    def world(self, value):
        require(isinstance(value, dict) and set(value) == set(self.names), "incorrect duration keys")
        key = tuple(integer(value[k], k) for k in self.names)
        require(key in self.times, "duration outside declared worlds")
        return key

    def validate_row(self, row):
        fields(row, ("durations", "feasible_schedules", "witness", "violation_counts_over_all_schedules"))
        world = self.world(row["durations"])
        options = self.times[world]
        require(same(row["feasible_schedules"], len(options)), "incorrect schedule count")
        require(same(row["violation_counts_over_all_schedules"], self.failures[world]), "incorrect violation counts")
        self.charge(len(options))
        witness = row["witness"]
        require(any(same(witness, s) for s in options) if options else witness is None, "illegal schedule witness")
        return world

    def node(self, obj, t, worlds, fired):
        self.charge()
        self.nodes += 1
        require(t <= self.horizon, "proof goes past horizon")
        fields(obj, ("tick", "observe", "possible_worlds", "every_action_loses"))
        require(same(obj["tick"], t), "incorrect decision tick")
        observed = action_key(obj["observe"], self.names)
        live = {}
        for w, schedules in worlds.items():
            self.charge()
            known = self.propagate(w, fired)
            seen = tuple(sorted(k for k in self.names if known.get(k) == t))
            if seen == observed:
                live[w] = schedules
        require(live and same(len(live), obj["possible_worlds"]), "impossible observation or incorrect belief size")
        remaining = sorted(set(self.controls) - set(fired))
        branches = obj["every_action_loses"]
        require(isinstance(branches, list), "action branches must be a list")
        used = set()
        for b in branches:
            require(isinstance(b, dict) and "action" in b, "missing action")
            action = action_key(b["action"], remaining)
            require(action not in used, "duplicate action branch")
            used.add(action)
            next_options = {}
            allowed = {}
            for world, schedules in live.items():
                self.charge(len(schedules))
                possible = set()
                kept = []
                for s in schedules:
                    proposal = tuple(k for k in remaining if s[k] == t)
                    possible.add(proposal)
                    if proposal == action:
                        kept.append(s)
                next_options[world], allowed[world] = kept, possible
            if "then" in b:
                fields(b, ("action", "then"))
                require(all(next_options.values()), "invalid continuation through an impossible action")
                self.node(b["then"], t + 1, next_options, {**fired, **dict.fromkeys(action, t)})
            else:
                fields(b, ("action", "no_completion_in", "feasible_actions_in_that_world"))
                bad = self.world(b["no_completion_in"])
                require(bad in live, "leaf witness outside observable history")
                require(not next_options[bad], "claimed impossible action has a completion")
                listed = b["feasible_actions_in_that_world"]
                require(isinstance(listed, list), "list of feasible actions required")
                options = [action_key(v, remaining) for v in listed]
                require(set(options) == allowed[bad] and len(options) == len(set(options)),
                        "incorrect feasible actions in leaf")
                self.leaves += 1
        require(len(used) == 2 ** len(remaining), "missing action branch")


def verify(net, report, budget):
    if budget < 0:
        raise Invalid("verify budget must be nonnegative")
    require(isinstance(report, dict) and same(report.get("schema"), 1)
            and report.get("semantics") == OBSERVE_FIRST and report.get("status") == "UNCONTROLLABLE",
            "expected an integer observe-first loss report")
    require(report.get("network_sha256") == net.digest, "network fingerprint mismatch")
    auditor = Auditor(net, budget)
    try:
        auditor.enumerate()
        rows = report.get("scenarios")
        require(isinstance(rows, list), "missing scenario catalogue")
        seen = [auditor.validate_row(row) for row in rows]
        require(len(set(seen)) == len(seen) == len(auditor.times), "incomplete scenario catalogue")
        require(same(report.get("scenario_count"), len(seen)), "incorrect scenario count")
        weak = all(auditor.times.values())
        require(same(report.get("every_scenario_feasible"), weak), "incorrect baseline")
        proof = report.get("counterstrategy")
        if weak:
            auditor.node(proof, 0, auditor.times, {})
        else:
            fields(proof, ("infeasible_scenario",))
            bad = auditor.validate_row(proof["infeasible_scenario"])
            require(not auditor.times[bad], "claimed infeasible world has a schedule")
            auditor.leaves = 1
    except Limit as exc:
        return dict(status="UNKNOWN", reason=str(exc), work=auditor.work, budget=budget)
    return dict(status="VERIFIED", network_sha256=net.digest, worlds=len(seen),
                decision_nodes=auditor.nodes, failure_leaves=auditor.leaves, work=auditor.work, budget=budget)
