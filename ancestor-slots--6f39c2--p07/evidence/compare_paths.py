"""Compare exact ordinal selection against independent full path enumeration."""
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ancestor_slots import numbered_route
from ged_reader import read


def dataset(depth):
    lines = ["0 HEAD", "1 GEDC", "2 VERS 7.0"]
    rows = [["R"]] + [[f"A{i}", f"B{i}"] for i in range(1,depth+1)]
    for i, row in enumerate(rows):
        for person in row:
            lines.extend((f"0 @{person}@ INDI", f"1 NAME {person}"))
            if i < depth:
                lines.extend((f"1 FAMC @F{i}@", "2 PEDI BIRTH"))
            if i:
                lines.append(f"1 FAMS @F{i-1}@")
    for i, row in enumerate(rows[:-1]):
        lines.extend((f"0 @F{i}@ FAM", f"1 HUSB @A{i+1}@", f"1 WIFE @B{i+1}@"))
        for child in row:
            lines.append(f"1 CHIL @{child}@")
    return ("\n".join(lines) + "\n0 TRLR\n").encode()


def enumerate_to(depth, target):
    # Direct DFS over the hand-defined two-parent pedigree, independent of the query code.
    routes = []
    def walk(prefix):
        generation = len(prefix)
        if generation == depth:
            if prefix[-1] == target:
                routes.append(prefix)
            return
        for side in ("A", "B"):
            walk((*prefix, f"@{side}{generation+1}@"))
    walk(())
    return routes


def compare():
    rows = []
    for depth in (4, 8, 12, 16, 80):
        tree = read(dataset(depth))
        target = f"@A{depth}@"
        total = 2**(depth-1)
        ordinals = sorted({1, max(1,total//3), total//2+1, total})
        raw = {"generation": depth, "target": target, "expected_routes": total, "ordinals": ordinals}
        if depth <= 16:
            start = perf_counter()
            routes = enumerate_to(depth, target)
            raw.update(enumerated=len(routes), enumerate_ms=round((perf_counter()-start)*1000,3))
            assert len(routes) == total
        start = perf_counter()
        for ordinal in ordinals:
            item = numbered_route(tree,"@R@",target,depth,ordinal,"birth")
            got = tuple(step["parent"] for step in item["path"])
            # The leading depth-1 choices are the zero-based ordinal as binary A/B.
            choices = format(ordinal-1, f"0{depth-1}b")
            expected = tuple(f"@{'AB'[int(bit)]}{i}@" for i, bit in enumerate(choices,1)) + (target,)
            assert item["total"] == total and got == expected
            if depth <= 16:
                assert got == routes[ordinal-1]
        raw.update(four_queries_ms=round((perf_counter()-start)*1000,3), exact=True)
        rows.append(raw)
    return rows


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2))
