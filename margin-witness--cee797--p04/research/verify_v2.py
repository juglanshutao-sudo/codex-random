"""Verify multi-stage reachability using enumerated individual participation subsets."""
import json
import sys
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from margin_witness import District, analyze


def choices(n, a, y):
    return [sum(i < a for i in seats) for seats in combinations(range(n), y)]


def population_oracle(districts):
    n, a, y = map(sum, zip(*districts))
    choices_by_area = [choices(*row) for row in districts]
    xs = [sum(v) for v in product(*choices_by_area)]
    return {Fraction(x, a) - Fraction(y-x, n-a) for x in xs}, len(xs)


def slope_oracle(districts, weights):
    points = [(Fraction(a,n), Fraction(y,n), w) for (n,a,y),w in zip(districts,weights)]
    terms = [(w*v*(x-z)*(y-t), w*v*(x-z)**2)
             for (x,y,w),(z,t,v) in combinations(points,2)]
    numerator = sum(i for i,j in terms)
    denominator = sum(j for i,j in terms)
    return numerator/denominator if denominator else None


def check_table(witness, rows, expected):
    a, b, x, z = 0, 0, 0, 0
    assert len(witness) == len(rows)
    for cells,(n,aa,y) in zip(witness, rows):
        ay,an,by,bn = (cells[k] for k in ('A_yes','A_no','B_yes','B_no'))
        assert min(ay,an,by,bn) >= 0 and all(isinstance(t,int) for t in (ay,an,by,bn))
        assert (ay+an+by+bn,ay+an,ay+by) == (n,aa,y)
        a += aa
        b += n-aa
        x += ay
        z += by
    assert Fraction(x,a) - Fraction(z,b) == expected


def run():
    cases = dict(
        three_fine=[(3,1,1),(5,1,3),(10,3,9)],
        three_AB=[(8,2,4),(10,3,9)],
        three_pool=[(18,5,13)],
        four_fine=[(3,1,0),(7,6,5),(4,4,3),(2,0,2)],
        four_first_two=[(10,7,5),(4,4,3),(2,0,2)])
    output = {}
    for case,rows in cases.items():
        actual,count = population_oracle(rows)
        sorted_values = sorted(actual)
        tests = {-2,0,2,*actual}
        tests.update((x+y)/2 for x,y in zip(sorted_values, sorted_values[1:]))
        districts = [District(str(i),*r) for i,r in enumerate(rows)]
        for value in sorted(tests):
            r = analyze(districts,weights=True,target=Fraction(value))
            q = r['target']
            assert q['attainable'] == (value in actual)
            if q['attainable']:
                check_table(q['witness'],rows,value)
            else:
                assert q['at_or_below'] == max((v for v in actual if v<=value),default=None)
                assert q['at_or_above'] == min((v for v in actual if v>=value),default=None)
        models = {}
        for field,weights in [('regression',[1]*len(rows)),
                              ('population_regression',[row[0] for row in rows])]:
            slope = slope_oracle(rows,weights)
            assert r[field]['slope'] == slope
            if slope is not None:
                assert r[field]['attainable'] == (slope in actual)
                assert r[field]['inside_bounds'] == (min(actual) <= slope <= max(actual))
            models[field] = slope
        output[case] = dict(individual_assignments=count,
                            values=sorted_values,query_checks=len(tests),**models)
    rev = [(n,n-a,y) for n,a,y in cases['four_first_two']]
    rev_vals,_ = population_oracle(rev)
    assert rev_vals == {-v for v in output['four_first_two']['values']}
    assert slope_oracle(rev,[n for n,a,y in rev]) == -output['four_first_two']['population_regression']
    print(json.dumps(output,indent=2,default=str))


if __name__ == '__main__':
    run()
