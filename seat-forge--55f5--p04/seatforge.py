"""Compare truthful school assignments and unilateral adjacent reports."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import deque
from dataclasses import dataclass
import heapq
import json
from pathlib import Path


@dataclass(frozen=True)
class Market:
    students: tuple
    schools: tuple
    prefs: tuple
    seats: tuple
    priority_rank: tuple


def unique_fields(pairs):
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise ValueError(f"duplicate JSON field {name!r}")
        fields[name] = value
    return fields


def strict_list(items, allowed, where):
    if not isinstance(items, list) or any(not isinstance(x, str) or x not in allowed for x in items):
        raise ValueError(f"{where} must list known IDs")
    if len(set(items)) != len(items):
        raise ValueError(f"{where} contains repeated IDs")


def parse_market(data):
    if not isinstance(data, dict) or set(data) != {"students", "capacities", "priorities"}:
        raise ValueError("market must contain students, capacities and priorities")
    choices, caps, priorities = (data[k] for k in ("students", "capacities", "priorities"))
    for field in (choices, caps, priorities):
        if not isinstance(field, dict) or any(not isinstance(k, str) or not k.strip() for k in field):
            raise ValueError("market fields must map nonempty string IDs to values")
    if set(priorities) != set(caps):
        raise ValueError("priorities and capacities must name the same schools")
    if any(type(q) is not int or q < 0 for q in caps.values()):
        raise ValueError("capacities must be nonnegative integers")
    students, schools = tuple(sorted(choices)), tuple(sorted(caps))
    school_ids = {s: j for j, s in enumerate(schools)}
    prefs, ranks = [], []
    for i in students:
        strict_list(choices[i], school_ids, f"choices for {i}")
        prefs.append(tuple(school_ids[s] for s in choices[i]))
    for s in schools:
        strict_list(priorities[s], choices, f"priorities at {s}")
        if len(priorities[s]) != len(students):
            raise ValueError(f"priority at {s} must rank every student")
        inverse = {name: index for index, name in enumerate(priorities[s])}
        ranks.append(tuple(inverse[i] for i in students))
    return Market(students, schools, tuple(prefs), tuple(caps[s] for s in schools), tuple(ranks))


def boston(market, reports):
    result = [None] * len(reports)
    left = list(market.seats)
    active = list(range(len(reports)))
    position = 0
    while active:
        pools = [[] for _ in left]
        for i in active:
            if position < len(reports[i]):
                pools[reports[i][position]].append(i)
        active = []
        for school, pool in enumerate(pools):
            pool.sort(key=market.priority_rank[school].__getitem__)
            accepted = min(left[school], len(pool))
            for i in pool[:accepted]:
                result[i] = school
            active.extend(pool[accepted:])
            left[school] -= accepted
        position += 1
    return tuple(result)


def deferred(market, reports):
    active = deque(range(len(reports)))
    cursors = [0] * len(reports)
    # Each heap's root is the worst-priority provisional holder.
    holders = [[] for _ in market.schools]
    while active:
        i = active.popleft()
        while cursors[i] < len(reports[i]):
            school = reports[i][cursors[i]]
            cursors[i] += 1
            heap = holders[school]
            candidate = (-market.priority_rank[school][i], i)
            if len(heap) < market.seats[school]:
                heapq.heappush(heap, candidate)
                break
            if heap and candidate > heap[0]:
                _, displaced = heapq.heapreplace(heap, candidate)
                active.append(displaced)
                break
    result = [None] * len(reports)
    for school, heap in enumerate(holders):
        for _, i in heap:
            result[i] = school
    return tuple(result)


MECHANISMS = {"boston": boston, "deferred": deferred}


def true_rank(choices, school):
    return len(choices) + 1 if school is None else choices.index(school) + 1


def blocks(market, assignment):
    holders = [[] for _ in market.schools]
    for i, school in enumerate(assignment):
        if school is not None:
            holders[school].append(i)
    result = []
    for i, choices in enumerate(market.prefs):
        for s in choices:
            if s == assignment[i]:
                break
            ranks = market.priority_rank[s]
            if len(holders[s]) < market.seats[s] or any(ranks[i] < ranks[j] for j in holders[s]):
                result.append((i, s))
    return result


def adjacent(market, rule, truthful):
    gains = []
    reports = list(market.prefs)
    tested, eligible, winners = 0, 0, 0
    for i, choices in enumerate(market.prefs):
        eligible += len(choices) >= 2
        before = true_rank(choices, truthful[i])
        has_gain = False
        for pos in range(len(choices) - 1):
            changed = list(choices)
            changed[pos], changed[pos + 1] = changed[pos + 1], changed[pos]
            reports[i] = changed
            result = rule(market, reports)[i]
            after = true_rank(choices, result)
            tested += 1
            if after < before:
                has_gain = True
                gains.append({"student": market.students[i], "swap_positions": [pos+1, pos+2],
                              "received": market.schools[result], "true_rank_before": before,
                              "true_rank_after": after})
        reports[i] = choices
        winners += has_gain
    return {"tested_reports": tested, "profitable_reports": len(gains), "eligible_students": eligible,
            "profitable_students": winners, "gains": gains}


def describe(market, rule):
    assignment = rule(market, market.prefs)
    hist = [0] * len(market.schools)
    outside_sum = 0
    for i, school in enumerate(assignment):
        rank = true_rank(market.prefs[i], school)
        outside_sum += rank
        if school is not None:
            hist[rank-1] += 1
    matched = sum(hist)
    size = len(market.students)
    return {"assignment": {student: None if s is None else market.schools[s]
                           for student, s in zip(market.students, assignment)},
            "blocking_pairs": [[market.students[i], market.schools[s]] for i, s in blocks(market, assignment)],
            "students": size, "listed_edges": sum(map(len, market.prefs)), "assigned_rank_counts": hist,
            "first_choices": hist[0] if hist else 0, "unmatched": size-matched,
            "mean_matched_rank": sum(j*n for j,n in enumerate(hist,1))/matched if matched else None,
            "mean_outside_inclusive_rank": outside_sum/size if size else None,
            "adjacent": adjacent(market, rule, assignment)}


def replay(market, student, reported):
    if student not in market.students:
        raise ValueError(f"unknown student {student!r}")
    i = market.students.index(student)
    true_order = market.prefs[i]
    acceptable = {market.schools[s]: s for s in true_order}
    strict_list(reported, acceptable, "replayed report")
    new_preferences = list(market.prefs)
    new_preferences[i] = tuple(acceptable[s] for s in reported)
    out = {"student": student, "true_order": [market.schools[s] for s in true_order],
           "report": reported}
    for name, rule in MECHANISMS.items():
        original = rule(market, market.prefs)
        before, after = original[i], rule(market, new_preferences)[i]
        rank_before, rank_after = true_rank(true_order, before), true_rank(true_order, after)
        has_local_gain = False
        for j in range(len(true_order) - 1):
            swapped = list(true_order)
            swapped[j], swapped[j + 1] = swapped[j + 1], swapped[j]
            local = list(market.prefs)
            local[i] = swapped
            if true_rank(true_order, rule(market, local)[i]) < rank_before:
                has_local_gain = True
                break
        out[name] = {
            "truthful_assignment": None if before is None else market.schools[before],
            "replayed_assignment": None if after is None else market.schools[after],
            "true_rank_before": rank_before, "true_rank_after": rank_after,
            "has_profitable_adjacent_report": has_local_gain,
            "gain_missed_by_adjacent_audit": rank_after < rank_before and not has_local_gain,
        }
    return out


def first_choice_ranks(market):
    pools = [[] for _ in market.schools]
    for i, prefs in enumerate(market.prefs):
        if prefs:
            s = prefs[0]
            pools[s].append(market.priority_rank[s][i])
    return [sorted(pool) for pool in pools]


def competition(market, pools, i):
    # Strictly better ranks exclude the focal student even at their truthful first choice.
    return [bisect_left(pool, market.priority_rank[s][i]) for s, pool in enumerate(pools)]


def frontier(market):
    truthful = boston(market, market.prefs)
    local = adjacent(market, boston, truthful)
    local_winners = {gain["student"] for gain in local["gains"]}
    pools = first_choice_ranks(market)
    profiles = {}
    full_count = 0
    for i, student in enumerate(market.students):
        counts = competition(market, pools, i)
        attainable = {s for s,count in enumerate(counts) if count < market.seats[s]}
        choices = market.prefs[i]
        best = next((s for s in choices if s in attainable), None)
        rank_best = true_rank(choices, best)
        rank_before = true_rank(choices, truthful[i])
        profitable = rank_best < rank_before
        full_count += profitable
        # Moving the best acceptable school to first certifies access in one round.
        witness = [] if best is None else [best, *(s for s in choices if s != best)]
        profiles[student] = {
            "truthful_assignment": None if truthful[i] is None else market.schools[truthful[i]],
            "true_order": [market.schools[s] for s in choices], "true_rank_before": rank_before,
            "first_choice_competition": dict(zip(market.schools, counts)),
            "attainable_schools": [name for s,name in enumerate(market.schools) if s in attainable],
            "outside_attainable": True, "best_acceptable": None if best is None else market.schools[best],
            "best_true_rank": rank_best, "profitable": profitable,
            "gain_missed_by_adjacent_audit": profitable and student not in local_winners,
            "witness_report": [market.schools[s] for s in witness],
        }
    return {"mechanism": "boston", "capacities": dict(zip(market.schools, market.seats)),
            "eligible_students": local["eligible_students"],
            "adjacent_profitable_students": len(local_winners), "full_profitable_students": full_count,
            "students": profiles}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("market", type=Path, help="UTF-8 JSON with students, capacities and priorities")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--replay", nargs=2, metavar=("STUDENT", "JSON_LIST"),
                       help="replay a strict partial report over one student's acceptable schools")
    modes.add_argument("--frontier", action="store_true",
                       help="all Boston schools reachable by one student changing their report")
    args = parser.parse_args(argv)
    try:
        market = parse_market(json.loads(args.market.read_text(encoding="utf-8"), object_pairs_hook=unique_fields))
        if args.replay:
            student, raw_report = args.replay
            output = replay(market, student, json.loads(raw_report))
        elif args.frontier:
            output = frontier(market)
        else:
            output = {key: describe(market, rule) for key, rule in MECHANISMS.items()}
        print(json.dumps(output, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.exit(2, f"seatforge: {error}\n")


if __name__ == "__main__":
    main()
