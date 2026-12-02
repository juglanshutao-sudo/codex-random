"""Check every component certificate directly against a JSON graph."""
import argparse

from graphio import components, graph, read_json


def check_peo(adj, order):
    """Insert vertices backwards. Existing suffix neighborhoods are already cliques."""
    active = set()
    newest_neighbor = {}
    for v in reversed(order):
        parent = newest_neighbor.pop(v, None)
        if parent is not None:
            # The other active neighbors of v all follow parent in the order.
            # If they touch parent, the already-checked clique at parent contains them.
            missing = (adj[v] & active) - adj[parent]
            missing.discard(parent)
            if missing:
                raise ValueError(f"removing {v!r} leaves nonadjacent neighbors {parent!r}, {min(missing)!r}")
        for u in adj[v] - active:
            newest_neighbor[u] = v
        active.add(v)


def verify(adj, proof):
    if not isinstance(proof, dict) or set(proof) != {"format", "chordal", "components"}:
        raise ValueError("expected format, chordal and components")
    if proof["format"] != "chordless-atlas/1" or type(proof["chordal"]) is not bool:
        raise ValueError("invalid certificate version or verdict")
    entries = proof["components"]
    groups = list(components(adj, adj))
    if not isinstance(entries, list) or len(entries) != len(groups):
        raise ValueError("one certificate per component required")
    lookup = {v: i for i, group in enumerate(groups) for v in group}
    seen = set()
    holes = 0
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"kind", "vertices"}:
            raise ValueError("component requires kind and vertices")
        kind, seq = entry["kind"], entry["vertices"]
        if not isinstance(seq, list) or not seq or any(not isinstance(v, str) or v not in adj for v in seq):
            raise ValueError("expected nonempty array of known vertices")
        members = set(seq)
        if len(seq) != len(members):
            raise ValueError("repeated vertex in certificate")
        index = lookup[seq[0]]
        if index in seen or not members <= groups[index]:
            raise ValueError("duplicate component or vertices from multiple components")
        seen.add(index)
        if kind == "peo":
            if members != groups[index]:
                raise ValueError("ordering omits part of the component")
            check_peo(adj, seq)
        elif kind == "hole":
            if len(seq) < 4:
                raise ValueError("hole requires at least four vertices")
            for i, v in enumerate(seq):
                expected = {seq[i-1], seq[(i+1) % len(seq)]}
                actual = adj[v] & members
                if actual != expected:
                    raise ValueError(f"cycle neighbors of {v!r}: expected {sorted(expected)!r}, got {sorted(actual)!r}")
            holes += 1
        else:
            raise ValueError(f"unknown certificate kind {kind!r}")
    if proof["chordal"] != (holes == 0):
        raise ValueError("global verdict contradicts the component certificates")
    return holes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph")
    parser.add_argument("proof")
    args = parser.parse_args()
    try:
        if args.graph == args.proof == "-":
            raise ValueError("only one input may use stdin")
        adj = graph(read_json(args.graph))
        cert = read_json(args.proof)
        holes = verify(adj, cert)
        print(f"valid: {len(cert['components'])} components, {holes} with an induced cycle, chordal={str(not holes).lower()}")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"verify: {exc}\n")


if __name__ == "__main__":
    main()
