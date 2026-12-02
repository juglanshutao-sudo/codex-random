"""Incremental single-sheet workbook. Edges point from formulas to their inputs."""
from collections import defaultdict, deque
import math

from formula import Calculation, Fault, compile_source, coordinates, evaluate


def components(nodes, refs, users):
    """Kosaraju on the dirty subgraph. Return dependency components first."""
    finished = []
    seen = set()
    for root in sorted(nodes):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(sorted(nodes.intersection(refs.get(root, ())))))]
        while stack:
            node, edges = stack[-1]
            child = next(edges, None)
            if child is None:
                finished.append(node)
                stack.pop()
            elif child not in seen:
                seen.add(child)
                stack.append((child, iter(sorted(nodes.intersection(refs.get(child, ()))))))
    groups = []
    seen.clear()
    for root in reversed(finished):
        if root in seen:
            continue
        group = []
        stack = [root]
        seen.add(root)
        while stack:
            node = stack.pop()
            group.append(node)
            for child in users.get(node, ()):
                if child in nodes and child not in seen:
                    seen.add(child)
                    stack.append(child)
        groups.append(tuple(sorted(group)))
    return reversed(groups)


def cycle_faults(group, refs, users):
    """One real loop per SCC + routes from every other member to that loop."""
    members = set(group)
    pivot = group[0]
    route = {pivot: ""}
    queue = deque([pivot])
    while queue:
        node = queue.popleft()
        for parent in sorted(members.intersection(users.get(node, ()))):
            if parent not in route:
                route[parent] = node
                queue.append(parent)
    cycle = [pivot, min(members.intersection(refs[pivot]))]
    while cycle[-1] != pivot:
        cycle.append(route[cycle[-1]])
    witness = tuple(cycle)
    on_cycle = set(cycle)
    for cell in group:
        via = "" if cell in on_cycle else route[cell]
        yield cell, Fault("#CYCLE!", "circular dependency", via, group, witness)


def display(value):
    return value.code if isinstance(value, Fault) else value


def validate_edits(edits):
    if not isinstance(edits, dict):
        raise ValueError("cells must be an object mapping addresses to sources")
    normalized = {}
    for key, source in edits.items():
        coordinates(key)
        name = key.upper()
        if name in normalized:
            raise ValueError(f"duplicate address {name}")
        if type(source) in (int, float):
            try:
                finite = math.isfinite(source)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError(f"{name}: source must fit a finite binary64 number")
        elif source is not None and not isinstance(source, str):
            raise ValueError(f"{name}: expected a number, text, formula or null")
        normalized[name] = source if source != "" else None
    return normalized


class Workbook:
    def __init__(self, cells=None):
        self.sources = {}
        self.trees = {}
        self.refs = {}
        self.users = defaultdict(set)
        self.values = {}
        if cells is not None:
            self.edit(cells)

    def edit(self, edits):
        normalized = validate_edits(edits)
        changed = {c:s for c,s in normalized.items() if self.sources.get(c) != s}
        # Parse the whole transaction before installing edges.
        compiled = {c:compile_source(s) for c,s in changed.items()}
        edges = {}
        for cell, source in changed.items():
            tree, new = compiled[cell]
            old = self.refs.get(cell, set())
            added, removed = new-old, old-new
            if added or removed:
                edges[cell] = {"added":sorted(added), "removed":sorted(removed)}
            for p in removed:
                self.users[p].remove(cell)
                if not self.users[p]:
                    del self.users[p]
            for p in added:
                self.users[p].add(cell)
            if source is None:
                self.sources.pop(cell, None)
                self.refs.pop(cell, None)
                self.trees.pop(cell, None)
            else:
                self.sources[cell] = source
                self.trees[cell] = tree
                self.refs[cell] = new

        dirty = set(changed)
        queue = deque(changed)
        while queue:
            for user in self.users.get(queue.popleft(), ()):
                if user not in dirty:
                    dirty.add(user)
                    queue.append(user)

        order = []
        updates = {}
        cycles = []

        def record(cell, value):
            before = self.values.get(cell)
            order.append(cell)
            updates[cell] = {"before": display(before), "after": display(value),
                             "changed": before != value}
            if cell in self.sources:
                self.values[cell] = value
            else:
                self.values.pop(cell, None)

        for group in components(dirty, self.refs, self.users):
            first = group[0]
            if len(group) > 1 or first in self.refs.get(first, ()):
                for cell, fault in cycle_faults(group, self.refs, self.users):
                    record(cell, fault)
                cycles.append({"members":list(group), "cycle":list(self.values[first].cycle)})
            elif first not in self.sources:
                record(first, None)
            else:
                try:
                    result = evaluate(self.trees[first], self._lookup)
                except Calculation as error:
                    result = error.fault
                record(first, result)
        dirty_defined = sum(c in self.sources for c in dirty)
        return {"edited":sorted(changed), "edges":edges, "order":order, "updates":updates,
                "cycles":cycles, "reused":len(self.sources)-dirty_defined}

    def _lookup(self, address):
        value = self.values.get(address)
        if isinstance(value, Fault):
            raise Calculation("#BLOCKED!", f"dependency {address} has an error", address)
        return value

    def causes(self, address):
        """One shortest input path to each stored root error or reachable cyclic SCC."""
        coordinates(address)
        name = address.upper()
        parents = {name: None}
        queue = deque([name])
        roots = []
        reported = set()
        while queue:
            node = queue.popleft()
            fault = self.values.get(node)
            if not isinstance(fault, Fault):
                continue
            # An SCC is one repair target even if several members feed this result.
            key = fault.members[0] if fault.members else node
            if fault.code != "#BLOCKED!" and key not in reported:
                reported.add(key)
                path = [node]
                while parents[path[-1]] is not None:
                    path.append(parents[path[-1]])
                record = {"origin":node, "path":list(reversed(path)), "code":fault.code,
                          "message":fault.message}
                if fault.cycle:
                    entry = [node]
                    while self.values[entry[-1]].via:
                        entry.append(self.values[entry[-1]].via)
                    record.update(members=list(fault.members), cycle=list(fault.cycle),
                                  entry_to_cycle=entry)
                roots.append(record)
            for source in sorted(self.refs.get(node, ())):
                if source not in parents and isinstance(self.values.get(source), Fault):
                    parents[source] = node
                    queue.append(source)
        return roots

    def explain(self, address):
        coordinates(address)
        name = address.upper()
        value = self.values.get(name)
        info = {"cell":name, "source":self.sources.get(name), "value":display(value),
                "precedents":sorted(self.refs.get(name, ())), "dependents":sorted(self.users.get(name, ()))}
        if isinstance(value, Fault):
            path = [name]
            fault = value
            while fault.via:
                path.append(fault.via)
                fault = self.values[fault.via]
            info.update(path=path, root_error=fault.code, message=fault.message)
            if fault.cycle:
                info.update(cycle=list(fault.cycle), members=list(fault.members))
        return info
