"""Small independent experiment: prune every unsafe path by length."""
import itertools
import json


def probe(n, k):
    states = list(itertools.product(range(k), repeat=n))
    edges = {}
    for s in states:
        next_states = []
        if s[0] == s[-1]:
            next_states.append(((s[0] + 1) % k,) + s[1:])
        for i in range(1, n):
            if s[i] != s[i - 1]:
                next_states.append(s[:i] + (s[i - 1],) + s[i + 1:])
        edges[s] = next_states
    unsafe = {s for s in states if len(edges[s]) != 1}
    remain = unsafe
    counts = [len(remain)]
    while remain:
        surviving = {s for s in remain if any(t in remain for t in edges[s])}
        counts.append(len(surviving))
        if remain == surviving:
            break
        remain = surviving
    return dict(n=n, k=k, states=len(states), edges=sum(map(len, edges.values())),
                legal=len(states)-len(unsafe), unsafe_path_starts_by_min_length=counts,
                closure_violations=sum(t in unsafe for s in states if s not in unsafe for t in edges[s]),
                worst=None if remain else max(0, len(counts)-1))


if __name__ == '__main__':
    print(json.dumps([probe(4, k) for k in (2, 3, 4)], indent=2))
