"""Index the exact physical actions of an audited straight-line program."""
from decimal import Decimal
from core import inverse, require, then


def decimal_text(n):
    # Decimal's exact integer conversion also covers >4300-digit Python integers.
    return str(Decimal(n))


def read_offset(text):
    # With at most 24000 nodes, even a doubling at every node and 32 roots
    # gives fewer than 7300 decimal digits. Bound the parser independently.
    require(1 <= len(text) <= 7300 and text.isascii() and text.isdigit(),
            "offset must be an unsigned decimal of at most 7300 digits")
    return int(Decimal(text))


def word_lengths(nodes):
    lengths = []
    for op, *args in nodes:
        if op == "move":
            length = 1
        elif op == "then":
            length = lengths[args[0]] + lengths[args[1]]
        elif op == "inv":
            length = lengths[args[0]]
        else:
            length = 0
        lengths.append(length)
    return lengths


def descend(stack, node, rev):
    op, *args = node
    if op == "inv":
        stack.append((args[0], not rev))
    else:
        # For (ab)^-1 the execution order is b^-1 then a^-1.
        for child in (args if rev else reversed(args)):
            stack.append((child, rev))


def page(points, nodes, values, roots, target, offset, limit, budget):
    lengths = word_lengths(nodes)
    total = sum(lengths[root] for root in roots)
    start = min(offset, total)
    remaining = start
    stack = [(root, False) for root in reversed(roots)]
    state = tuple(range(len(points)))

    # Skip a whole subtree by its length AND apply its audited permutation.
    # Only one partially skipped subtree per depth needs to be opened.
    while remaining:
        i, rev = stack.pop()
        if lengths[i] <= remaining:
            state = then(state, inverse(values[i]) if rev else values[i])
            remaining -= lengths[i]
        else:
            descend(stack, nodes[i], rev)

    start_images = [points[i] for i in state]
    steps = []
    wanted = min(total - start, limit)
    while len(steps) < wanted and budget.left:
        budget.tick()
        i, rev = stack.pop()
        if not lengths[i]:
            continue
        if nodes[i][0] == "move":
            state = then(state, inverse(values[i]) if rev else values[i])
            steps.append({"move": nodes[i][1], "direction": -1 if rev else 1,
                          "images": [points[j] for j in state]})
        else:
            descend(stack, nodes[i], rev)
    cursor = start + len(steps)
    if cursor == total:
        require(state == target, "expanded playback misses target")
        stop = "end"
    elif len(steps) == limit:
        stop = "step_limit"
    else:
        stop = "display_budget"
    return {"word_length": decimal_text(total), "page_start": decimal_text(start),
            "start_images": start_images, "steps": steps, "next_offset": decimal_text(cursor),
            "playback_complete": stop == "end", "playback_stop": stop}
