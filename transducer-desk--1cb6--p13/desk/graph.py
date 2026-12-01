"""Graphviz export using generated node IDs and literal-safe labels."""
from collections import defaultdict
from .language import quote


def dot(machine) -> str:
    ids = {state: f"n{i}" for i, state in enumerate(machine.arcs)}
    lines = [
        "digraph machine {",
        '  graph [rankdir=LR, bgcolor="#faf8f2", pad=0.35, nodesep=0.55, ranksep=1, labelloc=t, fontname="sans-serif", fontsize=17];',
        '  node [shape=rect, style="rounded,filled", fontname="sans-serif", fillcolor="#e5f0ea", color="#285745", margin="0.18,0.12"];',
        '  edge [fontname="sans-serif", fontsize=11, color="#475953", fontcolor="#203a31", arrowsize=0.7];',
        f'  label={quote(machine.name + "    ·    input / output")};',
        '  entry [label="", shape=point, color="#285745"];',
        f"  entry -> {ids[machine.start]};",
    ]
    for state, row in machine.arcs.items():
        label = state
        if state in machine.finals:
            label += "\nEOF / " + quote(machine.finals[state])
        lines.append(f"  {ids[state]} [label={quote(label)}];")
        grouped = defaultdict(list)
        for char, arc in sorted(row.items()):
            grouped[arc.target].append(f"{quote(char)} / {quote(arc.output)}")
        for target, labels in grouped.items():
            labels = "\n".join(labels)
            lines.append(f"  {ids[state]} -> {ids[target]} [label={quote(labels)}];")
    return "\n".join([*lines, "}"]) + "\n"
