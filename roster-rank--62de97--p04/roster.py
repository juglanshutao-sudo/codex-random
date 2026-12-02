"""One-sided assignment with capacity and replayable shortest augmenting paths."""
from collections import Counter, deque
from itertools import permutations
import argparse
import json
import random
import sys


def check_graph(graph):
    if not isinstance(graph, dict):
        raise ValueError("expected a JSON object")
    cap, pref = graph.get("capacity"), graph.get("preferences")
    if not isinstance(cap, dict) or not isinstance(pref, dict):
        raise ValueError("capacity and preferences must be objects")
    if any(type(n) != int or n < 0 for n in cap.values()):
        raise ValueError("capacities must be nonnegative integers")
    for person, choices in pref.items():
        if (not isinstance(choices, list) or any(not isinstance(s, str) or s not in cap for s in choices)
                or len(set(choices)) != len(choices)):
            raise ValueError(f"{person}: choices must be distinct known slots")
    return cap, pref


def check_order(order, pref):
    if (not isinstance(order, (list,tuple)) or any(not isinstance(p,str) for p in order)
            or len(order) != len(pref) or set(order) != set(pref)):
        raise ValueError("priority must list every volunteer exactly once")


def validate(cap, pref, assignment):
    counts = Counter(assignment.values())
    if any(p not in pref or s not in pref[p] for p,s in assignment.items()):
        raise ValueError("assignment used an unacceptable edge")
    if any(n > cap[s] for s,n in counts.items()):
        raise ValueError("slot capacity exceeded")


def run(graph, order, augment):
    cap, pref = check_graph(graph)
    check_order(order, pref)
    seats = {slot: [] for slot in cap}
    assignment, log = {}, []
    index = {p:i for i,p in enumerate(order)}
    for entrant in order:
        queue = deque([entrant])
        parent = {entrant: None}
        visited_slots = set()
        moves = []
        while queue and not moves:
            person = queue.popleft()
            for slot in pref[person]:
                if slot in visited_slots:
                    continue
                visited_slots.add(slot)
                if len(seats[slot]) < cap[slot]:
                    while True:
                        moves.append([person, assignment.get(person), slot])
                        if parent[person] is None:
                            break
                        person, slot = parent[person]
                    break
                if augment:
                    for incumbent in sorted(seats[slot],key=index.__getitem__):
                        if incumbent not in parent:
                            parent[incumbent] = (person,slot)
                            queue.append(incumbent)
        for person, old, new in moves:
            if old is not None:
                seats[old].remove(person)
            seats[new].append(person)
            assignment[person] = new
        log.append({"entrant":entrant,"moves":moves})
    validate(cap, pref, assignment)
    return assignment, log


def replay(graph, order, log):
    """Independent certificate reader. Apply moves from vacancy back to entrant."""
    cap, pref = check_graph(graph)
    check_order(order,pref)
    result, introduced = {}, set()
    if [event["entrant"] for event in log] != list(order):
        raise ValueError("unexpected arrival order")
    for event in log:
        entrant, moves = event["entrant"], event["moves"]
        introduced.add(entrant)
        if moves and (moves[-1][0] != entrant or moves[-1][1] is not None):
            raise ValueError("chain did not end at new entrant")
        previous_old = None
        touched = set()
        for i,(person,old,new) in enumerate(moves):
            if person not in introduced or person in touched or result.get(person) != old:
                raise ValueError("invalid origin")
            if i and new != previous_old:
                raise ValueError("disconnected chain")
            if old == new or (old is None and person != entrant):
                raise ValueError("invalid displacement")
            result[person] = new
            validate(cap,pref,result)
            touched.add(person)
            previous_old = old
    return result


def stats(graph, assignment):
    pref = graph["preferences"]
    ranks = [pref[p].index(s)+1 for p,s in assignment.items()]
    k = min(map(len,pref.values()),default=0)
    scarce = [p for p in pref if len(pref[p]) == k]
    return dict(matched=len(ranks), first=ranks.count(1), rank_sum=sum(ranks),
                scarce_success=sum(p in assignment for p in scarce),scarce_n=len(scarce))


def oracle(graph):
    """Small-instance exhaustive allocations; no path-search logic."""
    cap,pref = check_graph(graph)
    people = list(pref)
    counts = Counter()
    best = (0,0)
    def visit(i,n,first):
        nonlocal best
        if i == len(people):
            best = max(best,(n,first))
            return
        visit(i+1,n,first)
        for rank,s in enumerate(pref[people[i]]):
            if counts[s] < cap[s]:
                counts[s] += 1
                visit(i+1,n+1,first+(rank==0))
                counts[s] -= 1
    visit(0,0,0)
    return best


def no_duplicates(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key: "+k)
        result[k] = v
    return result


def read_json(path):
    with open(path,encoding="utf8") as f:
        return json.load(f,object_pairs_hook=no_duplicates)


def compare(graph,order):
    result = {"priority":order}
    for name,aug in [("serial",False),("augment",True)]:
        match,log = run(graph,order,aug)
        if replay(graph,order,log) != match:
            raise AssertionError("trace mismatch")
        result[name] = dict(assignment=match,trace=log,metrics=stats(graph,match))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("graph")
    group=p.add_mutually_exclusive_group()
    group.add_argument("--order",help="JSON array with the full priority order")
    group.add_argument("--seed",type=int,default=0)
    args=p.parse_args()
    try:
        graph=read_json(args.graph)
        _,pref=check_graph(graph)
        order=sorted(pref)
        if args.order:
            order=read_json(args.order)
        else:
            random.Random(args.seed).shuffle(order)
        print(json.dumps(compare(graph,order),ensure_ascii=False,indent=2))
    except (OSError,ValueError) as exc:
        p.exit(2,f"roster: {exc}\n")


if __name__=="__main__":
    main()
