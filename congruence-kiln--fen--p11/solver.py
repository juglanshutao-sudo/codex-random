"""Congruence closure, with a separate forest recording why each union was valid."""
from collections import deque

class Closure:
    def __init__(self, problem):
        self.problem = problem
        count = len(problem.nodes)
        self.parent = list(range(count))
        self.size = [1] * count
        self.forest = [[] for _ in range(count)]
        self.steps = []
        self.known = {}

    def find(self, node):
        while node != self.parent[node]:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def record(self, a, b, instruction):
        if (a, b) not in self.known:
            self.known[a, b] = len(self.steps)
            self.steps.append(instruction)
        return self.known[a, b]

    def union(self, a, b, reason):
        u, v = self.find(a), self.find(b)
        if u == v:
            return
        step = self.record(a, b, reason)
        self.forest[a].append((b, step, False))
        self.forest[b].append((a, step, True))
        if self.size[u] < self.size[v]:
            u, v = v, u
        self.parent[v] = u
        self.size[u] += self.size[v]

    def explain(self, a, b):
        if (a, b) in self.known:
            return self.known[a, b]
        if (b, a) in self.known:
            return self.record(a, b, ["sym", self.known[b, a]])
        if a == b:
            return self.record(a, b, ["refl", a])
        prev = {a: None}
        queue = deque([a])
        while b not in prev:
            node = queue.popleft()
            for child, step, reverse in self.forest[node]:
                if child not in prev:
                    prev[child] = (node, step, reverse)
                    queue.append(child)
        path = []
        end = b
        while end != a:
            start, step, reverse = prev[end]
            path.append((start, end, step, reverse))
            end = start
        prefix = None
        for start, end, step, reverse in reversed(path):
            if reverse:
                step = self.record(start, end, ["sym", step])
            if prefix is None:
                prefix = step
            else:
                prefix = self.record(a, end, ["trans", prefix, step])
        return prefix

    def membership_proofs(self, classes):
        # Root each proof tree at its public representative. A child's proof
        # extends its parent's shared proof by exactly one edge.
        members = [None] * len(classes)
        for root, representative in enumerate(classes):
            if root != representative:
                continue
            members[root] = self.record(root, root, ["refl", root])
            pending = [root]
            while pending:
                parent = pending.pop()
                for child, edge, reversed_edge in self.forest[parent]:
                    if members[child] is not None:
                        continue
                    if not reversed_edge:
                        edge = self.record(child, parent, ["sym", edge])
                    members[child] = edge if parent == root else self.record(
                        child, root, ["trans", edge, members[parent]])
                    pending.append(child)
        return members

    def close(self):
        for index, (a, b) in enumerate(self.problem.givens):
            self.union(a, b, ["given", index])
        changed = True
        while changed:
            changed = False
            signatures = {}
            for node, (symbol, args) in enumerate(self.problem.nodes):
                sig = (symbol, tuple(self.find(i) for i in args))
                peer = signatures.setdefault(sig, node)
                if self.find(peer) != self.find(node):
                    other_args = self.problem.nodes[peer][1]
                    reasons = [self.explain(x, y) for x, y in zip(other_args, args)]
                    self.union(peer, node, ["cong", peer, node, reasons])
                    changed = True

def solve(problem):
    cc = Closure(problem)
    cc.close()
    canonical = {}
    classes = [canonical.setdefault(cc.find(i), i) for i in range(len(problem.nodes))]
    roots = [cc.explain(a, b) if classes[a] == classes[b] else None for a, b in problem.queries]
    members = cc.membership_proofs(classes)
    return {"format": "kiln/1", "steps": cc.steps, "classes": classes,
            "members": members, "roots": roots, "verdicts": [r is not None for r in roots]}
