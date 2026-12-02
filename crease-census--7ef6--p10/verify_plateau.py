"""Exhaustive validation of the interval balance predicate using signed counts."""
from decimal import Decimal
import itertools
from census import analyze, read_document


def balanced(angles, signs):
    # Check every proper circular interval directly, without run extraction,
    # mountain-total domains, partial-state propagation, or solver helpers.
    n=len(angles)
    for i in range(n):
        for k in range(1,n):
            window=[angles[(i+j)%n] for j in range(k)]
            if len(set(window))!=1 or min(angles[i-1],angles[(i+k)%n])<=window[0]:
                continue
            excess=sum(1 if signs[(i+j)%n]=='M' else -1 for j in range(k+1))
            if abs(excess)!=(k+1)%2:
                return False
    return True


def run():
    complete=partial=0
    for angles in ([30,30,70,70,80,80],[30,30,30,60,120,90]):
        n=len(angles)
        full=[''.join(s) for s in itertools.product('MV',repeat=n)
              if abs(s.count('M')-s.count('V'))==2 and balanced(angles,s)]
        for i in range(n):
            rotated=angles[i:]+angles[:i]
            r=analyze(dict(sectors_deg=rotated),cap=128)
            assert set(r['candidates'])=={s[i:]+s[:i] for s in full}
            complete+=1
        for marks in itertools.product('MVU',repeat=n):
            expected={s for s in full if all(x=='U' or x==y for x,y in zip(marks,s))}
            r=analyze(dict(sectors_deg=angles,assignments=list(marks)),cap=128)
            assert r['complete'] and set(r['candidates'])==expected
            partial+=1
    print(f'V3 parity: {complete} rotations, {partial} partial fans; exact match with independent signed-interval enumeration.')
    tied=analyze(dict(sectors_deg=[60]*6),cap=128)
    assert len(tied['candidates'])==30 and not tied['vertices'][0]['minimum_plateaus']
    near=read_document('{"sectors_deg":[30,30.000000000000000000001,70,69.999999999999999999999,80,80]}')
    assert not analyze(near)['vertices'][0]['minimum_plateaus']
    assert analyze(near,tol=0)['vertices'][0]['opposite_pairs']==[[0,1],[3,4]]
    near_flank=dict(sectors_deg=[Decimal('40'),Decimal('40'),Decimal('40.0000001'),Decimal('40.0000001'),Decimal('99.9999999'),Decimal('99.9999999')])
    assert not analyze(near_flank)['vertices'][0]['minimum_plateaus']
    assert len(analyze(near_flank,tol=0)['vertices'][0]['minimum_plateaus'])==1
    # Exact drawing, unequal radii. Four consecutive 45-degree sectors wrap through ray 0.
    points=[[0,0],[2,0],[1,1],[0,3],[-2,0],[0,-2],[3,-3]]
    edges=[[0,i] for i in range(1,7)]+[[i,i%6+1] for i in range(1,7)]
    doc=dict(vertices_coords=points,edges_vertices=edges,edges_assignment=list('UUUUUUBBBBBB'))
    r=analyze(doc,cap=128)
    plate=r['vertices'][0]['minimum_plateaus']
    assert len(plate)==1 and plate[0]['edges']==[4,5,0,1,2] and plate[0]['mountain_totals']==[2,3]
    assert all(balanced([45,45,90,90,45,45],s[:6]) for s in r['candidates'])
    print('V3 equality: all-equal fan skipped; distinct decimals 1e-21 apart stay distinct; strict flank tolerance passed.')
    print('V3 FOLD: exact dot/determinant signatures identify wrapping 4-sector plateau across unequal ray lengths.')


if __name__=='__main__':
    run()
