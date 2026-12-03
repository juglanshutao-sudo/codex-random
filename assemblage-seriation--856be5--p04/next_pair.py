"""Choose a dating comparison by its worst surviving optimal-order count."""
import argparse
import csv
from itertools import combinations
import json
from pathlib import Path
from model import Matrix, exact


def recommend(matrix, known):
    for a,b in known:
        if a == b or not {a,b} <= matrix.rows.keys():
            raise ValueError("each --before needs two distinct IDs present in the matrix")
    minimum, classes = exact(matrix)
    orders = [s for axis in classes for s in (axis,axis[::-1])]
    possible=[]
    for s in orders:
        rank={x:i for i,x in enumerate(s)}
        if all(rank[a]<rank[b] for a,b in known):
            possible.append(rank)
    if not possible:
        return dict(status='inconsistent_with_all_optima',minimum_gaps=minimum,survivors=0)
    choices=[]
    for a,b in combinations(sorted(matrix.rows),2):
        ab=sum(rank[a]<rank[b] for rank in possible)
        ba=len(possible)-ab
        if ab and ba:
            choices.append(dict(pair=[a,b],a_before_b=ab,b_before_a=ba,worst_remaining=max(ab,ba)))
    choices.sort(key=lambda x:(x['worst_remaining'],x['pair']))
    return dict(status='unique' if len(possible)==1 else 'ambiguous',minimum_gaps=minimum,
                survivors=len(possible),best=choices[0] if choices else None,alternatives=choices)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('matrix',type=Path)
    p.add_argument('--before',action='append',nargs=2,default=[])
    a=p.parse_args()
    try:
        print(json.dumps(recommend(Matrix.read(a.matrix),a.before),indent=2))
    except (ValueError,OSError,csv.Error) as exc:
        p.error(str(exc))
