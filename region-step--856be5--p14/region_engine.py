"""Run validated control models and retain the reasons for each microstep."""
from collections import deque

from scxml_model import EVENT


def ordered(states, reverse=False):
    return sorted(states, key=lambda state: state.node.order, reverse=reverse)


def keys(states):
    return [state.key for state in ordered(states)]


def domain(t):
    if not t.targets:
        return None
    if (t.node.attrs.get("type") == "internal" and t.source.kind == "state"
            and t.source.children and all(target.below(t.source) for target in t.targets)):
        return t.source
    return next(a for a in t.source.ancestors()
                if a.kind in ("state", "scxml") and all(target.below(a) for target in t.targets))


class Engine:
    def __init__(self, root):
        self.root = root
        self.active = set()
        self.queue = deque()
        self.terminal = None

    def leaves(self):
        return keys(s for s in self.active if not s.children)

    def select(self, event):
        candidates = {}
        for leaf in ordered(s for s in self.active if not s.children):
            for source in (leaf, *leaf.ancestors()):
                selected = next((t for t in source.transitions if t.matches(event)), None)
                if selected:
                    candidates.setdefault(selected, []).append(leaf.key)
                    break

        exits = {}
        for t in candidates:
            boundary = domain(t)
            exits[t] = {s for s in self.active if boundary and s.below(boundary)}
        kept = []
        conflicts = []

        def loss(winner, loser):
            conflicts.append({
                "winner": winner.key, "loser": loser.key,
                "reason": "descendant-source" if winner.source.below(loser.source) else "earlier-selecting-leaf",
                "shared_exit": keys(exits[winner] & exits[loser]),
            })

        for t in candidates:
            overlaps = [k for k in kept if exits[t] & exits[k]]
            blocker = next((k for k in overlaps if not t.source.below(k.source)), None)
            if blocker:
                loss(blocker, t)
            else:
                for k in overlaps:
                    loss(t, k)
                    kept.remove(k)
                kept.append(t)
        kept.sort(key=lambda t: t.node.order)
        reasons = {
            "candidates": [
                {"transition": t.key, "source": t.source.key, "target": t.targets[0].key if len(t.targets)==1 else [x.key for x in t.targets] or None,
                 "line": t.node.line, "selected_by": leaves, "exit_set": keys(exits[t])}
                for t, leaves in candidates.items()
            ],
            "conflicts": conflicts,
            "selected": [t.key for t in kept],
        }
        exit_set = set().union(*(exits[t] for t in kept))
        return kept, exit_set, reasons

    def enqueue(self, event, owner, phase, ops):
        self.queue.append(event)
        ops.append({"op": "enqueue", "event": event, "owner": owner, "phase": phase})

    def actions(self, nodes, owner, phase, ops):
        for n in nodes:
            self.enqueue(n.attrs["event"], owner, phase, ops)

    def in_final(self, state):
        if state.kind == "parallel":
            return all(self.in_final(s) for s in state.children)
        return any(s.kind == "final" and s in self.active for s in state.children)

    def enter(self, requests, ops):
        planned = set()
        defaults = set()

        def path(target, boundary):
            s = target
            while s is not boundary:
                planned.add(s)
                s = s.parent

        for target, boundary in requests:
            path(target, boundary)
        # Resolve explicit descendants before filling missing parallel regions.
        processed = set()
        while planned - processed:
            s = min(planned - processed, key=lambda v: v.node.order)
            processed.add(s)
            if s.kind == "parallel":
                planned.update(s.children)
            elif s.initial and not planned.intersection(s.children):
                defaults.add(s)
                path(s.initial, s)

        for s in ordered(planned):
            self.active.add(s)
            ops.append({"op": "enter", "state": s.key})
            self.actions(s.entry, s.key, "onentry", ops)
            if s in defaults:
                self.actions(s.initial_actions, s.key, "initial", ops)
            if s.kind == "final":
                if s.parent is self.root:
                    self.terminal = s.key
                else:
                    p = s.parent
                    self.enqueue("done.state." + p.key, p.key, "completion", ops)
                    if p.parent.kind == "parallel" and self.in_final(p.parent):
                        self.enqueue("done.state." + p.parent.key, p.parent.key, "completion", ops)

    def exit(self, states, ops):
        for s in ordered(states, reverse=True):
            ops.append({"op": "exit", "state": s.key})
            self.actions(s.exit, s.key, "onexit", ops)
            self.active.remove(s)

    def step(self, selection, ops):
        transitions, exiting, _ = selection
        self.exit(exiting, ops)
        requests = []
        for t in transitions:
            ops.append({"op": "take", "transition": t.key})
            self.actions(t.node.children, t.key, "transition", ops)
            requests.extend((target, domain(t)) for target in t.targets)
        self.enter(requests, ops)


def run(root, events=(), limit=256):
    """Every call creates a fresh session. limit counts taken steps per macrostep."""
    events = list(events)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive integer")
    if any(not isinstance(e, str) or not EVENT.fullmatch(e) for e in events):
        raise ValueError("script must contain single event names")
    engine = Engine(root)
    result = {"schema": 1, "status": "stable", "macros": [], "unconsumed": []}
    for index, external in enumerate([None, *events]):
        macro = {"index": index, "external": external, "before": engine.leaves(), "steps": []}
        result["macros"].append(macro)
        count = 0

        def record(kind, event, selection=None):
            nonlocal count
            before = engine.leaves()
            queued = list(engine.queue)
            ops = []
            row = {"kind": kind, "event": event, "before": before, "queue_before": queued, "ops": ops}
            if selection is None:
                engine.enter([(root.initial, root)], ops)
            else:
                row.update(selection[2])
                if selection[0] and count >= limit:
                    row["blocked"] = True
                    result["status"] = "limit"
                    result["error"] = f"macro {index}: microstep budget {limit} exhausted before {kind}"
                else:
                    if kind == "internal":
                        consumed = engine.queue.popleft()
                        if consumed != event:
                            raise RuntimeError("internal event selection and consumption diverged")
                    if selection[0]:
                        count += 1
                        engine.step(selection, ops)
            row.update(after=engine.leaves(), queue_after=list(engine.queue))
            macro["steps"].append(row)

        if index == 0:
            record("initial", None)
        else:
            record("external", external, engine.select(external))
        while not engine.terminal and result["status"] != "limit":
            selection = engine.select(None)
            if selection[0]:
                record("eventless", None, selection)
            elif engine.queue:
                event = engine.queue[0]
                record("internal", event, engine.select(event))
            else:
                break
        macro["after"] = engine.leaves()
        if engine.terminal or result["status"] == "limit":
            result["unconsumed"] = events[index:]
            break

    result["leaves"] = engine.leaves()
    if engine.terminal:
        result["status"] = "completed"
        ops = []
        engine.exit(set(engine.active), ops)
        result["shutdown"] = ops
    result["pending_internal"] = list(engine.queue)
    return result
