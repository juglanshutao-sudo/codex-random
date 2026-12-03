"""Positive ground truth maintenance by overdeletion and local rederivation."""
from collections import defaultdict
from dataclasses import dataclass
from support import RootSearch


def names(value, label):
    if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
        raise ValueError(f"{label} must be an array of nonblank strings")
    if len(set(value)) != len(value):
        raise ValueError(f"{label} contains duplicates")
    return frozenset(value)


@dataclass(frozen=True)
class Rule:
    id: str
    body: frozenset
    head: str


def full(roots, rules, enabled, forbidden=None):
    """Independent synchronous fixed point, optionally omitting one symbol."""
    witness = {k: None for k in roots if k != forbidden}
    visits = 0
    while True:
        layer = {}
        for rule in rules.values():
            visits += 1
            if (rule.id in enabled and rule.head != forbidden and rule.head not in witness
                    and rule.body <= witness.keys()):
                layer.setdefault(rule.head, rule.id)
        if not layer:
            return witness, visits
        witness.update(layer)


class Engine:
    def __init__(self, model):
        if not isinstance(model, dict) or set(model) - {"roots", "rules", "disabled", "events"}:
            raise ValueError("expected a model with roots, rules, optional disabled and events")
        self.roots = set(names(model.get("roots"), "roots"))
        rows = model.get("rules")
        if not isinstance(rows, list):
            raise ValueError("rules must be an array")
        self.rules = {}
        self.using = defaultdict(set)
        self.producing = defaultdict(set)
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"id", "if", "then"}:
                raise ValueError("each rule needs exactly id, if, then")
            rid, head = row["id"], row["then"]
            if not all(isinstance(v, str) and v.strip() for v in [rid, head]):
                raise ValueError("rule id and head must be nonblank strings")
            body = names(row["if"], f"{rid} premises")
            if not body or rid in self.rules:
                raise ValueError(f"{rid}: duplicate rule ID or empty premise list")
            self.rules[rid] = Rule(rid, body, head)
            self.producing[head].add(rid)
            for term in body:
                self.using[term].add(rid)
        disabled = names(model.get("disabled", []), "disabled")
        if disabled - self.rules.keys():
            raise ValueError("disabled contains unknown rule")
        self.enabled = self.rules.keys() - disabled
        self.truth = set(self.roots)
        self.visits = 0
        self._grow(self._out(self.roots))

    def _out(self, facts):
        return {rid for f in facts for rid in self.using.get(f, ())}

    def _grow(self, candidates):
        layers = []
        while candidates:
            added = set()
            for rid in candidates:
                self.visits += 1
                rule = self.rules[rid]
                if rid in self.enabled and rule.head not in self.truth and rule.body <= self.truth:
                    added.add(rule.head)
            if not added:
                break
            self.truth.update(added)
            layers.append(sorted(added))
            candidates = self._out(added)
        return layers

    def _delete(self, start):
        # Walk edges that actually fired before the edit. A surviving root is a cut point.
        frontier = {start} & self.truth - self.roots
        suspect = set()
        layers = []
        while frontier:
            layers.append(sorted(frontier))
            suspect.update(frontier)
            following = set()
            for rid in self._out(frontier):
                self.visits += 1
                rule = self.rules[rid]
                if rid in self.enabled and rule.body <= self.truth:
                    following.add(rule.head)
            frontier = following - suspect - self.roots
        self.truth.difference_update(suspect)
        boundary = {rid for f in suspect for rid in self.producing.get(f, ())}
        return layers, self._grow(boundary)

    def step(self, event):
        if not isinstance(event, list) or len(event) != 2:
            raise ValueError("event must be [operation, name]")
        op, target = event
        if op not in ("add", "withdraw", "enable", "disable") or not isinstance(target, str) or not target.strip():
            raise ValueError("invalid operation or blank target")
        root_edit = op in ("add", "withdraw")
        if not root_edit and target not in self.rules:
            raise ValueError(f"unknown rule {target!r}")
        pool = self.roots if root_edit else self.enabled
        adding = op in ("add", "enable")
        changed = (target in pool) != adding
        old = self.truth.copy()
        self.visits = 0
        cut, grow = [], []
        if changed:
            if adding:
                pool.add(target)
            else:
                pool.remove(target)
            if op == "add" and target not in old:
                self.truth.add(target)
                grow = [[target]] + self._grow(self._out([target]))
            elif op == "enable":
                grow = self._grow({target})
            elif op == "withdraw":
                cut, grow = self._delete(target)
            elif op == "disable":
                rule = self.rules[target]
                self.visits += 1
                if rule.body <= old:
                    cut, grow = self._delete(rule.head)
        return {"event": event, "changed": changed, "added": sorted(self.truth - old),
                "withdrawn": sorted(old - self.truth), "retained": sorted(self.truth & old),
                "suspect_rounds": cut, "derived_rounds": grow, "local_rule_visits": self.visits}

    def audit(self):
        witness, visits = full(self.roots, self.rules, self.enabled)
        if self.truth != witness.keys():
            raise RuntimeError(f"closure mismatch: {sorted(self.truth ^ witness.keys())}")
        return visits

    def _blocked_cycles(self, target):
        """SCCs in reachable, currently absent premise links of enabled rules."""
        graph = {}
        pending = [target]
        while pending:
            term = pending.pop()
            if term in graph:
                continue
            neighbors = set()
            for rid in self.producing.get(term, ()):
                if rid in self.enabled:
                    neighbors.update(self.rules[rid].body - self.truth)
            graph[term] = neighbors
            pending.extend(neighbors - graph.keys())
        reverse = defaultdict(set)
        for parent, children in graph.items():
            for child in children:
                reverse[child].add(parent)
        visited, finish = set(), []
        for start in graph:
            stack = [(start, False)]
            while stack:
                term, closing = stack.pop()
                if closing:
                    finish.append(term)
                elif term not in visited:
                    visited.add(term)
                    stack.append((term, True))
                    stack.extend((child, False) for child in graph[term] if child not in visited)
        visited.clear()
        cycles = []
        for start in reversed(finish):
            if start in visited:
                continue
            group = set()
            pending = [start]
            while pending:
                term = pending.pop()
                if term in visited:
                    continue
                visited.add(term)
                group.add(term)
                pending.extend(reverse[term] - visited)
            if len(group) > 1 or start in graph[start]:
                cycles.append(sorted(group))
        return sorted(cycles)

    def proof_dag(self, goals, path):
        pending = list(goals)
        proof = {}
        while pending:
            term = pending.pop()
            if term in proof:
                continue
            parent = path[term]
            proof[term] = {"root": True} if parent is None else {
                "rule": parent, "premises": sorted(self.rules[parent].body)}
            if parent is not None:
                pending.extend(self.rules[parent].body)
        return {k: proof[k] for k in sorted(proof)}

    def prove(self, fact, roots):
        chosen = names(roots, "selected roots")
        if not chosen <= self.roots:
            raise ValueError(f"selected facts are not current roots: {sorted(chosen - self.roots)}")
        path, visits = full(chosen, self.rules, self.enabled)
        return {"fact": fact, "selected_roots": sorted(chosen), "derivable": fact in path,
                "proof": self.proof_dag([fact], path) if fact in path else {},
                "full_scan_visits": visits}

    def explain(self, fact, limit=32, budget=5000):
        # Removing the query from the proof search excludes circular alternatives,
        # including proofs that pass through an indirectly grounded intermediate.
        path, _ = full(self.roots, self.rules, self.enabled, forbidden=fact)
        options = []
        for rid in sorted(self.producing.get(fact, ())):
            rule = self.rules[rid]
            option = {"rule": rid, "premises": sorted(rule.body)}
            missing = rule.body - self.truth
            if rid not in self.enabled:
                option["state"] = "disabled"
            elif missing:
                option.update(state="missing", missing=sorted(missing))
            elif not rule.body <= path.keys():
                option.update(state="requires_conclusion", dependent=sorted(rule.body - path.keys()))
            else:
                option.update(state="grounded", proof=self.proof_dag(rule.body, path))
            options.append(option)
        return {"fact": fact, "present": fact in self.truth, "direct": fact in self.roots,
                "alternatives": options, "minimal_root_supports": RootSearch(self, fact).minimal(limit, budget),
                "unrooted_cycles": [] if fact in self.truth else self._blocked_cycles(fact)}
