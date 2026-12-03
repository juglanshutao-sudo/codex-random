"""V1 scanner retained for exact witness comparisons and performance experiments."""
from layout import expand, flat_text


def probe(body, indent, pending, used, width):
    """Scan a flattened body followed by the still-pending command sequence."""
    if used > width:
        return dict(fits=False, reason="already_overfull", column=used + 1, scope="prefix")
    for scope, roots in (("group", [(body, indent, True)]), ("suffix", reversed(pending))):
        for root in roots:
            scan = [root]
            while scan:
                node, pad, flat = scan.pop()
                if node.op in {"concat", "nest", "group"}:
                    expand(scan, node, pad, flat)
                elif node.op == "hardline" or (not flat and node.op in {"line", "softline"}):
                    forced = node.op == "hardline" and flat
                    return dict(fits=not forced, reason="hardline" if forced else "newline",
                                source=node.source, scope=scope, column=used + 1)
                else:
                    size = len(flat_text(node))
                    if used + size > width:
                        return dict(fits=False, reason="overflow", source=node.source, scope=scope,
                                    column=width + 1, token_offset=width - used, token_start=used + 1)
                    used += size
    return dict(fits=True, reason="end", column=used + 1)


def scan_group(node, indent, pending, used, width):
    return probe(node.children[0], indent, pending, used, width)
