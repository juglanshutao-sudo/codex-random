"""Direct probe of extraction and greedy versus exhaustive selection on the fixtures."""
import itertools
import json
from fontTools.ttLib import TTFont
from make_fixtures import ROOT, generate


def main():
    generate()
    sets = {}
    rows = []
    for path in sorted(ROOT.glob("*.ttf")):
        with TTFont(path) as font:
            cmap = font.getBestCmap() or {}
            actual = {c for c, name in cmap.items() if font.getGlyphID(name) != 0}
            sets[path.stem] = actual
            rows.append({"id": path.stem, "formats": sorted({t.format for t in font["cmap"].tables}),
                         "positive_scalars": [f"U+{c:04X}" for c in sorted(actual)]})
    target = set(map(ord, "abcdef!"))
    names = ["A", "B", "C"]
    reachable = target & set.union(*(sets[n] for n in names))
    pending, greedy = set(reachable), []
    while pending:
        best = min(names, key=lambda n: (-len(sets[n] & pending), n))
        pending -= sets[best]
        greedy.append(best)
    all_covers = [s for size in range(1, 4) for s in itertools.combinations(names, size)
                  if reachable <= set.union(*(sets[n] for n in s))]
    assert greedy == ["A", "B", "C"] and all_covers[0] == ("B", "C")
    assert sets["Conflict"] == {66, 0x1F642} and sets["Legacy"] == set()
    assert sets["Edge"] == {32, 0x65, 0x301, 0x1F642}
    print(json.dumps({"fonts": rows, "greedy": greedy, "enumerated_feasible_subsets": all_covers,
                      "unresolved": [f"U+{c:04X}" for c in sorted(target-reachable)]}, indent=2))


if __name__ == "__main__":
    main()
