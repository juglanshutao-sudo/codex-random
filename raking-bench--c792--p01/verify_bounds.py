"""Independent small-integer transportation-table enumeration for the V3 bounds."""
from itertools import combinations_with_replacement, product

from bounds import cell_bounds


def compositions(mass, categories):
    for labels in combinations_with_replacement(range(categories), mass):
        yield tuple(labels.count(i) for i in range(categories))


def verify(height, width, masks, total=4):
    feasible = impossible = endpoints = 0
    for mask in masks:
        k = height*width
        supported = [i for i in range(k) if mask & (1 << i)]
        pattern = [[int(i*width+j in supported) for j in range(width)] for i in range(height)]
        extrema = {}
        for placements in combinations_with_replacement(supported, total):
            counts = tuple(placements.count(i) for i in range(k))
            rows = tuple(sum(counts[i*width:(i+1)*width]) for i in range(height))
            cols = tuple(sum(counts[j::width]) for j in range(width))
            lo, hi = extrema.setdefault((rows,cols), ([total]*k,[0]*k))
            for i, n in enumerate(counts):
                lo[i] = min(lo[i],n)
                hi[i] = max(hi[i],n)
        for rows, cols in product(compositions(total,height),compositions(total,width)):
            actual = cell_bounds(pattern, rows, cols)
            if (rows,cols) in extrema:
                feasible += 1
                assert actual["status"] == "feasible"
                for name, expected in zip(("minimum","maximum"),extrema[rows,cols]):
                    assert [int(v) for row in actual[name] for v in row] == expected
                    endpoints += k
            else:
                impossible += 1
                assert actual["status"] == "infeasible"
                cut = actual["cut"]
                wanted = sum(rows[i] for i in cut["rows"])
                reachable = [j for j in range(width) if any(pattern[i][j] for i in cut["rows"])]
                available = sum(cols[j] for j in reachable)
                assert reachable == cut["reachable_columns"] and wanted-available == int(cut["deficit"]) > 0
    print(f"{height}x{width}: {len(masks)} support masks, {feasible} feasible, {impossible} impossible,"
          f" {endpoints} attained endpoints checked")


if __name__ == "__main__":
    verify(2,3,range(64))
    verify(3,3,[0,1,7,15,51,73,79,85,143,170,213,257,310,325,341,365,431,471,510,511])
