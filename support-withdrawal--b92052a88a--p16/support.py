"""Enumerate inclusion-minimal direct-root sets for a positive ground query."""
from collections import defaultdict, deque


class Exhausted(Exception):
    """The caller's closure evaluation budget has been consumed."""


class RootSearch:
    def __init__(self, machine, target):
        self.target = target
        self.uses = defaultdict(list)
        self.edges = []
        # Only rules that can fire with every current root can contribute under
        # a subset. Walk those inputs backwards from the query before searching.
        seen = {target}
        pending = [target]
        while pending:
            term = pending.pop()
            for rid in sorted(machine.producing.get(term, ())):
                rule = machine.rules[rid]
                if rid not in machine.enabled or not rule.body <= machine.truth:
                    continue
                edge = len(self.edges)
                self.edges.append((len(rule.body), rule.head))
                for premise in rule.body:
                    self.uses[premise].append(edge)
                    if premise not in seen:
                        seen.add(premise)
                        pending.append(premise)
        self.roots = sorted(seen & machine.roots)

    def decode(self, mask):
        return [name for i, name in enumerate(self.roots) if (mask >> i) & 1]

    def derives(self, mask):
        queue = deque(self.decode(mask))
        known = set(queue)
        missing = [arity for arity, _ in self.edges]
        while queue:
            term = queue.popleft()
            if term == self.target:
                return True
            for edge in self.uses[term]:
                missing[edge] -= 1
                if missing[edge] == 0:
                    head = self.edges[edge][1]
                    if head not in known:
                        known.add(head)
                        queue.append(head)
        return False

    def minimal(self, limit, budget, *, withdrawals=False):
        if limit <= 0 or budget <= 0:
            raise ValueError("root-set limit and evaluation budget must both be positive")
        universe = (1 << len(self.roots)) - 1
        cache = {}

        def satisfies(mask):
            if mask not in cache:
                if len(cache) >= budget:
                    raise Exhausted
                if withdrawals:
                    cache[mask] = not self.derives(universe ^ mask)
                else:
                    cache[mask] = self.derives(mask)
            return cache[mask]

        pending = [universe]
        scheduled = {universe}
        solutions = set()
        reason = None
        try:
            while pending:
                candidate = pending.pop()
                if not satisfies(candidate):
                    continue
                # A known solution already inside candidate can provide the same
                # branching guarantee without minimizing this region again.
                witness = next((s for s in sorted(solutions) if s & candidate == s), None)
                if witness is None:
                    witness = candidate
                    bits = candidate
                    while bits:
                        bit = bits & -bits
                        bits ^= bit
                        if satisfies(witness ^ bit):
                            witness ^= bit
                    if len(solutions) == limit:
                        reason = "limit"
                        break
                    solutions.add(witness)
                # Every different minimal solution omits some member of witness.
                bits = witness
                while bits:
                    bit = bits & -bits
                    bits ^= bit
                    child = candidate ^ bit
                    if child not in scheduled:
                        scheduled.add(child)
                        pending.append(child)
        except Exhausted:
            reason = "budget"
        return {"sets": sorted((self.decode(s) for s in solutions), key=lambda s: (len(s), s)),
                "complete": reason is None, "stop_reason": reason, "evaluations": len(cache),
                "limit": limit, "budget": budget}


def support_delta(before, after):
    complete = before["complete"] and after["complete"]
    result = {"complete": complete, "lost": None, "kept": None, "gained": None}
    if complete:
        old = set(map(tuple, before["sets"]))
        new = set(map(tuple, after["sets"]))
        for key, values in (("lost", old - new), ("kept", old & new), ("gained", new - old)):
            result[key] = [list(s) for s in sorted(values, key=lambda s: (len(s), s))]
    else:
        result.update(before=before, after=after)
    return result
