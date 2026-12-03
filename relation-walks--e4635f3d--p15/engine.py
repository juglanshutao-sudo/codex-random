"""Thompson NFA and BFS over (catalogue node, automaton state)."""
from collections import defaultdict, deque
from functools import cache


class Machine:
    def __init__(self, tree):
        self.transitions = []
        self.start, self.final = self.compile(tree)

    def state(self):
        self.transitions.append([])
        return len(self.transitions) - 1

    def arc(self, src, symbol, dst):
        self.transitions[src].append((symbol, dst))

    def compile(self, tree, inverse=False):
        op, *parts = tree
        if op == "inv":
            return self.compile(parts[0], not inverse)
        left, right = self.state(), self.state()
        if op == "label":
            self.arc(left, (parts[0], "-" if inverse else "+"), right)
        elif op == "seq":
            tail = left
            for part in reversed(parts) if inverse else parts:
                entry, exit_ = self.compile(part, inverse)
                self.arc(tail, None, entry)
                tail = exit_
            self.arc(tail, None, right)
        elif op == "alt":
            for part in parts:
                entry, exit_ = self.compile(part, inverse)
                self.arc(left, None, entry)
                self.arc(exit_, None, right)
        else:
            entry, exit_ = self.compile(parts[0], inverse)
            self.arc(left, None, entry)
            self.arc(exit_, None, right)
            if op in {"*", "?"}:
                self.arc(left, None, right)
            if op in {"*", "+"}:
                self.arc(exit_, None, entry)
        return left, right


def query(graph, start, tree):
    if start not in graph.nodes:
        raise ValueError(f"unknown start node: {start}")
    machine = Machine(tree)

    @cache
    def closure(state):
        seen, stack = {state}, [state]
        while stack:
            for symbol, dest in machine.transitions[stack.pop()]:
                if symbol is None and dest not in seen:
                    seen.add(dest)
                    stack.append(dest)
        return tuple(sorted(seen))

    queue = deque()
    parents = {}
    for state in closure(machine.start):
        pair = (start, state)
        parents[pair] = None
        queue.append(pair)
    answers = {}
    while queue:
        pair = queue.popleft()
        node, state = pair
        if state == machine.final:
            path = []
            cursor = pair
            while parents[cursor] is not None:
                cursor, step = parents[cursor]
                path.append(step)
            answers[node] = list(reversed(path))
        for symbol, dest in machine.transitions[state]:
            if symbol is None:
                continue
            for edge_id, neighbor in graph.adjacency.get((node, *symbol), ()):
                for next_state in closure(dest):
                    nxt = (neighbor, next_state)
                    if nxt not in parents:
                        parents[nxt] = (pair, (edge_id, symbol[1]))
                        queue.append(nxt)
    return answers
