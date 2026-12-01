"""Certificate checker. Does not invoke the forced-edge solver or its proposal queue."""
from matching import require


def replay(choices, ranks, trace):
    """Verify a DA transcript in any legal order and reconstruct its end state."""
    require(isinstance(trace, list), "proposal history must be an array")
    next_choice = {p: 0 for p in choices}
    held, attached = {}, set()
    for i, step in enumerate(trace):
        require(isinstance(step, list) and len(step) == 3, f"invalid proposal {i}")
        p, q, dismissed = step
        require(p in choices and p not in attached and next_choice[p] < len(choices[p]),
                f"proposal {i} from unavailable proposer")
        require(q == choices[p][next_choice[p]], f"proposal {i} skips or invents a choice")
        next_choice[p] += 1
        incumbent = held.get(q)
        if incumbent is None:
            expected = None
        else:
            expected = max((incumbent, p), key=ranks[q].__getitem__)
        require(dismissed == expected, f"proposal {i} reports the wrong rejection")
        if expected != p:
            if incumbent is not None:
                attached.remove(incumbent)
            held[q] = p
            attached.add(p)
    for p in choices:
        require(p in attached or next_choice[p] == len(choices[p]), f"incomplete transcript for {p!r}")
    return {p: q for q, p in held.items()}


def fields(record, expected):
    require(isinstance(record, dict) and set(record) == set(expected.split()),
            f"certificate fields must match {expected}")


def verify_decision(profile, item):
    a, b = item["pair"]
    require(isinstance(item["pair"], list) and a in profile.left and b in profile.right, "unknown forced pair")
    if item["status"] == "supported":
        fields(item, "pair status matching")
        require(not profile.blockers(item["matching"]), "witness has a blocking pair")
        require(item["matching"][a] == b, "witness omits the requested pair")
        return a, b
    require(item["status"] == "rejected", "invalid decision status")
    fields(item, "pair status must_beat_right must_beat_left partial_matching unmatched_left unmatched_right proposals")
    # Calculate eligibility independently using the original ranks at each endpoint.
    better_left = [p for p in profile.right[b] if profile.rrank[b][p] < profile.rrank[b][a]]
    better_right = [q for q in profile.left[a] if profile.lrank[a][q] < profile.lrank[a][b]]
    require(item["must_beat_right"] == better_left and item["must_beat_left"] == better_right,
            "certificate cutoffs disagree with original preferences")
    choices = {p: [] for p in profile.left if p != a}
    for p in choices:
        for q in profile.left[p]:
            if q == b:
                continue
            would_block_at_b = profile.rrank[b][p] < profile.rrank[b][a] and profile.lrank[p][b] < profile.lrank[p][q]
            would_block_at_a = profile.lrank[a][q] < profile.lrank[a][b] and profile.rrank[q][a] < profile.rrank[q][p]
            if not (would_block_at_a or would_block_at_b):
                choices[p].append(q)
    partial = replay(choices, profile.rrank, item["proposals"])
    require(item["partial_matching"] == partial, "residual matching disagrees with history")
    unmatched = sorted(set(choices) - partial.keys())
    require(unmatched and item["unmatched_left"] == unmatched, "no certified exhausted proposer")
    require(item["unmatched_right"] == sorted(set(profile.right) - {b} - set(partial.values())),
            "wrong unmatched receivers")
    return a, b


def verify(profile, report):
    require(report["format"] == "partner-witness/1", "unknown report format")
    require(report["profile_sha256"] == profile.digest, "profile fingerprint mismatch")
    if report["kind"] == "pair":
        fields(report, "format profile_sha256 kind decision")
        verify_decision(profile, report["decision"])
        return 1
    require(report["kind"] == "atlas", "unknown certificate kind")
    fields(report, "format profile_sha256 kind extremes decisions partners")
    fields(report["extremes"], "left right")
    for side, rows, ranks in (("left", profile.left, profile.rrank), ("right", profile.right, profile.lrank)):
        extreme = report["extremes"][side]
        fields(extreme, "matching proposals")
        held = replay(rows, ranks, extreme["proposals"])
        if side == "right":
            held = {left: right for right, left in held.items()}
        require(held == extreme["matching"] and not profile.blockers(held), "incorrect extremal matching")
    covered = set()
    supported = {a: set() for a in profile.left}
    for item in report["decisions"]:
        a, b = verify_decision(profile, item)
        require((a, b) not in covered, "duplicate edge in atlas")
        covered.add((a, b))
        if item["status"] == "supported":
            supported[a].add(b)
    require(len(covered) == len(profile.left) ** 2, "incomplete atlas")
    expected = {a: [b for b in row if b in supported[a]] for a, row in profile.left.items()}
    require(report["partners"] == expected, "partner graph disagrees with decisions")
    return len(covered)
