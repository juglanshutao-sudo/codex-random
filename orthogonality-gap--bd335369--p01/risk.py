"""Small pre-registered gate. Run python risk.py from the project directory."""
import json
import math
from decimal import Decimal, localcontext


def trial(passes):
    n, mu = 6, 1e-8
    a = [[1.] + [mu if i == j else 0. for i in range(n)] for j in range(n)]
    q, coefficients = [], []
    for col in a:
        v, r = col.copy(), [0.] * len(q)
        for _ in range(passes):
            corrections = [math.fsum(x*y for x, y in zip(v, old)) for old in q]
            for j, value in enumerate(corrections):
                r[j] += value
            v = [x - math.fsum(c * old[i] for c, old in zip(corrections, q))
                 for i, x in enumerate(v)]
        norm = math.sqrt(math.fsum(x*x for x in v))
        q.append([x/norm for x in v])
        coefficients.append(r + [norm])

    with localcontext() as ctx:
        ctx.prec = 75
        d = Decimal.from_float
        gram = [sum(d(x)*d(y) for x, y in zip(u, v)) - int(i == j)
                for i, u in enumerate(q) for j, v in enumerate(q)]
        error = [sum(d(q[k][i])*d(r[k]) for k in range(len(r))) - d(x)
                 for col, r in zip(a, coefficients) for i, x in enumerate(col)]
        energy = sum(d(x)**2 for col in a for x in col)
        return dict(orth_fro=float(sum(x*x for x in gram).sqrt()),
                    rel_residual=float((sum(x*x for x in error)/energy).sqrt()))


if __name__ == '__main__':
    one, two = trial(1), trial(2)
    passed = one['orth_fro'] > 1e-2 and one['rel_residual'] < 1e-12 and two['orth_fro'] < 1e-12
    print(json.dumps(dict(n=6, mu=1e-8, CGS=one, CGS2=two, gate=passed), indent=2))
    raise SystemExit(0 if passed else 1)
