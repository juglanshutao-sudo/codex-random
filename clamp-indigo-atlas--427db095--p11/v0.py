"""One-dimensional folded-strip experiment. No external dependencies."""
import json
from math import exp


def strip(n, pitch, dose, covered):
    out = []
    for i in range(n):
        for x in range(pitch):
            u = x if i % 2 == 0 else pitch - 1 - x
            depth = min(u, pitch - 1 - u)
            if covered is True:
                value = 0
            else:
                under = max(0, min(u - 3, 11 - u)) if covered == 'board' else 0
                value = 1 - exp(-max(0, 1.8 * dose - depth - 3 * under) / 3)
            out.append(value)
    return out


if __name__ == '__main__':
    rows = []
    for layers in (4, 5):
        a, b = [strip(layers, 16, d, 'board') for d in (3, 7)]
        rows.append(dict(layers=layers, early=[round(v, 4) for v in a[:16]],
                         late=[round(v, 4) for v in b[:16]],
                         seam_max=max(abs(a[i-1]-a[i]) for i in range(16,len(a),16)),
                         darker_or_equal=all(x <= y for x,y in zip(a,b)),
                         full_max=max(strip(layers,16,7,True)),
                         bare_mean=sum(strip(layers,16,7,False))/len(b),
                         clamped_mean=sum(b)/len(b)))
    print(json.dumps(rows,indent=2))
    assert all(r['darker_or_equal'] and r['seam_max']==r['full_max']==0 and r['bare_mean']>r['clamped_mean'] for r in rows)
