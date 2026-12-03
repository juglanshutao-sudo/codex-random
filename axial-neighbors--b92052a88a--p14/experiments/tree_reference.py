"""Slow tree oracle. Each list is an axis; nested lists are lateral axes."""
from dataclasses import dataclass, field


@dataclass
class Axis:
    parent: object = None
    attachment: int = 0
    entries: list = field(default_factory=list)


def neighbors(word, ignore):
    root = current = Axis()
    positions = {}
    for offset, char in enumerate(word):
        if char == "[":
            child = Axis(current, len(current.entries))
            current.entries.append(child)
            current = child
        elif char == "]":
            current = current.parent
        else:
            positions[offset] = current, len(current.entries)
            current.entries.append(offset)

    def visible(items):
        return next((i for i in items if isinstance(i, int) and word[i] not in ignore), None)

    result = {}
    for offset, (axis, slot) in positions.items():
        right = visible(axis.entries[slot+1:])
        left = visible(reversed(axis.entries[:slot]))
        while left is None and axis.parent is not None:
            slot, axis = axis.attachment, axis.parent
            left = visible(reversed(axis.entries[:slot]))
        result[offset] = (left, right)
    return result


def apply(word, adj, rules):
    parts = []
    for i, char in enumerate(word):
        left, right = adj.get(i, (None, None))
        for rule in rules:
            if char != rule["from"]:
                continue
            if "left" in rule and (left is None or word[left] != rule["left"]):
                continue
            if "right" in rule and (right is None or word[right] != rule["right"]):
                continue
            parts.append(rule["to"])
            break
        else:
            parts.append(char)
    return "".join(parts)
