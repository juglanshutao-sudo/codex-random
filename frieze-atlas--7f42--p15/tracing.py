"""Give two independently checkable readings of a labelled chord."""

from collections import defaultdict, deque
from frieze import Invalid


def trace(doc, start, end):
    labels = doc["vertices"]
    for label in (start, end):
        if label not in labels:
            raise Invalid("trace_endpoint", "Choose an original vertex label.", label=label, vertices=labels)
    n = len(labels)
    i = (labels.index(start)+1) % n
    d = (labels.index(end)-labels.index(start)) % n
    value = doc["rows"][d][i]
    opposite_i = (labels.index(end)+1) % n
    lines = [f"{start} → {end}   |   chord value {value}",
             f"Forward  F[{d},{i}] = {value}",
             f"Reverse  F[{n-d},{opposite_i}] = {doc['rows'][n-d][opposite_i]}",
             "", "Triangle additions"]
    # The fan at start labels all its neighbours 1. Cross its boundary
    # and proceed through the remaining triangles by addition.
    proof = doc["certificate"]
    faces = [proof["base"], *proof["ears"]]
    at = defaultdict(list)
    for face in faces:
        for v in face:
            at[v].append(face)
    incident = {v for face in at[start] for v in face if v != start}
    values = {v: 1 for v in labels if v in incident}
    values[start] = 0
    pending = deque(v for v in labels if v in values)
    parents = {}
    while end not in values and pending:
        for face in at[pending.popleft()]:
            unknown = [v for v in face if v not in values]
            if len(unknown) == 1:
                tip, = unknown
                a, b = (v for v in face if v != tip)
                values[tip] = values[a] + values[b]
                parents[tip] = (a, b)
                pending.append(tip)
    if values.get(end) != value:
        raise Invalid("trace_disagreement", "Triangle additions disagree with the stored chord.",
                      start=start, end=end, geometric=values.get(end), stored=value)
    needed = set()

    def dependencies(tip):
        if tip in needed:
            return
        if tip in parents:
            for other in parents[tip]:
                dependencies(other)
        needed.add(tip)

    dependencies(end)
    lines.append(f"Root {start} = 0")
    for tip, amount in values.items():
        if tip not in needed or tip == start:
            continue
        if tip not in parents:
            lines.append(f"Edge {start} — {tip} gives {tip} = 1")
        else:
            a, b = parents[tip]
            lines.append(f"Triangle {a} · {b} · {tip}:  {tip} = {a} + {b} = "
                         f"{values[a]} + {values[b]} = {amount}")
    if d >= 3:
        rows = doc["rows"]
        j = (i+1) % n
        left, right = rows[d-1][i], rows[d-1][j]
        top = rows[d-2][j]
        lines.extend(["", f"Diamond at row {d-1}, column {i}",
                      f"({left} × {right} − 1) / {top} = {value}"])
    return "\n".join(lines)+"\n"
