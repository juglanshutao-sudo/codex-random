"""Independent small-input scalar/all-permutation reference and puzzle workbook check."""
import itertools
import json
from pathlib import Path
import ward


def wrong(row, layers):
    row = list(row)
    for layer in layers:
        before = list(row)
        for i,j in layer:
            row[i],row[j] = min(before[i],before[j]),max(before[i],before[j])
    return row != sorted(row)


def main():
    reports=[]
    for source in sorted(Path("examples").glob("*.json")):
        p=ward.puzzle(source)
        n=p["wires"]
        answer=ward.solve(p)
        candidates=[{}]+answer["minimum_choices"]
        comparisons=[]
        for changes in candidates:
            layers=ward.materialize(p,changes)
            binary=sum(wrong(row,layers) for row in itertools.product((0,1),repeat=n))
            permutations=sum(wrong(row,layers) for row in itertools.permutations(range(n)))
            assert binary==ward.inspect(n,layers)["failed"]
            assert (permutations==0)==(binary==0)
            comparisons.append({"changes":changes,"wrong_binary":binary,"wrong_permutations":permutations})
        reports.append({"puzzle":source.name,"candidates":answer,"checked":comparisons})
    assert [r["candidates"]["solutions"] for r in reports]==[1,2,2,0]
    print(json.dumps(reports,indent=2))
if __name__=="__main__":
    main()
