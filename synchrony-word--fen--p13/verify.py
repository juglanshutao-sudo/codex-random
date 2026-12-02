"""Independent proof checks using named-state replay and inverse-image search."""
from collections import deque


def inverse_distance(machine, limit):
    # A word sends all states to t exactly when its reversed preimages reach Q.
    if len(machine.states) > limit:
        return None
    full = frozenset(machine.states)
    queue = deque((frozenset([q]), 0) for q in machine.states)
    seen = {subset for subset, _ in queue}
    while queue:
        current, distance = queue.popleft()
        if current == full:
            return distance
        for letter in machine.alphabet:
            before = frozenset(q for q in machine.states if machine.transitions[q][letter] in current)
            if not before or before in seen:
                continue
            if len(seen) == limit:
                return None
            if before == full:
                return distance + 1
            seen.add(before)
            queue.append((before, distance + 1))
    raise ValueError("inverse search exhausted without a synchronizing word")


def verify_fallback(machine, witness, limit):
    if not isinstance(witness, dict):
        raise ValueError("missing reset witness")
    word = witness.get("word")
    pair = witness.get("lower_bound_pair")
    if not isinstance(word, list) or any(not isinstance(a, str) or a not in machine.alphabet for a in word):
        raise ValueError("word must be an array of known symbols")
    if (not isinstance(pair, list) or len(pair) != 2
            or any(not isinstance(q, str) or q not in machine.transitions for q in pair)
            or pair[0] == pair[1]):
        raise ValueError("invalid lower-bound pair")
    positions = list(machine.states)
    for letter in word:
        positions = [machine.transitions[q][letter] for q in positions]
    if len(set(positions)) != 1 or positions[0] != witness.get("target"):
        raise ValueError("reset witness disagrees with replay")
    bound = witness.get("pair_lower_bound")
    if type(bound) is not int or not 1 <= bound <= len(word):
        raise ValueError("invalid pair lower bound")
    # A shortest merging path for this particular pair certifies a global lower bound.
    seed = tuple(sorted(pair))
    seen = {seed}
    queue = deque([(seed, 0)])
    while queue:
        (p, q), depth = queue.popleft()
        for letter in machine.alphabet:
            left, right = machine.transitions[p][letter], machine.transitions[q][letter]
            if left == right:
                if depth + 1 != bound:
                    raise ValueError("pair lower bound disagrees with forward pair search")
                return {"verified": True, "claim": "reset", "target": positions[0],
                        "min_length": bound, "max_length": len(word)}
            image = tuple(sorted((left, right)))
            if image not in seen:
                if len(seen) >= limit:
                    return {"verified": False, "claim": "reset", "word_resets": True,
                            "reason": "pair verification budget reached", "max_subsets": limit}
                seen.add(image)
                queue.append((image, depth + 1))
    raise ValueError("lower-bound pair cannot merge")


def verify(machine, report, limit=100000):
    if limit < 1:
        raise ValueError("verification budget must be positive")
    if not isinstance(report, dict):
        raise ValueError("expected a JSON result object")
    status = report.get("status")
    if status == "limited" and "reset_witness" in report:
        if report.get("synchronizing") is not True or report.get("stage") != "subsets":
            raise ValueError("reset witness conflicts with reported search status")
        return verify_fallback(machine, report["reset_witness"], limit)
    if status == "impossible":
        def pair(raw):
            if (not isinstance(raw, list) or len(raw) != 2
                    or any(not isinstance(x, str) or x not in machine.transitions for x in raw)
                    or raw[0] == raw[1]):
                raise ValueError("certificate must contain two distinct known states per pair")
            return frozenset(raw)
        seed = pair(report.get("pair"))
        if not isinstance(report.get("orbit"), list):
            raise ValueError("missing pair orbit")
        orbit = {pair(raw) for raw in report["orbit"]}
        if seed not in orbit:
            raise ValueError("witness missing from orbit")
        for members in orbit:
            for letter in machine.alphabet:
                image = frozenset(machine.transitions[q][letter] for q in members)
                if image not in orbit:
                    raise ValueError(f"orbit is not closed under {letter!r} at {sorted(members)!r}")
        return {"verified": True, "claim": "impossible", "pairs_checked": len(orbit)}
    if status != "shortest":
        raise ValueError("verification requires a shortest word or an impossibility certificate")
    word = report.get("word")
    if not isinstance(word, list) or any(not isinstance(a, str) or a not in machine.alphabet for a in word):
        raise ValueError("word must be an array of known symbols")
    if type(report.get("length")) is not int or report["length"] != len(word):
        raise ValueError("declared length disagrees with word")
    positions = list(machine.states)
    trace = [list(machine.states)]
    for letter in word:
        positions = [machine.transitions[q][letter] for q in positions]
        occupied = set(positions)
        trace.append([q for q in machine.states if q in occupied])
    if len(set(positions)) != 1 or report.get("trace") != trace:
        raise ValueError("replay disagrees with trace or reset claim")
    distance = inverse_distance(machine, limit)
    if distance is None:
        return {"verified": False, "claim": "shortest", "word_resets": True,
                "reason": "inverse subset budget reached", "max_subsets": limit}
    if distance != len(word):
        raise ValueError(f"word resets but independently computed shortest length is {distance}")
    return {"verified": True, "claim": "shortest", "length": distance, "target": positions[0]}
