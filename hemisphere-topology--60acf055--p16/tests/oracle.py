"""Exhaustive small-complex differential test, with a rational boundary-matrix oracle."""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from surface import analyze
from certificates import replay


def rank(rows):
    a = [[Fraction(v) for v in row] for row in rows]
    r = 0
    for j in range(len(a[0]) if a else 0):
        pivot = next((i for i in range(r,len(a)) if a[i][j]),None)
        if pivot is None:
            continue
        a[r],a[pivot] = a[pivot],a[r]
        for i in range(r+1,len(a)):
            if a[i][j]:
                scale = a[i][j]/a[r][j]
                a[i] = [x-scale*y for x,y in zip(a[i],a[r])]
        r += 1
    return r


def flood(groups):
    """Intersection-based merging with tiny sets only (slow independent reference)."""
    results = []
    for current in groups:
        current = set(current)
        disjoint = []
        for earlier in results:
            if current & earlier:
                current |= earlier
            else:
                disjoint.append(earlier)
        results = disjoint + [current]
    return results


def reference(faces):
    vertices = set().union(*map(set,faces))
    # Use the ordered triangle list to evaluate skew edge coefficients independently.
    coeffs = {}
    for a,b in combinations(sorted(vertices),2):
        row = []
        for f in faces:
            if a not in f or b not in f:
                row.append(0)
            else:
                diff = (f.index(b)-f.index(a)) % len(f)
                row.append(1 if diff==1 else -1 if diff==len(f)-1 else 0)
        if any(row):
            coeffs[(a,b)] = row
    one = [e for e,row in coeffs.items() if sum(abs(x) for x in row)==1]
    interior = [row for row in coeffs.values() if sum(abs(x) for x in row)==2]
    manifold = len(one) + len(interior) == len(coeffs)
    for v in vertices:
        # Each face sector has two adjacent radial edges at v. Cutting out v must
        # leave a single fan, tested by set intersection instead of graph traversal.
        sectors = []
        for f in faces:
            if v in f:
                i = f.index(v)
                sectors.append({f[i-1], f[(i+1)%len(f)]})
        manifold &= len(flood(sectors)) == 1
    chi = len(vertices) - len(coeffs) + len(faces)
    if not manifold:
        return False, chi, None, None, None
    boundaries = len(flood(one))
    # H_2(M, boundary; Q) is the kernel of d_2 modulo boundary edges.
    orientable = len(faces)-rank(interior) == 1
    genus = (2-boundaries-chi)//2 if orientable else None
    return True, chi, boundaries, orientable, genus


def compare(faces):
    report = analyze(faces)
    report.update(format='json', face_lines=None)
    replay(faces,None,'json',None,report)
    actual = report['components']
    supports = flood(faces)
    assert len(actual)==len(supports)
    counts = {'orientable':0,'nonorientable':0,'invalid':0}
    for supp in supports:
        ids = [i for i,f in enumerate(faces) if set(f)<=supp]
        got = next(c for c in actual if c['face_ids']==ids)
        expected = reference([faces[i] for i in ids])
        loops = got['boundary_loops']
        values = (got['manifold'],got['chi'],None if loops is None else len(loops),
                  got['orientable'],got['genus'])
        assert values==expected,(faces,ids,values,expected)
        key = 'invalid' if not got['manifold'] else 'orientable' if got['orientable'] else 'nonorientable'
        counts[key] += 1
    return counts


if __name__ == '__main__':
    triangles = list(combinations(range(5),3))
    totals = {'orientable':0,'nonorientable':0,'invalid':0}
    for mask in range(1,1<<len(triangles)):
        faces = [t[::-1] if i%2 else t for i,t in enumerate(triangles) if mask>>i&1]
        for key,n in compare(faces).items():
            totals[key] += n
    print('5 labeled vertices, all 1023 nonempty triangle subsets:', totals)
    # Minimal six-vertex triangulation of RP2. Edges occur twice and chi=1.
    rp2 = [(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
           (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)]
    counts = compare(rp2)
    assert counts['nonorientable']==1
    print('6-vertex projective plane:',reference(rp2))
    print('Certificate verifier also replayed all 1024 reports on their input faces.')
