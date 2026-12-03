"""Independent exponential reference over raw JSON. No interpreter imports."""
from itertools import product


def group_ids(node):
    if node["op"] == "group":
        yield node["id"]
    for child in node.get("items", []):
        yield from group_ids(child)
    if "doc" in node:
        yield from group_ids(node["doc"])


class Illegal(Exception):
    pass


def realize(root, choices):
    lines = [""]
    events = []

    def write(node, margin=0, parent_flat=False):
        op = node["op"]
        if op == "group":
            flat = choices[node["id"]]
            if parent_flat and not flat:
                raise Illegal()
            events.append((node["id"], flat, parent_flat, len(lines), len(lines[-1]) + 1))
            write(node["doc"], margin, flat)
        elif op == "concat":
            for child in node["items"]:
                write(child, margin, parent_flat)
        elif op == "nest":
            write(node["doc"], margin + node["by"], parent_flat)
        elif op == "text":
            lines[-1] += node["s"]
        elif op == "hardline" and parent_flat:
            raise Illegal()
        elif parent_flat:
            lines[-1] += " " if op == "line" else ""
        else:
            lines.append(" " * margin)
    write(root)
    return lines, events


def enumerate_layouts(root):
    ids = list(group_ids(root))
    variants = []
    for bits in product([True, False], repeat=len(ids)):
        try:
            variants.append(realize(root, dict(zip(ids, bits))))
        except Illegal:
            pass
    return variants


def select(variants, width):
    """For each free group, ask whether any legal flat choice fits its first line."""
    survivors = variants
    for i in range(len(variants[0][1])):
        if survivors[0][1][i][2]:
            continue
        fit = any(events[i][1] and len(lines[events[i][3] - 1]) <= width
                  for lines, events in survivors)
        survivors = [(lines, events) for lines, events in survivors if events[i][1] == fit]
    assert len(survivors) == 1
    lines, events = survivors[0]
    return "\n".join(lines), events
