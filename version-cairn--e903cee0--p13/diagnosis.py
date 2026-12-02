"""Produce and independently replay a deduction from unconditional requirements."""
from collections import deque


def compact(steps, clash):
    """Keep only ancestors of the contradiction and renumber their references."""
    needed = set()
    todo = list(clash["via"])
    while todo:
        ref = todo.pop()
        if "step" in ref and ref["step"] not in needed:
            i = ref["step"]
            needed.add(i)
            todo.extend(steps[i]["via"])
    order = sorted(needed)
    positions = {old: new for new, old in enumerate(order)}

    def remap(row):
        refs = [dict(ref, step=positions[ref["step"]]) if "step" in ref else ref
                for ref in row["via"]]
        return dict(row, via=refs)

    return {"mode": "forced", "steps": [remap(steps[i]) for i in order], "clash": remap(clash)}


def derive(index, roots, core):
    pending = deque((roots[i], {"root": i}) for i in core)
    domains, origins = {}, {}
    steps = []
    while pending:
        edge, ref = pending.popleft()
        name, allowed = edge["package"], edge["allow"]
        prior = domains.get(name)
        labels = tuple(index.get(name, ())) if prior is None else prior
        remaining = labels if allowed == "*" else tuple(v for v in labels if v in allowed)
        if prior is not None and remaining == prior:
            continue
        domains[name] = remaining
        via = origins.setdefault(name, [])
        via.append(ref)
        if not remaining:
            return compact(steps, {"package": name, "via": via})
        if len(remaining) == 1:
            version = remaining[0]
            step = len(steps)
            steps.append({"package": name, "label": version, "via": via.copy()})
            pending.extend((child, {"step": step, "edge": i})
                           for i, child in enumerate(index[name][version]))
    return {"mode": "search"}


def check_deduction(index, roots, core, diagnosis):
    """Return true for a checked contradiction; false for an explicit search fallback.

    Each cited root is a premise. Each edge from an already proven release is
    also a premise. Independently intersect only the cited premises at a step.
    """
    def require(condition, message):
        if not condition:
            raise ValueError("diagnosis: " + message)

    require(isinstance(diagnosis, dict), "expected an object")
    if diagnosis == {"mode": "search"}:
        return False
    require(set(diagnosis) == {"mode", "steps", "clash"} and diagnosis["mode"] == "forced"
            and isinstance(diagnosis["steps"], list), "unknown proof format")
    proven = []
    core_set = set(core)

    def candidates(row, expected_keys):
        require(isinstance(row, dict) and set(row) == expected_keys, "invalid deduction fields")
        name, refs = row["package"], row["via"]
        require(isinstance(name, str) and isinstance(refs, list) and refs, "expected named package and premises")
        labels = list(index.get(name, ()))
        for ref in refs:
            require(isinstance(ref, dict), "invalid premise")
            if set(ref) == {"root"}:
                i = ref["root"]
                require(type(i) is int and i in core_set, "premise outside the root core")
                edge = roots[i]
            else:
                require(set(ref) == {"step", "edge"}, "unknown premise format")
                i, j = ref["step"], ref["edge"]
                require(type(i) is int and 0 <= i < len(proven), "premise must cite an earlier step")
                parent, version = proven[i]
                edges = index[parent][version]
                require(type(j) is int and 0 <= j < len(edges), "unknown dependency edge")
                edge = edges[j]
            require(edge["package"] == name, "premise constrains a different component")
            if edge["allow"] != "*":
                labels = [v for v in labels if v in edge["allow"]]
        return labels

    for row in diagnosis["steps"]:
        labels = candidates(row, {"package", "label", "via"})
        require(labels == [row["label"]], "premises do not force the stated label")
        proven.append((row["package"], row["label"]))
    require(not candidates(diagnosis["clash"], {"package", "via"}), "clash still allows a label")
    return True


def describe(index, roots, core, diagnosis):
    lines = ["Conflicting requests " + ", ".join(f"root[{i}]" for i in core)]
    if diagnosis is None or diagnosis["mode"] == "search":
        lines.append("Unsatisfiability verified by search. A forced dependency path is unavailable.")
        return lines

    steps = diagnosis["steps"]

    def premise(ref):
        if "root" in ref:
            i = ref["root"]
            return f"root[{i}] allows {roots[i]['allow']!r}"
        step = steps[ref["step"]]
        name, version = step["package"], step["label"]
        allowed = index[name][version][ref["edge"]]["allow"]
        return f"{name!r} at {version!r} requires {allowed!r}"

    for row in steps:
        sources = " and ".join(premise(ref) for ref in row["via"])
        lines.append(f"{row['package']!r} is forced to {row['label']!r} because {sources}.")
    clash = diagnosis["clash"]
    sources = " and ".join(premise(ref) for ref in clash["via"])
    lines.append(f"No release of {clash['package']!r} satisfies these requirements together: {sources}.")
    return lines
