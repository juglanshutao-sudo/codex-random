"""Direct scalar truth table for the selector stem versus its individual paths."""
from itertools import product


def mux(s, a, b, site):
    selected = 0 if site == "s/0" else s
    left = 0 if site == "left/0" else selected & a
    right = 0 if site == "right/0" else (1 - selected) & b
    return left | right


if __name__ == "__main__":
    assignments = list(product((0, 1), repeat=3))
    rows = {site: "".join(str(mux(*v, site)) for v in assignments)
            for site in ("healthy", "s/0", "left/0", "right/0")}
    for site, signature in rows.items():
        print(f"{site:9} {signature}")
    assert len({r[0] for r in rows.values()}) == 1
    assert len(set(rows.values())) == 4
