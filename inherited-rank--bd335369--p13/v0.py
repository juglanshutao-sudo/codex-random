"""Small hand-constructed wait graph probe, before implementing a scheduler."""
def propagate(base, edges):
    rank = base.copy()
    while True:
        previous = rank.copy()
        for donor, holder in edges:
            rank[holder] = max(rank[holder], previous[donor])
        if previous == rank:
            return rank

base = {"L": 1, "M": 5, "H": 9, "S": 6}
for label, edges, expected in [
    ("nested", [("M", "L"), ("H", "M")], (9, 9)),
    ("handoff A", [("H", "M")], (1, 9)),
    ("handoff B", [], (1, 5)),
    ("two donors", [("S", "L"), ("H", "L")], (9, 5)),
    ("one lock retained", [("S", "L")], (6, 5)),
]:
    actual = propagate(base, edges)
    assert (actual["L"], actual["M"]) == expected
    print(label, edges, "=>", actual)
