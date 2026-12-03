"""Independently choose unlabeled blocks, enumerate integer cells, and verify both decisions."""
import csv
import sys
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from margin_witness import District, load_margins, plan
from verify_v2 import check_table


def partitions_by_subsets(ids, k):
    if k == 1:
        yield (tuple(ids),)
        return
    first, *others = ids
    for block_size in range(1, len(ids)-k+2):
        for tail in combinations(others, block_size-1):
            block = (first, *tail)
            rest = [i for i in others if i not in tail]
            for children in partitions_by_subsets(rest, k-1):
                yield (block,*children)


@lru_cache(None)
def feasible_x(n,a,y):
    # Independently enumerate A and B participant counts by their own group capacities.
    return {u for u,v in product(range(a+1),range(n-a+1)) if u+v == y}


def independent(rows):
    n,a,y = map(sum,zip(*rows))
    xs = {0}
    for row in rows:
        xs = {old+add for old in xs for add in feasible_x(*row)}
    return {Fraction(x,a)-Fraction(y-x,n-a) for x in xs}


def signs(values):
    return tuple(label for label,op in [('negative',lambda v:v<0),('zero',lambda v:v==0),
                                        ('positive',lambda v:v>0)] if any(map(op,values)))


def label_sequence(blocks,n):
    return tuple(next(j for j,g in enumerate(blocks) if i in g) for i in range(n))


def verify(data, k, case='', writer=None, names=None):
    if names is None:
        names = [chr(65+i) for i in range(len(data))]
    ds = [District(name,*d) for name,d in zip(names,data)]
    n,a,y = map(sum,zip(*data))
    actual = plan(ds,k,target=Fraction(0))
    if a == 0 or a == n:
        assert actual['reason'] == ('empty_A' if a==0 else 'empty_B')
        return 0
    fine = independent(data)
    candidates = []
    for blocks in partitions_by_subsets(list(range(len(ds))),k):
        rows = [tuple(map(sum,zip(*(data[i] for i in g)))) for g in blocks]
        values = independent(rows)
        assert fine <= values
        sig = signs(values)
        labels = label_sequence(blocks,len(ds))
        candidates.append((labels,values,sig,rows))
        if writer:
            writer.writerow([case,k,'|'.join('+'.join(ds[i].name for i in g) for g in blocks),
                             str(min(values)),str(max(values)),len(values),','.join(sig)])
    assert actual['scanned_partitions'] == len(candidates)
    assert {tuple(row['signs']):row['partitions'] for row in actual['sign_counts']} == Counter(c[2] for c in candidates)
    for kind, decision in actual['choices'].items():
        valid = [c for c in candidates if kind=='narrowest' or c[2]==signs(fine)]
        if not valid:
            assert decision is None
            continue
        size = min(len(c[1]) for c in valid)
        optimal = [c for c in valid if len(c[1]) == size]
        assert decision['optimal_partitions']==len(optimal)
        labels, values, _, rows = min(optimal, key=lambda c:c[0])
        assert tuple(decision['grouping'][d.name] for d in ds) == tuple(f'G{i+1}' for i in labels)
        released = decision['released']
        c = released['contrast']
        assert values == {c['lower']+i*c['step'] for i in range(c['count'])}
        assert decision['width_increase']==max(values)-min(values)-(max(fine)-min(fine))
        check_table(released['lower_witness'],rows,min(values))
        check_table(released['upper_witness'],rows,max(values))
        q = released['target']
        assert q['attainable'] == (0 in values)
        if q['attainable']:
            check_table(q['witness'],rows,Fraction(0))
    return len(candidates)


def main():
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['example','K','blocks','min_gap','max_gap','count','signs'])
    for name in ('decision','skip_zero','weight_flip'):
        ds = load_margins(ROOT/f'examples/{name}.csv')
        ds.sort(key=lambda d:d.name)
        data = [(d.n,d.a,d.y) for d in ds]
        for k in range(1,len(ds)+1):
            verify(data,k,name,writer,[d.name for d in ds])
    small = [(2,a,y) for a,y in product(range(3),repeat=2)]
    cases = decisions = candidates = 0
    for rows in product(small, repeat=3):
        cases += 1
        for k in (1,2,3):
            candidates += verify(rows,k)
            decisions += 1
    print(f'Checked {cases} ordered three-district margins, {decisions} group-count requests, '
          f'{candidates} partitions with a defined contrast; all assertions passed.',file=sys.stderr)


if __name__ == '__main__':
    main()
