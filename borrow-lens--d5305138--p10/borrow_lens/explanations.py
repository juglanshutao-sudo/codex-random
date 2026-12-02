"""Shortest *syntactic* future-use explanations, never executable witnesses.

This presentation layer does not determine liveness or alter ownership rules.
The analyzer's fixed point and the concrete interpreter remain independent.
"""
from __future__ import annotations

from collections import deque


def shortest_future_use(program, start, reference):
    """Return a minimum-edge use-before-rebind path, or None.

    Successor order breaks ties (branch true before false). A shortest path is
    simple, so one predecessor per node suffices even with CFG back-edges.
    drop(ref) reads before killing: it is a goal, never an interior path node.
    """
    if type(start) is not int or not 0 <= start < len(program.instructions):
        raise ValueError("explanation start must be an existing CFG node")
    if program.symbols.get(reference) != "ref":
        raise ValueError("future-use explanations require a reference symbol")
    pending, predecessor = deque([start]), {start: None}
    while pending:
        point = pending.popleft()
        instruction = program.instructions[point]
        if instruction.op in {"use", "write", "drop"} and instruction.args[0] == reference:
            path = []
            while point is not None:
                path.append(point)
                point = predecessor[point]
            return list(reversed(path))
        if instruction.op == "borrow" and instruction.args[0] == reference:
            continue
        for successor in program.successors[point]:
            if successor not in predecessor:
                predecessor[successor] = point
                pending.append(successor)
    return None


def attach_explanations(program, diagnostics, mode):
    """Decorate only BL004; return inconsistencies without inventing a path."""
    cache, failures, source_hash = {}, [], program.sha256
    for diagnostic in diagnostics:
        if diagnostic["code"] != "BL004":
            continue
        loan = program.instructions[diagnostic["loan"]]
        reference, start = loan.args[0], diagnostic["node"]
        explanation = {
            "schema": "borrow-lens-liveness-explanation/v1",
            "evidence_level": "static_may_explanation", "execution_witness": False,
            "source_sha256": source_hash, "file": program.filename,
            "loan": loan.id, "reference": reference, "owner": loan.args[2],
            "start_node": start, "node_path": [], "edge_count": None,
            "steps": [], "edges": [], "target_use": None,
        }
        diagnostic["why_live"] = explanation
        if mode == "lexical":
            explanation.update({
                "kind": "lexical_binding", "branch_feasibility": "not_applicable",
                "reason": "The may-state retains this binding until drop, rebind or scope exit; this mode does not require a future use.",
            })
            continue
        key = (start, reference)
        if key not in cache:
            cache[key] = shortest_future_use(program, start, reference)
        path = cache[key]
        if path is None:
            explanation.update({"kind": "missing_future_use_path", "branch_feasibility": "not_checked",
                                "reason": "A static NLL conflict had no use-before-rebind path; internal inconsistency."})
            failures.append({"diagnostic_id": diagnostic["id"], "node": start, "reference": reference})
            continue
        steps = [{"node": n, "block": program.instructions[n].block,
                  "span": program.instructions[n].span.as_dict(), "instruction": program.instructions[n].text}
                 for n in path]
        edges = []
        for point, successor in zip(path, path[1:]):
            statement = program.instructions[point]
            index = program.successors[point].index(successor)
            branch = statement.op == "branch"
            edges.append({"from": point, "to": successor, "successor_index": index,
                          "branch_condition": statement.args[0] if branch else None,
                          "branch_value": (index == 0) if branch else None})
        target = program.instructions[path[-1]]
        explanation.update({
            "kind": "syntactic_cfg_future_use", "branch_feasibility": "not_checked",
            "node_path": path, "edge_count": len(path) - 1, "steps": steps, "edges": edges,
            "target_use": {"node": target.id, "op": target.op, "span": target.span.as_dict(),
                           "instruction": target.text},
            "minimality": "minimum CFG edge count before a rebind; successor order breaks ties",
            "reason": "A syntactic use-before-rebind path keeps this reference live. It may be infeasible for concrete booleans and is not a continuation of an error trace.",
        })
    return failures
