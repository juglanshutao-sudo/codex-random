"""Find which canonical rim counter can contain a chosen original counter."""
from collections import Counter
from copy import deepcopy
from board import MAX_STEPS, RuleError, integer


def arrivals(board):
    """How many full counters enter each weight after all lower pairs carry."""
    stack = Counter(sum(cell) for cell in board.live.values())
    result = []
    pending = 0
    for exponent in range(2 * board.side - 1):
        count = stack[exponent] + pending
        result.append(count)
        pending = count // 2
    return result


def route_witness(board, marked, target):
    """Realize the chosen marked path using adjacent slides and carries."""
    output = deepcopy(board)
    for ident, (i, j) in sorted(board.live.items()):
        while i < board.side - 1 and j:
            i, j = i + 1, j - 1
            output.apply({"slide": ident, "to": [i,j]})
    for k in range(2*output.side - 2):
        cell = output.rim(k)
        group = sorted(t for t,p in output.live.items() if p == cell)
        if marked in group:
            group.remove(marked)
            if (1 << k) < target:
                partner = group.pop()
                output.apply({"carry": [marked,partner], "to":list(output.rim(k+1))})
                marked = f"m{len(output.parents)}"
            # At target the marked singleton stays. Pair all remaining tokens.
        while len(group) >= 2:
            output.apply({"carry":[group.pop(),group.pop()], "to":list(output.rim(k+1))})
    return output, marked


def search(board, origin, weight, budget=64):
    if origin not in board.origins:
        raise RuleError(f"unknown original counter {origin}")
    if type(weight) is not int or weight <= 0 or weight & (weight - 1):
        raise RuleError("target weight must be a positive power of two")
    integer(budget, "search budget", 1, 1_000_000)
    marked = next(t for t in board.live if origin in board.children(t))
    profile = arrivals(board)
    start = sum(board.live[marked])
    seen = []
    settled = []
    report = {
        "format": "margin-counters/reach-v1", "origin": origin, "target_weight": weight,
        "factors": [board.a,board.b], "side": board.side, "prefix_steps": len(board.steps),
        "starting_counter": marked, "starting_weight": 1 << start,
        "budget": budget, "visited": seen, "destinations_seen": settled,
        "all_destinations_known": False, "witness": None,
    }
    if profile[-1] > 1:
        report.update(status="unreachable", reason="no_canonical_finish_on_this_board",
                      top_count=profile[-1], top_weight=1 << (len(profile)-1),
                      all_destinations_known=True)
        return report
    for k in range(start,len(profile)):
        if len(seen) >= budget:
            report.update(status="budget_exhausted", reason="more_marked_levels_to_examine",
                          next_weight=1 << k)
            return report
        count = profile[k]
        keep = count % 2 == 1
        lift = count >= 2 and k+1 < len(profile)
        seen.append({"weight":1 << k, "arrivals":count, "can_remain":keep, "can_carry":lift})
        if keep:
            settled.append(1 << k)
        if (1 << k) == weight and keep:
            # These are the exact counts for the concrete witness constructed below.
            slides = sum(min(j, board.side-1-i) for i,j in board.live.values())
            merges = len(board.live) - board.value().bit_count()
            if len(board.steps) + slides + merges > MAX_STEPS:
                report.update(status="witness_limit", reason="full_witness_exceeds_transcript_limit",
                              constructed_path_steps=len(board.steps)+slides+merges, trace_limit=MAX_STEPS,
                              all_destinations_known=not lift)
                return report
            final, ident = route_witness(board,marked,weight)
            report.update(status="reachable", reason="replayable_canonical_witness",
                          all_destinations_known=not lift, final_counter=ident,
                          final_cell=list(final.live[ident]), final_origins=final.children(ident),
                          witness=final.record())
            return report
        if not lift:
            report.update(status="unreachable", reason="all_marked_destinations_enumerated",
                          all_destinations_known=True)
            return report
    raise AssertionError("unreachable branch: finite board has a last diagonal")
