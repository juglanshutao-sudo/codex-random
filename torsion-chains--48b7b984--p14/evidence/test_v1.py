"""Hand examples, adversarial certificates and a seeded minors oracle. Run from anywhere."""
import copy
import itertools
import json
import math
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chains import solve
from check import verify
from smith import LimitError, smith


def stamp(**data):
    print(json.dumps(data, sort_keys=True))


def read_example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def rejects(action, label):
    try:
        action()
    except ValueError as exc:
        stamp(rejected=label, reason=str(exc))
    else:
        raise AssertionError(label)


def det(a):
    if not a:
        return 1
    return sum((-1)**j * x * det([row[:j] + row[j+1:] for row in a[1:]]) for j,x in enumerate(a[0]))


def minors_invariants(a, n):
    # GCD of the k-minors is the product of the first k invariant factors.
    factors, previous = [], 1
    for k in range(1, min(n, len(a))+1):
        minors = (det([[a[i][j] for j in js] for i in ids])
                  for ids in itertools.combinations(range(len(a)), k)
                  for js in itertools.combinations(range(n), k))
        divisor = math.gcd(*minors)
        if not divisor:
            break
        factors.append(divisor//previous)
        previous = divisor
    return factors


def bouquet(a, n, q):
    edges = [[f"e{i}", "v", "v"] for i in range(len(a))]
    faces = []
    for j in range(n):
        walk = []
        for i, row in enumerate(a):
            walk += [("+" if row[j] > 0 else "-") + f"e{i}"] * abs(row[j])
        faces.append(dict(id=f"f{j}", at="v", walk=walk))
    return dict(vertices=["v"], edges=edges, faces=faces, query={e[0]: x for e,x in zip(edges, q)})


def main():
    for name, free, tors, order in [
        ("circle",1,[],None), ("disk",0,[],1), ("torus",2,[],None),
        ("projective-plane",0,[2],2), ("mixed-4-6",0,[2,12],12),
        ("parallel-components",1,[3],3)
    ]:
        data = read_example(name)
        c = solve(data)
        result = verify(data,c)
        assert c["group"] == dict(free_rank=free, torsion=tors) and c["order"] == order
        stamp(example=name, result=result, filling=c["filling"])
    data = read_example("mixed-4-6")
    for query,k in [({},1),({"a":2,"b":3},2),({"a":3},4),({"b":-5},6)]:
        data["query"] = query
        c = solve(data)
        assert verify(data,c)["minimal_positive_order"] == k
        stamp(query=query, order=k)
    data = read_example("mixed-4-6")
    for key, update in [
        ("order",lambda c:c.update(order=24, filling={"F":6,"G":4})),
        ("filling",lambda c:c.update(filling={"F":3,"G":-2})),
        ("operation",lambda c:c["operations"][0].__setitem__(2,0)),
        ("row coefficient",lambda c:c["operations"][0].__setitem__(3,2)),
        ("boolean order",lambda c:c.update(order=True)),
        ("cycle",lambda c:c["cycle_basis"][0].__setitem__(0,2)),
        ("Smith generator",lambda c:c["summands"][0]["cycle"].__setitem__(1,7))
    ]:
        c = solve(data)
        update(c)
        rejects(lambda:verify(data,c), key)
    for name in ["invalid-walk","invalid-open-query"]:
        result = subprocess.run([sys.executable, "-B", str(ROOT/"chains.py"), str(ROOT/"examples"/(name+".json"))],
                                capture_output=True, text=True)
        assert result.returncode == 2 and not result.stdout
        stamp(invalid_example=name, exit=result.returncode, stderr=result.stderr.strip())
    data = read_example("parallel-components")
    bad = copy.deepcopy(data)
    bad["faces"][0]["walk"]=["+t"]
    rejects(lambda: solve(bad), "open face")
    c = solve(data)
    c["forest"], c["chords"] = ["b"], ["t","p"]
    rejects(lambda:verify(data,c), "loop in forest")
    data = dict(vertices=[], edges=[], faces=[], query={})
    assert verify(data, solve(data))["components"] == 0
    data = dict(vertices=["v"], edges=[], faces=[dict(id="f",at="v",walk=[])], query={})
    assert verify(data, solve(data))["minimal_positive_order"] == 1
    data = read_example("circle")
    data["query"] = {"a": True}
    rejects(lambda: solve(data), "boolean query")
    data["vertices"] = [f"v{i}" for i in range(41)]
    rejects(lambda: solve(data), "vertex cap")
    rng = random.Random(480714)
    counts, order_oracles = 0, 0
    for m,n in itertools.product(range(5), repeat=2):
        for _ in range(12):
            a = [[rng.randint(-4,4) for j in range(n)] for i in range(m)]
            q = [rng.randint(-5,5) for _ in range(m)]
            data = bouquet(a,n,q)
            c = solve(data)
            verify(data,c)
            assert minors_invariants(a,n) == c["diagonal"]
            # For square invertible A, coordinates of A^-1 q come from
            # Cramer's rule. Their reduced denominators give the order.
            if m == n and (d := abs(det(a))):
                required = []
                for j in range(n):
                    aj = [row[:j]+[x]+row[j+1:] for row,x in zip(a,q)]
                    required.append(d//math.gcd(d,det(aj)))
                assert c["order"] == math.lcm(*required)
                order_oracles += 1
            counts += 1
    stamp(seed=480714, matrices_checked_against_minors=counts, orders_checked_with_cramer=order_oracles)
    # Exercise the documented cell count and walk length envelope at once.
    vertices = [f"v{i}" for i in range(40)]
    data = dict(vertices=vertices, edges=[[f"e{i}",vertices[i%40],vertices[i%40]] for i in range(48)],
                faces=[dict(id=f"f{i}",at=vertices[i],walk=[f"+e{i}"]*256) for i in range(32)],query={"e0":1})
    c = solve(data)
    report = verify(data,c)
    assert report["free_rank"] == 16 and c["order"] == 256
    stamp(boundary_case=[40,48,32,8192], result=report, proof_bytes=len(json.dumps(c)))
    diag_example = [[12,6,4],[3,9,6],[2,16,14]]
    assert smith(diag_example,3)[0] == [1,10,30]
    stamp(reference="SymPy documented integer matrix", diagonal=[1,10,30])
    print("PASS")


if __name__ == "__main__":
    main()
