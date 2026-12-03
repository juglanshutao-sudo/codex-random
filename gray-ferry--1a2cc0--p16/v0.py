"""Check the Gray equality used by the full detector and sample latency."""
import json


def gray(x):
    return x ^ (x >> 1)


def check():
    trials = []
    for depth in [2,4,8,16,32]:
        top_two = depth | (depth >> 1)
        checks = 0
        for w in range(2*depth):
            for r in range(2*depth):
                assert (gray(w) == (gray(r)^top_two)) == ((w-r) % (2*depth) == depth)
                checks += 1
        trials.append([depth, checks])
    # Start with empty asserted. First write coincides with first read edge.
    w = first = second = 0
    empty = True
    edges = []
    for t in range(1, 6):
        accepted = not empty
        next_w = 1 if t == 1 else w
        if accepted:
            edges.append([t, w, first, second, empty, accepted])
            break
        w, first, second, empty = next_w, w, first, second == 0
        edges.append([t, w, first, second, empty, accepted])
    assert [e[0] for e in edges if e[-1]] == [5]
    return dict(depth_and_pairs=trials, columns=["t","w","stage1","stage2","empty","accepted"],
                read_edges=edges)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
