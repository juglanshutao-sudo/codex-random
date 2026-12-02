"""V0. Probe the first erase after wrapping around two sectors."""
from journal import Geometry, Nor, plan, recover


def probe(adapter):
    g = Geometry(2, 2, 2, 4)
    media = Nor(g)
    for payload in ("A", "B", "C"):
        for op in plan(media, payload, adapter):
            media.apply(op)
    before = recover(media)
    after = [(3, "C"), (4, "D")]
    cuts = violations = 0
    first = None
    for op in plan(media, "D", adapter):
        for prefix in range(1, len(op.data) + 1):
            cut = Nor(g, media.data)
            cut.apply(op, prefix)
            observed = recover(cut)
            cuts += 1
            if observed not in (before, after):
                violations += 1
                if first is None:
                    first = (op.label, prefix, observed)
        media.apply(op)
    print(f"{adapter} prior={before} next={after} byte_cuts={cuts} violations={violations} first={first}")


if __name__ == "__main__":
    for policy in ("commit-last", "publish-first"):
        probe(policy)
