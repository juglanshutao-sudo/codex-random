"""Three paper predictions for the dispatch kernel, before integration."""
from itertools import product

signatures = {"catalogued": (0, 1), "archival": (1, 0)}
for precedence in ((0, 1), (1, 0)):
    ranked = sorted(signatures, key=lambda name: tuple(signatures[name][i] for i in precedence))
    expected = ["catalogued", "archival"] if precedence[0] == 0 else ["archival", "catalogued"]
    assert ranked == expected
    print("precedence", precedence, "=>", " > ".join(ranked))

for outer_next, inner_next in product((False, True), repeat=2):
    markers = ["outer"]
    if outer_next:
        markers.append("inner")
        if inner_next:
            markers.extend(["before:child", "before:base", "primary", "after:base", "after:child"])
    assert ("primary" in markers) == (outer_next and inner_next)
    print("around next", outer_next, inner_next, "=>", " ".join(markers))
