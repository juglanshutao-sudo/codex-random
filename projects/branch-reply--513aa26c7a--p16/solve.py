"""Greatest fixed point by synchronous elimination, plus a reachable proof DAG."""
from collections import deque


def challenges(left, right, pair):
    x, y = pair
    for attack in left.out[x]:
        replies = [(e.row, (attack.target, e.target))
                   for e in right.matches[y].get(attack.label, ())]
        yield "left", attack.row, replies
    for attack in right.out[y]:
        replies = [(e.row, (e.target, attack.target))
                   for e in left.matches[x].get(attack.label, ())]
        yield "right", attack.row, replies


def compare(left, right):
    live = {(x, y) for x in range(len(left.states)) for y in range(len(right.states))}
    defeated = {}
    rank = 0
    while live:
        rank += 1
        removed = {}
        for pair in live:
            for side, row, replies in challenges(left, right, pair):
                if all(child not in live for _, child in replies):
                    removed[pair] = rank, side, row, replies
                    break
        if not removed:
            break
        # Simultaneous removal means every failed reply has an earlier rank.
        live.difference_update(removed)
        defeated.update(removed)
    root = left.initial, right.initial
    cert = {"format": "branch-reply/1", "inputs": [left.sha256, right.sha256]}
    if root in live:
        cert.update(equivalent=True, relation=[list(p) for p in sorted(live)])
        return cert
    ids = {root: 0}
    queue = deque([root])
    nodes = []
    while queue:
        pair = queue.popleft()
        depth, side, row, replies = defeated[pair]
        options = []
        for response, child in replies:
            if child not in ids:
                ids[child] = len(ids)
                queue.append(child)
            options.append({"edge": response, "node": ids[child]})
        nodes.append({"pair": list(pair), "round": depth, "side": side,
                      "edge": row, "responses": options})
    cert.update(equivalent=False, nodes=nodes)
    return cert
