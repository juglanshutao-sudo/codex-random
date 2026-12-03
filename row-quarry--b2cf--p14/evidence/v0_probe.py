"""Feasibility spike: no product imports. Run with Python 3."""
import itertools
import json


def trial(n, lock, step, limit, budget):
    rows = []
    visited = 0
    stop = None

    def walk(row, used):
        nonlocal visited, stop
        if visited == budget:
            stop = "node_budget"
            return
        visited += 1
        if len(row) == n:
            rows.append(row)
            if len(rows) == limit:
                stop = "quota"
            return
        pos = len(row)
        choices = [lock[pos]] if pos in lock else range(n)
        for p in choices:
            distance = (p - row[-1]) % n if row else None
            if p in row or distance in used:
                continue
            if pos - 1 in step and distance != step[pos - 1]:
                continue
            walk(row + (p,), used | ({distance} if row else set()))
            if stop:
                return
    walk((), set())
    return rows, visited, stop or "exhausted"


if __name__ == "__main__":
    results = []
    for sixth in range(12):
        rows, nodes, stop = trial(12, {0: 3, 5: sixth}, {3: 9}, 3, 150000)
        assert all(r[0] == 3 and r[5] == sixth and (r[4]-r[3])%12 == 9
                   and len(set(r)) == 12 and len({(b-a)%12 for a,b in zip(r,r[1:])}) == 11 for r in rows)
        results.append(dict(sixth=sixth, found=len(rows), nodes=nodes, stop=stop, first=rows[:1]))
    rows, nodes, stop = trial(6, {0: 2}, {}, 100000, 100000)
    oracle = {p for p in itertools.permutations(range(6)) if p[0] == 2
              and sorted((b-a)%6 for a,b in zip(p,p[1:])) == list(range(1,6))}
    assert set(rows) == oracle and stop == "exhausted"
    print(json.dumps(dict(cases=results, reached_three=sum(c["found"]==3 for c in results),
                          small_oracle=len(oracle), n6_nodes=nodes), indent=2))
