"""Stable partner certificates for strict complete bipartite preferences."""
from collections import deque
from hashlib import sha256
import json


class Invalid(ValueError):
    """An input or certificate does not satisfy its public format."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


class Profile:
    def __init__(self, data):
        require(isinstance(data, dict) and set(data) == {"left", "right"},
                "profile must have exactly 'left' and 'right' sides")
        self.left, self.right = data["left"], data["right"]
        for side in (self.left, self.right):
            require(isinstance(side, dict) and side, "each side must be a nonempty object")
            require(all(isinstance(k, str) and k.strip() for k in side), "participant IDs must be nonempty strings")
        require(len(self.left) == len(self.right), "the two sides must have equal size")
        for side, other in ((self.left, self.right), (self.right, self.left)):
            expected = set(other)
            for person, order in side.items():
                require(isinstance(order, list) and all(isinstance(k, str) for k in order)
                        and len(order) == len(expected) and set(order) == expected,
                        f"{person!r} must rank every participant on the opposite side exactly once")
        self.lrank = self.ranks(self.left)
        self.rrank = self.ranks(self.right)
        canonical = json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        self.digest = sha256(canonical.encode("ascii")).hexdigest()

    @staticmethod
    def ranks(rows):
        return {person: {choice: i for i, choice in enumerate(order)} for person, order in rows.items()}

    def blockers(self, matching):
        require(isinstance(matching, dict) and set(matching) == set(self.left)
                and all(isinstance(b, str) for b in matching.values())
                and set(matching.values()) == set(self.right), "matching must be a complete left-to-right bijection")
        inverse = {b: a for a, b in matching.items()}
        found = []
        for a, row in self.left.items():
            for b in row:
                if b == matching[a]:
                    break
                if self.rrank[b][a] < self.rrank[b][inverse[b]]:
                    found.append({"left": a, "right": b, "current_right": matching[a], "current_left": inverse[b]})
        return found


def deferred_acceptance(choices, receiver_ranks):
    free = deque(sorted(choices))
    cursor = {p: 0 for p in choices}
    held, trace = {}, []
    while free:
        p = free.popleft()
        if cursor[p] == len(choices[p]):
            continue
        q = choices[p][cursor[p]]
        cursor[p] += 1
        incumbent = held.get(q)
        if incumbent is None or receiver_ranks[q][p] < receiver_ranks[q][incumbent]:
            dismissed = incumbent
            held[q] = p
        else:
            dismissed = p
        trace.append([p, q, dismissed])
        if dismissed is not None:
            free.append(dismissed)
    return {p: q for q, p in held.items()}, trace


def force(profile, a, b):
    require(a in profile.left and b in profile.right, "unknown participant on specified side")
    # cutoff lists name the people who must do strictly better than the reserved endpoint.
    left_guard = profile.right[b][:profile.rrank[b][a]]
    right_guard = profile.left[a][:profile.lrank[a][b]]
    left_guard_set, right_guard_set = set(left_guard), set(right_guard)
    choices = {}
    for p, row in profile.left.items():
        if p == a:
            continue
        allowed = []
        for q in row:
            if q == b:
                continue
            if p in left_guard_set and profile.lrank[p][q] > profile.lrank[p][b]:
                continue
            if q in right_guard_set and profile.rrank[q][p] > profile.rrank[q][a]:
                continue
            allowed.append(q)
        choices[p] = allowed
    partial, trace = deferred_acceptance(choices, profile.rrank)
    result = {"pair": [a, b]}
    if len(partial) == len(choices):
        witness = {**partial, a: b}
        if profile.blockers(witness):
            raise RuntimeError("reduction produced a blocking pair in the original profile")
        return {**result, "status": "supported", "matching": witness}
    return {**result, "status": "rejected", "must_beat_right": left_guard,
            "must_beat_left": right_guard, "partial_matching": partial,
            "unmatched_left": sorted(set(choices) - partial.keys()),
            "unmatched_right": sorted(set(profile.right) - {b} - set(partial.values())),
            "proposals": trace}


def certificate(profile, a, b):
    return {"format": "partner-witness/1", "kind": "pair", "profile_sha256": profile.digest,
            "decision": force(profile, a, b)}


def atlas(profile):
    extremes = {}
    for name, proposers, ranks in (("left", profile.left, profile.rrank), ("right", profile.right, profile.lrank)):
        assignment, proposals = deferred_acceptance(proposers, ranks)
        if name == "right":
            assignment = {p: q for q, p in assignment.items()}
        if profile.blockers(assignment):
            raise RuntimeError("unstable extremum")
        extremes[name] = {"matching": assignment, "proposals": proposals}
    decisions, partners = [], {}
    for a in sorted(profile.left):
        partners[a] = []
        for b in profile.left[a]:
            decision = force(profile, a, b)
            if decision["status"] == "supported":
                partners[a].append(b)
            decisions.append(decision)
    return {"format": "partner-witness/1", "kind": "atlas", "profile_sha256": profile.digest,
            "partners": partners, "extremes": extremes, "decisions": decisions}
