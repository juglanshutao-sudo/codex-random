"""Delete/rederive maintenance for the restricted rule language."""
from bisect import bisect_right
from collections import Counter, defaultdict, deque


def match(atom, row, bindings):
    out = dict(bindings)
    for (var, term), value in zip(atom.terms, row):
        if (out.setdefault(term, value) if var else term) != value:
            return None
    return out


def project(atom, env):
    return atom.relation, tuple(env[t] if var else t for var, t in atom.terms)


class Relation:
    def __init__(self, arity):
        # Ordered dictionaries give stable traversal with constant-time membership.
        self.rows = {}
        self.columns = [defaultdict(dict) for _ in range(arity)]

    def add(self, row):
        self.rows[row] = None
        for index, value in zip(self.columns, row):
            index[value][row] = None

    def remove(self, row):
        del self.rows[row]
        for index, value in zip(self.columns, row):
            del index[value][row]
            if not index[value]:
                del index[value]

    def bucket(self, atom, env):
        choice = self.rows
        for pos, (var, term) in enumerate(atom.terms):
            if not var or term in env:
                value = env[term] if var else term
                bucket = self.columns[pos].get(value, ())
                if len(bucket) <= len(choice):
                    choice = bucket
        return choice


class Engine:
    def __init__(self, program, proofs=False):
        self.p = program
        self.proofs = proofs
        self.rule_ids = {rule: i for i, rule in enumerate(program.rules, 1)}
        self.db = {name: Relation(n) for name, n in program.arity.items()}

    def matches(self, atom, env):
        self.stats["probes"] += 1
        for row in self.db[atom.relation].bucket(atom, env):
            self.stats["join_visits"] += 1
            state = match(atom, row, env)
            if state is not None:
                yield state

    def witness(self, rule, env):
        return self.rule_ids[rule], tuple(project(atom, env) for atom in rule.body)

    def consequences(self, fact, capture=False):
        name, row = fact
        for rule, i in self.p.uses[name]:
            self.stats["anchor_visits"] += 1
            env = match(rule.body[i], row, {})
            if env is None:
                continue
            if len(rule.body) == 1:
                yield project(rule.head, env), self.witness(rule, env) if capture else None
            else:
                for state in self.matches(rule.body[1 - i], env):
                    yield project(rule.head, state), self.witness(rule, state) if capture else None

    def supported(self, fact):
        name, row = fact
        for rule in self.p.defs[name]:
            env = match(rule.head, row, {})
            if env is None:
                continue
            atoms = sorted(rule.body, key=lambda a: len(self.db[a.relation].bucket(a, env)))
            for state in self.matches(atoms[0], env):
                complete = state if len(atoms) == 1 else next(self.matches(atoms[1], state), None)
                if complete is not None:
                    return self.witness(rule, complete) if self.proofs else True
        return None

    def apply(self, removed, inserted):
        self.stats = {k: 0 for k in ("anchor_visits", "join_visits", "probes")}
        # Enumerate dependants with the OLD database intact, including joint deletions.
        lost = set()
        q = deque(sorted(removed))
        while q:
            for item, _ in self.consequences(q.popleft()):
                if item not in lost:
                    lost.add(item)
                    q.append(item)
        for name, row in sorted(lost | removed):
            self.db[name].remove(row)

        # Seed from surviving proofs only. A cycle alone cannot start a derivation.
        seeds = set()
        self.proof_updates = {}
        if self.proofs:
            self.proof_updates.update(dict.fromkeys(lost | removed))
            self.proof_updates.update(dict.fromkeys(inserted, (0, ())))
        for item in sorted(lost):
            witness = self.supported(item)
            if witness is not None:
                seeds.add(item)
                if self.proofs:
                    self.proof_updates[item] = witness
        q = deque(sorted(seeds | inserted))
        for name, row in q:
            self.db[name].add(row)
        gained = set(seeds)
        while q:
            # Materialize this anchor's results before mutating its join partner.
            candidates = {}
            for item, witness in self.consequences(q.popleft(), capture=self.proofs):
                candidates.setdefault(item, witness)
            for item, witness in candidates.items():
                name, row = item
                if row not in self.db[name].rows:
                    self.db[name].add(row)
                    gained.add(item)
                    if self.proofs:
                        self.proof_updates[item] = witness
                    q.append(item)
        self.stats.update(overdeleted=len(lost), rederived=len(lost & gained),
                          tuple_visits=self.stats["anchor_visits"] + self.stats["join_visits"])
        return gained - lost, lost - gained, self.stats.copy()


