"""Conservative CFG dataflow. Never labels its own diagnostics as executable."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .model import Program
from .explanations import attach_explanations


@dataclass
class AbstractState:
    owners: dict[str, frozenset]
    refs: dict[str, frozenset]

    def copy(self):
        return AbstractState(self.owners.copy(), self.refs.copy())

    def join(self, other):
        return AbstractState({k: self.owners[k] | other.owners[k] for k in self.owners},
                             {k: self.refs[k] | other.refs[k] for k in self.refs})


def uses_defs(program, node):
    op, a = node.op, node.args
    if op == "new":
        return set(), {a[0]}
    if op == "move":
        return {a[1]}, set(a)
    if op == "borrow":
        return {a[2]}, {a[0]}
    if op in {"use", "write"}:
        return {a[0]}, set()
    if op == "drop":
        return {a[0]}, {a[0]}
    if op == "branch":
        return {a[0]}, set()
    if op == "set":
        rhs = a[1].lstrip("!")
        return ({rhs} if rhs in program.symbols else set()), {a[0]}
    return set(), set()


def liveness(program):
    size = len(program.instructions)
    before, after = [set() for _ in range(size)], [set() for _ in range(size)]
    predecessors = [set() for _ in range(size)]
    for n, successors in enumerate(program.successors):
        for successor in successors:
            predecessors[successor].add(n)
    pending = deque(reversed(range(size)))
    queued, visits, changes = set(pending), 0, 0
    while pending:
        n = pending.popleft()
        queued.remove(n)
        visits += 1
        out = set().union(*(before[s] for s in program.successors[n]))
        use, define = uses_defs(program, program.instructions[n])
        incoming = use | (out - define)
        if incoming != before[n] or out != after[n]:
            before[n], after[n] = incoming, out
            changes += 1
            for p in sorted(predecessors[n]):
                if p not in queued:
                    queued.add(p)
                    pending.append(p)
    return before, after, {"worklist_visits": visits, "changed_nodes": changes, "converged": True}


def transfer(program, node, state):
    result, op, a = state.copy(), node.op, node.args
    if op == "new":
        result.owners[a[0]] = frozenset({"alive"})
    elif op == "move":
        result.owners[a[1]] = frozenset({"moved"})
        result.owners[a[0]] = frozenset({"alive"})
    elif op == "borrow":
        result.refs[a[0]] = frozenset({node.id})
    elif op == "drop":
        mapping = result.owners if program.symbols[a[0]] == "owner" else result.refs
        mapping[a[0]] = frozenset({"dropped"})
    return result


def flow_states(program):
    initial = AbstractState({k: frozenset({"uninitialized"}) for k in program.owners},
                            {k: frozenset({"uninitialized"}) for k in program.references})
    incoming = [None] * len(program.instructions)
    incoming[program.entry] = initial
    pending, queued, visits = deque([program.entry]), {program.entry}, 0
    while pending:
        n = pending.popleft()
        queued.remove(n)
        visits += 1
        out = transfer(program, program.instructions[n], incoming[n])
        for successor in program.successors[n]:
            old = incoming[successor]
            joined = old.join(out) if old is not None else out.copy()
            if old != joined:
                incoming[successor] = joined
                if successor not in queued:
                    queued.add(successor)
                    pending.append(successor)
    return incoming, {"worklist_visits": visits, "converged": True}


def active_loans(program, state, live, mode, exclude_ref=None):
    active = set()
    for ref, bindings in state.refs.items():
        if ref != exclude_ref and (mode == "lexical" or ref in live):
            active.update(value for value in bindings if isinstance(value, int))
    return sorted(active)


def diagnose_node(program, node, state, live, mode):
    diagnostics = []

    def add(code, subject, message, loan=None, facts=None):
        diagnostics.append({"code": code, "node": node.id, "subject": subject,
                            "loan": loan, "message": message, "facts": facts or {},
                            "file": program.filename, "span": node.span.as_dict(),
                            "classification": "static_may", "witness_ids": []})

    def owner(name, via=None, loan=None):
        bad = sorted(state.owners[name] - {"alive"})
        if bad:
            add("BL006" if via else "BL001", via or name,
                f"'{via or name}' may refer to an unavailable resource" if via else
                f"owner '{name}' may be unavailable", loan,
                {"owner": name, "possible_states": bad})

    def destination(name):
        if "alive" in state.owners[name]:
            add("BL003", name, f"destination '{name}' may still own a live resource")

    def conflicts(place, access, subject=None, exclude_ref=None, exclude_loan=None):
        for loan_id in active_loans(program, state, live, mode, exclude_ref):
            loan = program.instructions[loan_id]
            if loan_id != exclude_loan and loan.args[2] == place:
                if access != "read" or loan.args[1] == "mutable":
                    add("BL004", subject or place,
                        f"{node.op} of '{subject or place}' may conflict with {loan.args[1]} loan L{loan_id}",
                        loan_id, {"owner": place, "reference": loan.args[0],
                                  "borrow_span": loan.span.as_dict(), "access": access})

    op, a = node.op, node.args
    if op == "new":
        destination(a[0])
        conflicts(a[0], "exclusive")
    elif op == "move":
        if a[0] == a[1]:
            add("BL007", a[0], "a resource cannot be moved into the same slot")
        owner(a[1])
        destination(a[0])
        conflicts(a[1], "exclusive")
        conflicts(a[0], "exclusive")
    elif op == "borrow":
        owner(a[2])
        conflicts(a[2], "read" if a[1] == "shared" else "exclusive", exclude_ref=a[0])
    elif op in {"use", "write", "drop"}:
        name = a[0]
        if program.symbols[name] == "owner":
            owner(name)
            conflicts(name, "read" if op == "use" else "exclusive")
        else:
            missing = sorted(v for v in state.refs[name] if isinstance(v, str))
            if missing:
                add("BL002", name, f"reference '{name}' may be unavailable", facts={"possible_states": missing})
            if op != "drop":
                for loan_id in sorted(v for v in state.refs[name] if isinstance(v, int)):
                    loan = program.instructions[loan_id]
                    owner(loan.args[2], name, loan_id)
                    if op == "write" and loan.args[1] == "shared":
                        add("BL005", name, f"cannot write through shared reference '{name}'", loan_id)
                    access = "exclusive" if loan.args[1] == "mutable" else "read"
                    conflicts(loan.args[2], access, name, exclude_loan=loan_id)
    return diagnostics


def analyze_static(program: Program, mode="nll"):
    if mode not in {"nll", "lexical"}:
        raise ValueError("lifetime mode must be nll or lexical")
    before, after, live_stats = liveness(program)
    incoming, flow_stats = flow_states(program)
    diagnostics, seen = [], set()
    for node in program.instructions:
        state = incoming[node.id]
        if state is None:
            continue
        for diagnostic in diagnose_node(program, node, state, before[node.id], mode):
            key = tuple(diagnostic[k] for k in ("node", "code", "subject", "loan"))
            if key not in seen:
                seen.add(key)
                diagnostic["id"] = f"D{len(diagnostics) + 1:03d}"
                diagnostics.append(diagnostic)
    explanation_failures = attach_explanations(program, diagnostics, mode)
    regions = []
    for loan in program.instructions:
        if loan.op != "borrow":
            continue
        active = [n.id for n in program.instructions if incoming[n.id] is not None and
                  loan.id in active_loans(program, incoming[n.id], before[n.id], mode)]
        regions.append({"loan": loan.id, "reference": loan.args[0], "kind": loan.args[1],
                        "owner": loan.args[2], "issued_at": loan.span.as_dict(),
                        "active_on_entry": active,
                        "ends_on_edges": [[n, s] for n in active for s in program.successors[n]
                                          if s not in active]})
    nodes = [{"id": n.id, "block": n.block, "text": n.text, "span": n.span.as_dict(),
              "successors": list(program.successors[n.id]), "reachable_in_syntactic_cfg": incoming[n.id] is not None,
              "live_in": sorted(before[n.id]), "live_out": sorted(after[n.id])}
             for n in program.instructions]
    return {"semantics": "syntactic_cfg_nll" if mode == "nll" else "single_scope_lexical_baseline",
            "diagnostics": diagnostics, "nodes": nodes, "loan_regions": regions,
            "fixed_points": {"liveness": live_stats, "ownership": flow_stats},
            "explanation_failures": explanation_failures}