class Stream:
    def __init__(self, program, check=False, proofs=False):
        self.program, self.check = program, check
        self.engine = Engine(program, proofs)
        self._revisions = defaultdict(list) if proofs else None
        self.frontier = 0
        self.pending = defaultdict(Counter)
        self.counts = Counter()
        self._history = []

    @property
    def history(self):
        return tuple(self._history)

    def update(self, time, name, values, count):
        if type(time) is not int or time < self.frontier:
            raise ValueError(f"time {time!r} is invalid or closed at frontier {self.frontier}")
        if not isinstance(name, str) or name not in self.program.inputs:
            raise ValueError(f"unknown input {name!r}")
        if type(values) is not list or len(values) != self.program.inputs[name] or not all(isinstance(x, str) for x in values):
            raise ValueError(f"{name} expects {self.program.inputs[name]} string values")
        if type(count) is not int or count == 0:
            raise ValueError("signed_count must be a nonzero integer")
        self.pending[time][name, tuple(values)] += count

    def advance(self, frontier):
        if type(frontier) is not int or frontier < self.frontier:
            raise ValueError(f"invalid frontier {frontier!r}, current {self.frontier}")
        times = sorted(t for t in self.pending if t < frontier)
        # Validate every affected prefix before committing any version in this advance.
        changes = Counter()
        for t in times:
            for fact, diff in self.pending[t].items():
                changes[fact] += diff
                if self.counts[fact] + changes[fact] < 0:
                    raise ValueError(f"time {t}: negative multiplicity for {fact!r}")
        records = []
        for t in times:
            inserted, removed = set(), set()
            for fact, diff in self.pending.pop(t).items():
                before = self.counts[fact]
                after = before + diff
                if before == 0 and after > 0:
                    inserted.add(fact)
                if before > 0 and after == 0:
                    removed.add(fact)
                if after:
                    self.counts[fact] = after
                else:
                    self.counts.pop(fact, None)
            plus, minus, stats = self.engine.apply(removed, inserted)
            if self._revisions is not None:
                for fact, witness in self.engine.proof_updates.items():
                    revisions = self._revisions[fact]
                    if not revisions or revisions[-1][1] != witness:
                        revisions.append((t, witness))
            plus = sorted(f for f in plus if f[0] in self.program.outputs)
            minus = sorted(f for f in minus if f[0] in self.program.outputs)
            self._history.append((t, tuple(plus), tuple(minus)))
            record = {"time": t, "added": plus, "removed": minus, "maintenance": stats}
            if self.check:
                from oracle import fixed_point
                tables, metrics = fixed_point(self.program, self.counts)
                for name, result in tables.items():
                    if result != self.engine.db[name].rows.keys():
                        raise AssertionError(f"oracle mismatch at time {t} in {name}")
                record["recompute"] = {**metrics, "equal": True}
            records.append(record)
        self.frontier = frontier
        return records

    def snapshot(self, t):
        if type(t) is not int or not 0 <= t < self.frontier:
            raise ValueError(f"snapshot {t!r} outside closed interval [0, {self.frontier})")
        rows = set()
        for time, plus, minus in self._history:
            if time > t:
                break
            rows.difference_update(minus)
            rows.update(plus)
        return sorted(rows)

    def explain(self, t, relation, row):
        """Return a topologically ordered grounded certificate at a closed logical time."""
        if self._revisions is None:
            raise ValueError("explanations require a stream opened with proofs=True")
        if type(t) is not int or not 0 <= t < self.frontier:
            raise ValueError(f"explanation time {t!r} outside closed interval [0, {self.frontier})")
        if relation not in self.program.arity:
            raise ValueError(f"unknown relation {relation!r}")
        if not isinstance(row, (tuple, list)) or len(row) != self.program.arity[relation] or not all(isinstance(v, str) for v in row):
            raise ValueError(f"{relation} expects {self.program.arity[relation]} string values")

        def witness_at(fact):
            versions = self._revisions.get(fact, ())
            i = bisect_right(versions, t, key=lambda v: v[0])
            return versions[i - 1][1] if i else None

        target = (relation, tuple(row))
        answer = {"as_of": t, "target": target, "present": False, "nodes": []}
        if witness_at(target) is None:
            return answer
        ids, nodes = {}, answer["nodes"]
        work = [(target, False)]
        while work:
            fact, expanded = work.pop()
            if fact in ids:
                continue
            rule_id, premises = witness_at(fact)
            if expanded:
                ids[fact] = len(nodes)
                nodes.append({"fact": fact, "rule": rule_id, "premises": [ids[p] for p in premises]})
            else:
                work.append((fact, True))
                work.extend((p, False) for p in reversed(premises))
        answer["present"] = True
        return answer
